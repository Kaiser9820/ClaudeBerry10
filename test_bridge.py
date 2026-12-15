"""Local protocol checks using TLS over in-memory streams and a Linux pseudoterminal."""
import concurrent.futures
import contextlib
import hmac
import os
import pty
import select
import ssl
import subprocess as sp
import tempfile
import tty
from pathlib import Path
import bridge as b

class PipeTLS:
    def __init__(self,source,sink,ctx,server):
        self.source,self.sink=source,sink
        self.i,self.o=ssl.MemoryBIO(),ssl.MemoryBIO()
        self.ssl=ctx.wrap_bio(self.i,self.o,server_side=server,
                              server_hostname=None if server else "ClaudeBerry Link")
    def fileno(self):return self.source
    def pending(self):return self.ssl.pending()
    def flush(self):
        while self.o.pending:
            buf=self.o.read()
            while buf:buf=buf[os.write(self.sink,buf):]
    def run(self,fn,*args):
        while True:
            try:
                result=fn(*args);self.flush();return result
            except ssl.SSLWantReadError:
                self.flush()
                if not select.select([self.source],[],[],5)[0]:raise TimeoutError
                block=os.read(self.source,8192)
                if not block:raise EOFError
                self.i.write(block)
    def recv(self,n):return self.run(self.ssl.read,n)
    def sendall(self,b):self.run(self.ssl.write,b)
    def __enter__(self):
        self.run(self.ssl.do_handshake);return self
    def __exit__(self,*args):
        os.close(self.source);os.close(self.sink)

def exercise():
    ctx,pin=b.certificate()
    client=ssl.create_default_context(cafile=str(b.ROOT/'cert.pem'))
    client.maximum_version=ssl.TLSVersion.TLSv1_2
    client.set_ciphers('ECDHE-RSA-AES128-SHA')
    @contextlib.contextmanager
    def tunnel(fn):
        a,b1=os.pipe();c,d=os.pipe()
        def run():
            with PipeTLS(a,d,ctx,True) as server:return fn(server)
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            result=pool.submit(run)
            with PipeTLS(c,b1,client,False) as s:
                assert b.digest(s.ssl.getpeercert(binary_form=True))==pin
                yield s,result
    secret=bytes(range(32))
    commitment=b.digest(secret)
    codes=[]
    with tunnel(lambda s:b.enroll(s,pin,lambda code:False)) as (s,f):
        s.sendall(commitment)
        assert not f.result() and not (b.ROOT/'phone').exists()
    with tunnel(lambda s:b.enroll(s,pin,lambda code:codes.append(code) or True)) as (s,f):
        s.sendall(commitment);nonce=b.read(s,32)
        assert b.read(s,1)==b'Y'
        check=b.digest(b'CB3 pair'+pin+commitment+nonce)[:8].hex().upper()
        assert codes[0].replace(' ','')==check
        s.sendall(secret);assert b.read(s,1)==b'K' and f.result()
    assert (b.ROOT/'phone').read_bytes()==secret
    try:b.serve('127.0.0.1',True)
    except SystemExit as e:assert 'Already linked' in str(e)
    else:raise AssertionError('Second device accepted')
    grid=bytes([0,90,0,48])
    def reply(challenge):
        return grid+hmac.digest(secret,b'CB3 live'+pin+challenge+grid,'sha256')
    with tunnel(lambda s:b.authenticate(s,pin,secret)) as (s,f):
        recorded=reply(b.read(s,32));s.sendall(recorded);assert f.result()==(90,48)
    with tunnel(lambda s:b.authenticate(s,pin,secret)) as (s,f):
        b.read(s,32);s.sendall(recorded)
        try:f.result()
        except PermissionError:pass
        else:raise AssertionError('Stale login accepted')
    fd,slave=pty.openpty()
    try:
        tty.setraw(slave)
        with tunnel(lambda s:b.relay(s,fd,lambda:(b.ROOT/'phone').exists())) as (s,f):
            os.write(slave,b'Select an option')
            assert b.read(s,2)==b'\x00\x10'
            assert b.read(s,16)==b'Select an option'
            s.sendall(b'\033[B\r')
            assert b.select.select([slave],[],[],3)[0]
            assert os.read(slave,4)==b'\033[B\r'
            (b.ROOT/'phone').unlink()
            f.result(3)
    finally:
        os.close(slave);os.close(fd)
    assert b.local('169.254.0.1') and b.local('169.254.0.2') and not b.local('169.254.0.3')
    assert b.local('192.168.3.15') and not b.local('8.8.8.8')
    print('PASS: TLS 1.2, reject, pair, exclusivity, reconnect, replay rejection, PTY in/out, revoke')
    # Compare Android wire calculations with Python using synthetic test data.
    test=b.ROOT/'Check.java'
    test.write_text('''package berryssh.device;
    public class Check {
        public static void main(String[] args)throws Exception{
            byte[] a=new byte[32];for(int i=0;i<32;i++)a[i]=(byte)i;
            System.out.println(Wire.code(a,Wire.hash(a),a));
            System.out.println(Wire.hex(Wire.proof(a,a,a,Wire.grid(90,48))));
        }
    }''')
    sp.run(['javac','-d',b.ROOT,Path(__file__).with_name('Wire.java'),test],check=True)
    code,proof=sp.check_output(['java','-cp',b.ROOT,'berryssh.device.Check'],text=True).splitlines()
    assert code.replace(' ','')==b.digest(b'CB3 pair'+secret+commitment+secret)[:8].hex().upper()
    assert bytes.fromhex(proof)==hmac.digest(secret,b'CB3 live'+secret+secret+grid,'sha256')
    print('PASS: Java/Python comparison code and challenge proof agree')

if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as root:
        b.ROOT=Path(root)
        exercise()
