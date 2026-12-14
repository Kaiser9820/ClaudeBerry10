package berryssh.device;
import java.io.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.net.*;
import javax.net.ssl.*;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Link v3. During explicit enrollment only, trust is established by comparing
 * the TLS certificate + committed phone randomness + fresh laptop nonce.
 * Returning sessions check the exact certificate before sending a proof. */
public final class Wire {
    public static byte[] hash(byte[]... parts)throws Exception{
        MessageDigest d=MessageDigest.getInstance("SHA-256");
        for(byte[] b:parts)d.update(b);
        return d.digest();
    }
    static byte[] bytes(String s)throws IOException{return s.getBytes("US-ASCII");}
    static byte[] read(InputStream in,int n)throws IOException{
        byte[] data=new byte[n];new DataInputStream(in).readFully(data);return data;
    }
    static String hex(byte[] b){
        StringBuilder s=new StringBuilder();
        for(byte x:b){s.append("0123456789ABCDEF".charAt((x>>4)&15));s.append("0123456789ABCDEF".charAt(x&15));}
        return s.toString();
    }
    static byte[] grid(int w,int h){return new byte[]{(byte)(w>>8),(byte)w,(byte)(h>>8),(byte)h};}
    static byte[] proof(byte[] key,byte[] pin,byte[] challenge,byte[] size)throws Exception{
        Mac mac=Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key,"HmacSHA256"));
        mac.update(bytes("CB3 live"));mac.update(pin);mac.update(challenge);
        return mac.doFinal(size);
    }
    static String code(byte[] pin,byte[] commitment,byte[] nonce)throws Exception{
        String raw=hex(hash(bytes("CB3 pair"),pin,commitment,nonce));
        return raw.substring(0,4)+" "+raw.substring(4,8)+" "+raw.substring(8,12)+" "+raw.substring(12,16);
    }
    static String discover(byte[] pin)throws Exception{
        DatagramSocket sock=new DatagramSocket();
        try{
            sock.setBroadcast(true);
            byte[] msg=pin==null?bytes("CB3 pair"):join(bytes("CB3 find "),pin);
            byte[] answer=new byte[40];
            DatagramPacket packet=new DatagramPacket(msg,msg.length,InetAddress.getByName("255.255.255.255"),42720);
            for(int i=0;i<3;i++){
                sock.send(packet);
                long until=System.currentTimeMillis()+800;
                while(System.currentTimeMillis()<until){
                    DatagramPacket reply=new DatagramPacket(answer,answer.length);
                    sock.setSoTimeout((int)Math.max(1,until-System.currentTimeMillis()));
                    try{sock.receive(reply);}catch(SocketTimeoutException e){break;}
                    if(reply.getLength()!=36||!new String(answer,0,4,"US-ASCII").equals("CB3 "))continue;
                    byte[] found=new byte[32];System.arraycopy(answer,4,found,0,32);
                    if(pin==null||MessageDigest.isEqual(pin,found))return reply.getAddress().getHostAddress();
                }
            }
            throw new IOException("Laptop not found. Use its private IP address.");
        }finally{sock.close();}
    }
    static byte[] join(byte[] a,byte[] b){
        byte[] both=new byte[a.length+b.length];
        System.arraycopy(a,0,both,0,a.length);System.arraycopy(b,0,both,a.length,b.length);return both;
    }
    final SSLSocket socket;
    final byte[] pin;
    final InputStream in;
    final OutputStream out;
    Wire(String host,final byte[] expected)throws Exception{
        SSLContext ssl=SSLContext.getInstance("TLS");
        ssl.init(null,new TrustManager[]{new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] cert,String type)throws java.security.cert.CertificateException{
                throw new java.security.cert.CertificateException();
            }
            public void checkServerTrusted(X509Certificate[] cert,String type)throws java.security.cert.CertificateException{
                try{
                    if(cert.length==0 || (expected!=null && !MessageDigest.isEqual(expected,hash(cert[0].getEncoded()))))
                        throw new SecurityException("Different laptop");
                }catch(Exception e){throw new java.security.cert.CertificateException(e);}
            }
        }},new SecureRandom());
        socket=(SSLSocket)ssl.getSocketFactory().createSocket();
        try{
            socket.setEnabledProtocols(new String[]{"TLSv1.2"});
            socket.connect(new InetSocketAddress(host,42720),3500);
            socket.setSoTimeout(6000);socket.setTcpNoDelay(true);socket.setKeepAlive(true);
            socket.startHandshake();
            pin=hash(socket.getSession().getPeerCertificates()[0].getEncoded());
            if(expected!=null&&!MessageDigest.isEqual(expected,pin))throw new SecurityException("Different laptop");
            in=socket.getInputStream();out=socket.getOutputStream();
        }catch(Exception e){socket.close();throw e;}
    }
    interface Confirm{boolean approve(String code)throws Exception;}
    byte[] pair(Confirm confirm)throws Exception{
        byte[] secret=new byte[32];new SecureRandom().nextBytes(secret);
        byte[] commitment=hash(secret);
        out.write(join(bytes("CB3P"),commitment));out.flush();
        String check=code(pin,commitment,read(in,32));
        socket.setSoTimeout(70000);
        if(!confirm.approve(check)||in.read()!='Y')throw new IOException("Pairing cancelled");
        out.write(secret);out.flush();
        if(in.read()!='K')throw new IOException("Pairing incomplete");
        return secret;
    }
    void login(byte[] secret,int cols,int rows)throws Exception{
        out.write(bytes("CB3L"));out.flush();
        byte[] challenge=read(in,32),size=grid(cols,rows);
        out.write(join(size,proof(secret,pin,challenge,size)));out.flush();
        if(in.read()!='K')throw new IOException("Link declined");
        socket.setSoTimeout(24000);
    }
    void close(){try{socket.close();}catch(IOException ignored){}}
}
