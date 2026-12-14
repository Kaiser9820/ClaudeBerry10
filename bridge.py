#!/usr/bin/env python3
"""ClaudeBerry Link, a Linux companion for a single Q20. GPL-2.0-or-later."""
import argparse
import fcntl
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import pty
import secrets
import select
import shlex
import shutil
import socket
import ssl
import struct
import subprocess as sp
import sys
import termios
import threading
import time

ROOT = Path.home()/'.local/share/claudeberry-link'
PORT = 42720
PHONE=[None]
TMUX = ['tmux','-L','claudeberry-link','-f','/dev/null']
SESSION = 'pocket'
PRIVATE = [ipaddress.ip_network(s) for s in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12','100.64.0.0/10','127.0.0.0/8')]
def local(ip):
    return any(ipaddress.ip_address(ip) in subnet for subnet in PRIVATE)

def digest(b):
    return hashlib.sha256(b).digest()

def read(s,n):
    b = bytearray()
    while len(b)<n:
        chunk = s.recv(n-len(b))
        if not chunk: raise EOFError
        b.extend(chunk)
    return bytes(b)

def save(name,data):
    tmp=ROOT/('.'+name+'.'+secrets.token_hex(8))
    with tmp.open('xb') as f: f.write(data)
    tmp.replace(ROOT/name)

def certificate():
    cert,key=ROOT/'cert.pem',ROOT/'key.pem'
    if not cert.exists() and not (ROOT/'phone').exists():
        sp.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes',
                '-days','3650','-subj','/CN=ClaudeBerry Link','-keyout',key,'-out',cert],
               check=True,stderr=sp.DEVNULL)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.set_ciphers('ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-SHA')
    ctx.load_cert_chain(cert,key)
    return ctx,digest(ssl.PEM_cert_to_DER_cert(cert.read_text()))

def confirm(code):
    print('\nCheck these four groups on the Q20:',code,flush=True)
    print('Type yes only if every group matches. Waiting up to 60 seconds.',flush=True)
    return bool(select.select([sys.stdin],[],[],60)[0]) and input().strip().lower() in ('y','yes')

def enroll(s,pin,approve=confirm):
    # The phone commits to a random secret before receiving the laptop nonce.
    commitment=read(s,32)
    nonce=secrets.token_bytes(32)
    s.sendall(nonce)
    check=digest(b'CB3 pair'+pin+commitment+nonce)[:8].hex().upper()
    code=' '.join(check[i:i+4] for i in range(0,16,4))
    if not approve(code): return False
    s.sendall(b'Y')
    secret=read(s,32)
    if not hmac.compare_digest(commitment,digest(secret)): return False
    with (ROOT/'phone').open('xb') as f: f.write(secret)
    s.sendall(b'K')
    return True

def authenticate(s,pin,secret):
    challenge=secrets.token_bytes(32)
    s.sendall(challenge)
    grid=read(s,4)
    want=hmac.digest(secret,b'CB3 live'+pin+challenge+grid,'sha256')
    if not hmac.compare_digest(want,read(s,32)): raise PermissionError
    cols,rows=struct.unpack('!HH',grid)
    if not (20<=cols<=240 and 8<=rows<=120): raise ValueError
    return cols,rows

def start_session():
    if sp.run(TMUX+['has-session','-t','='+SESSION],stderr=sp.DEVNULL).returncode:
        config=json.loads((ROOT/'project').read_text())
        cmd='exec '+shlex.quote(config['claude'])
        sp.run(TMUX+['new-session','-d','-x','90','-y','48','-s',SESSION,
                    '-c',config['cwd'],cmd],check=True)
        sp.run(TMUX+['set-option','-t',SESSION,'window-size','smallest'],check=True)

def attach():
    start_session()
    os.execvp('tmux',TMUX+['attach-session','-t','='+SESSION])

def relay(s,fd,still_paired):
    heartbeat=time.monotonic()+8
    while still_paired():
        if time.monotonic()>=heartbeat:
            s.sendall(b'\x00\x00')
            heartbeat=time.monotonic()+8
        ready=select.select([s,fd],[],[],0 if s.pending() else 1)[0]
        if fd in ready:
            try: out=os.read(fd,8192)
            except OSError: out=b''
            if not out:
                s.sendall(b'\xff\xff')
                return
            s.sendall(struct.pack('!H',len(out))+out)
            heartbeat=time.monotonic()+8
        if s in ready or s.pending():
            keys=s.recv(4096)
            if not keys:return
            while keys:keys=keys[os.write(fd,keys):]

def stream(s,grid,secret):
    start_session()
    master,slave=pty.openpty()
    cols,rows=grid
    fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack('HHHH',rows,cols,0,0))
    proc=None
    try:
        proc=sp.Popen(['setsid','--ctty']+TMUX+['attach-session','-t','='+SESSION],
                      stdin=slave,stdout=slave,stderr=slave,
                      env=dict(os.environ,TERM='xterm-256color',LANG='C.UTF-8'))
        os.close(slave);slave=-1
        s.sendall(b'K')
        relay(s,master,lambda: (ROOT/'phone').read_bytes()==secret)
    finally:
        if slave>=0:os.close(slave)
        os.close(master)
        if proc and proc.poll() is None:
            proc.terminate()
            try: proc.wait(2)
            except sp.TimeoutExpired: proc.kill();proc.wait()

def discovery(host,pin,pairing,done):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
        udp.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        udp.bind((host,PORT));udp.settimeout(1)
        while not done.is_set():
            try: msg,addr=udp.recvfrom(128)
            except socket.timeout:continue
            if local(addr[0]) and msg==(b'CB3 pair' if pairing else b'CB3 find '+pin):
                udp.sendto(b'CB3 '+pin,addr)

def serve(host,pairing):
    if host!='0.0.0.0' and not local(host):raise SystemExit('Choose a private IPv4 address.')
    with (ROOT/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('Link is already running. Stop it before pairing.')
        if (ROOT/'phone').exists()==pairing:
            raise SystemExit('Already linked. Revoke first.' if pairing else 'Run pair first.')
        ctx,pin=certificate()
        done=threading.Event()
        if not pairing:start_session()
        with socket.create_server((host,PORT)) as listener:
            listener.settimeout(1)
            disc=threading.Thread(target=discovery,args=(host,pin,pairing,done),daemon=True);disc.start()
            print('Open Pair laptop on your Q20 within two minutes.' if pairing else 'Waiting for the paired Q20.',flush=True)
            print('Manual address:',host if host!='0.0.0.0' else (', '.join(lan_addresses()) or sp.getoutput('hostname -I')),flush=True)
            end=time.monotonic()+120
            try:
                while (time.monotonic()<end if pairing else (ROOT/'phone').exists()):
                    try:conn,addr=listener.accept()
                    except socket.timeout:continue
                    with conn:
                        if not local(addr[0]):continue
                        try:
                            conn.settimeout(5)
                            conn.setsockopt(socket.SOL_SOCKET,socket.SO_KEEPALIVE,1)
                            for flag,value in [(socket.TCP_KEEPIDLE,20),(socket.TCP_KEEPINTVL,5),(socket.TCP_KEEPCNT,3)]:
                                conn.setsockopt(socket.IPPROTO_TCP,flag,value)
                            with ctx.wrap_socket(conn,server_side=True) as s:
                                mode=read(s,4)
                                if pairing and mode==b'CB3P':
                                    s.settimeout(75)
                                    if enroll(s,pin):PHONE[0]=addr[0];return True
                                    print('Pairing declined.')
                                elif not pairing and mode==b'CB3L':
                                    secret=(ROOT/'phone').read_bytes()
                                    grid=authenticate(s,pin,secret)
                                    s.settimeout(10)
                                    stream(s,grid,secret)
                        except (OSError,ValueError,EOFError,sp.SubprocessError) as e:
                            print('Connection closed:',type(e).__name__,flush=True)
            finally:done.set();disc.join(3)
    return False

def install():
    if not (ROOT/'phone').exists():raise SystemExit('Run pair first.')
    unit=Path.home()/'.config/systemd/user/claudeberry-link.service'
    unit.parent.mkdir(parents=True,exist_ok=True)
    save('bridge.py',Path(__file__).read_bytes())
    unit.write_text('[Unit]\nDescription=ClaudeBerry Link\nAfter=network.target\n'
                    '[Service]\nExecStart=/usr/bin/python3 "%h/.local/share/claudeberry-link/bridge.py" serve\n'
                    'Restart=on-failure\nRestartSec=8\nUMask=0077\n'
                    '[Install]\nWantedBy=default.target\n')
    sp.run(['systemctl','--user','daemon-reload'],check=True)
    sp.run(['systemctl','--user','enable','--now',unit.name],check=True)

def lan_addresses():
    found=[]
    for line in sp.getoutput('ip -4 -o addr show scope global').splitlines():
        parts=line.split()
        if len(parts)>3:
            ip=parts[3].split('/')[0]
            if local(ip):found.append(ip)
    return found

def missing_tools():
    need={'tmux':'tmux','claude':'Claude Code, signed in','openssl':'openssl','setsid':'util-linux'}
    gaps=[name+' ('+why+')' for name,why in need.items() if not shutil.which(name)]
    if sys.version_info<(3,10):gaps.append('Python 3.10 or newer')
    return gaps

def pair(args,easy):
    gaps=missing_tools()
    if gaps:raise SystemExit('Install these first: '+', '.join(gaps)+'.')
    if easy:
        found=lan_addresses()
        print('ClaudeBerry Link setup')
        print('  1. Put the Classic on the same Wi-Fi as this laptop'+(' ('+', '.join(found)+')' if found else '')+'.')
        print('  2. On the Classic, open ClaudeBerry10 and choose Pair laptop.')
        print('  3. Compare the four groups of characters, tap Match, then type yes here.')
        print('Working folder for Claude Code:',os.getcwd(),flush=True)
    if not serve(args.bind,True):raise SystemExit('Pairing timed out.')
    save('project',json.dumps({'cwd':os.getcwd(),'claude':shutil.which('claude')}).encode())
    print('Linked. Run bridge.py attach in another terminal to view this session.')
    if shutil.which('ufw') and PHONE[0]:
        print('If the phone cannot connect later, allow it through the firewall:')
        print('  sudo ufw allow from %s to any port %d'%(PHONE[0],PORT))
    if args.bind=='0.0.0.0' and shutil.which('systemctl') and sys.stdin.isatty():
        if easy:
            print('\nConnect automatically? The bridge starts when you log in, so opening the app')
            print('on the Classic reaches Claude Code in',os.getcwd()+'. Turn it off any time with: bridge.py uninstall')
            ask='Start automatically at login [Y/n] '
        else:
            print('Start Link and Claude Code automatically at Linux login in this project?')
            ask='Install the user service [y/N] '
        answer=input(ask).strip().lower()
        if answer in (('','y','yes') if easy else ('y','yes')):
            try:
                install()
                print('User service enabled. Run bridge.py attach to join.')
                return
            except sp.CalledProcessError:
                print('Could not start the service. Using the foreground bridge.')
    print('Running in this terminal. Ctrl+C stops the foreground bridge.')
    serve(args.bind,False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',default='setup',choices=['setup','pair','serve','attach','install','revoke','status','uninstall'])
    parser.add_argument('--bind',default='0.0.0.0')
    args=parser.parse_args()
    os.umask(0o077)
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.environ.pop('TMUX',None)
    os.environ.pop('TMUX_PANE',None)
    if args.action=='status':
        print('Paired' if (ROOT/'phone').exists() else 'Unpaired')
    elif args.action=='revoke':
        (ROOT/'phone').unlink(missing_ok=True)
        print('Link revoked. The local tmux session is preserved.')
    elif args.action=='uninstall':
        sp.run(['systemctl','--user','disable','--now','claudeberry-link.service'],check=True)
        (Path.home()/'.config/systemd/user/claudeberry-link.service').unlink(missing_ok=True)
        sp.run(['systemctl','--user','daemon-reload'],check=True)
    elif args.action=='install':install()
    elif args.action=='attach':attach()
    elif args.action=='serve':serve(args.bind,False)
    else:pair(args,args.action=='setup')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
