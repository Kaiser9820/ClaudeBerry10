package berryssh.device;

import android.app.AlertDialog;
import android.content.*;
import android.text.InputType;
import android.util.Base64;
import android.widget.EditText;
import berryssh.protocol.Utf8;
import berryssh.terminal.*;
import javax.microedition.lcdui.*;
import java.io.*;
import java.util.concurrent.*;

/** One foreground Link connection at a time. Never carry input across connections. */
public final class Link {
    final BerrysshMIDlet host;
    final SharedPreferences prefs;
    final Display display;
    final Displayable home;
    volatile int generation;
    volatile Wire live;
    Thread worker;
    AlertDialog prompt;
    TerminalCanvas screen;
    Settings config;
    int font;
    boolean resume;

    Link(BerrysshMIDlet h,Displayable main){
        host=h;display=h.displayBridge;home=main;prefs=h.getSharedPreferences("link3",0);
    }
    boolean paired(){return prefs.contains("secret")&&prefs.contains("pin");}
    String name(){return paired()?"Resume Claude Code":"Pair laptop";}
    String detail(){return paired()?"ClaudeBerry Link  ·  "+prefs.getString("ip",""):"Find a laptop on this Wi-Fi network";}
    void stop(){
        generation++;
        if(prompt!=null){prompt.dismiss();prompt=null;}
        if(worker!=null){worker.interrupt();worker=null;}
        final Wire old=live;live=null;
        if(old!=null)new Thread(()->old.close()).start();
        screen=null;
    }
    void pause(){
        resume=worker!=null&&paired();
        if(worker!=null){stop();display.setCurrent(home);}
    }
    void wake(){if(resume){resume=false;start(null);}}
    void leave(){stop();host.linkHome();}
    void issue(String message){
        leave();
        prompt=new AlertDialog.Builder(host).setTitle("ClaudeBerry Link").setMessage(message)
                .setPositiveButton("OK",null).setNeutralButton("Enter address",(d,i)->address()).show();
    }
    void address(){
        final EditText e=new EditText(host);e.setSingleLine(true);e.setHint("192.168.1.25");
        e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        e.setText(prefs.getString("ip",""));
        prompt=new AlertDialog.Builder(host).setTitle("Laptop IPv4 address").setView(e)
            .setNegativeButton("Cancel",null).setPositiveButton("Connect",(d,i)->{
                String ip=e.getText().toString().trim();
                if(!android.util.Patterns.IP_ADDRESS.matcher(ip).matches()||ip.indexOf(':')>=0)
                    issue("Enter a valid IPv4 address.");
                else start(ip);
            }).show();
    }
    void forget(){
        if(!paired())return;
        prompt=new AlertDialog.Builder(host).setTitle("Forget this laptop?")
            .setMessage("Also run bridge.py revoke on the laptop to retire this phone's key.")
            .setNegativeButton("Keep",null).setPositiveButton("Forget",(d,i)->{
                stop();prefs.edit().clear().commit();host.linkHome();
            }).show();
    }
    void ui(int id,Runnable action){
        host.runOnUiThread(()->{if(id==generation&&!display.closed&&!host.isFinishing())action.run();});
    }
    boolean compare(int id,String code)throws Exception{
        ArrayBlockingQueue<Boolean> result=new ArrayBlockingQueue<>(1);
        ui(id,()->prompt=new AlertDialog.Builder(host).setTitle(code)
            .setMessage("Compare all four groups with the laptop. If they match, choose Match here and type yes on the laptop.")
            .setCancelable(false).setNegativeButton("Reject",(d,i)->result.offer(false))
            .setPositiveButton("Match",(d,i)->result.offer(true)).show());
        return Boolean.TRUE.equals(result.poll(60,TimeUnit.SECONDS));
    }
    void waiting(String message){
        ListScreen wait=new ListScreen("ClaudeBerry",index->{leave();if(index==1)address();});
        wait.setBanner("ClaudeBerry Link  ·  BlackBerry Classic Q20","@Kaiser9820");
        wait.setHint("Back returns to connections");
        wait.setRows(new String[]{"Cancel","Enter laptop address"},new String[]{message,"Use a private IPv4 address"});
        wait.addCommand(new Command("Back",Command.BACK,1));wait.setCommandListener((c,d)->leave());
        display.setCurrent(wait);
    }
    void start(String forced){
        stop();
        final int id=generation;
        config=host.linkSettings();
        font=prefs.getInt("font2",config.fontSize()<0?4:config.fontSize());
        waiting(paired()?"Connecting to laptop…":"Looking for a pairing request…");
        worker=new Thread(()->connect(id,forced),"ClaudeBerry-Link");
        worker.start();
    }
    Wire dial(String forced,byte[] pin)throws Exception{
        String last=prefs.getString("ip","");
        if(forced!=null)return new Wire(forced,pin);
        if(pin!=null&&!last.isEmpty()){
            try{return new Wire(last,pin);}catch(IOException e){/* DHCP may have changed. */}
        }
        return new Wire(Wire.discover(pin),pin);
    }
    static String encode(byte[] b){return Base64.encodeToString(b,Base64.NO_WRAP);}
    void connect(final int id,String forced){
        int delay=1;
        while(id==generation){
            Wire w=null;
            boolean first=!paired();
            try{
                byte[] pin=first?null:Base64.decode(prefs.getString("pin",""),0);
                w=dial(forced,pin);
                if(id!=generation)return;
                live=w;
                String ip=w.socket.getInetAddress().getHostAddress();
                if(first){
                    byte[] key=w.pair(code->compare(id,code));
                    if(id!=generation)return;
                    if(!prefs.edit().putString("ip",ip).putString("pin",encode(w.pin)).putString("secret",encode(key)).commit())
                        throw new IOException("Cannot save pairing");
                    forced=null;Thread.sleep(750);continue;
                }
                TerminalCanvas canvas=new TerminalCanvas(host.linkFont(font),config.theme());
                canvas.setKeyBar(config.keyBar());canvas.setSmoothScroll(config.smoothScroll());
                canvas.setBadge("@Kaiser9820");canvas.setStatus("Connecting…");
                canvas.addCommand(new Command("Quick keys",Command.ITEM,1));
                canvas.addCommand(new Command("Disconnect",Command.STOP,2));
                canvas.addCommand(new Command("Escape",Command.BACK,3));
                canvas.setCommandListener((cmd,d)->{
                    if(id!=generation)return;
                    if(cmd.kind==Command.ITEM)canvas.togglePanel();
                    if(cmd.kind==Command.STOP)leave();
                    if(cmd.kind==Command.BACK)canvas.keyPressed(canvas.panelOpen()?-8:27);
                });
                canvas.setListener(code->{
                    if(id!=generation)return;
                    switch(code){
                        case Keys.ACTION_DISCONNECT:leave();break;
                        case Keys.ACTION_RECONNECT:start(null);break;
                        case Keys.ACTION_FONT_UP:case Keys.ACTION_FONT_DOWN:
                            prefs.edit().putInt("font2",Settings.stepFont(font,code==Keys.ACTION_FONT_UP?1:-1)).apply();
                            start(null);break;
                        case Keys.ACTION_VOICE:canvas.setStatus("Voice requires a manual SSH connection");break;
                    }
                });
                ui(id,()->{screen=canvas;display.setCurrent(canvas);});
                canvas.awaitShown(5000);
                if(id!=generation)return;
                int cols=canvas.columns(),rows=canvas.rows();
                w.login(Base64.decode(prefs.getString("secret",""),0),cols,rows);
                prefs.edit().putString("ip",ip).apply();
                forced=null;delay=1;
                if(pipe(id,w,canvas,cols,rows)){
                    ui(id,()->leave());
                    return;
                }
            }catch(Exception e){
                if(id!=generation)return;
                if(first||forced!=null){
                    ui(id,()->issue(first?"Pairing did not finish. Start bridge.py pair and check both devices are on the same Wi-Fi.":"Cannot verify the laptop at this address."));
                    return;
                }
            }finally{if(w!=null)w.close();if(live==w)live=null;}
            if(id!=generation)return;
            ui(id,()->waiting("Offline  ·  retrying automatically"));
            try{Thread.sleep(1000L*delay);}catch(InterruptedException e){return;}
            delay=Math.min(12,delay*2);
        }
    }
    boolean pipe(int id,final Wire w,TerminalCanvas canvas,int cols,int rows)throws Exception{
        final ArrayBlockingQueue<byte[]> keys=new ArrayBlockingQueue<>(128);
        final Thread writer=new Thread(()->{
            try{
                while(id==generation&&live==w){byte[] b=keys.take();w.out.write(b);w.out.flush();}
            }catch(Exception e){w.close();}
        },"Link-keys");
        VT320 vt=new VT320(cols,rows){
            public void sendData(byte[] data,int pos,int n)throws IOException{
                if(id!=generation||live!=w)return;
                byte[] copy=new byte[n];System.arraycopy(data,pos,copy,0,n);
                if(!keys.offer(copy))throw new IOException("Input queue full");
            }
            public void beep(){}
            public void resize(){}
        };
        vt.setScrollbackBufferSize(800);
        writer.start();
        try{
            DataInputStream frames=new DataInputStream(w.in);
            byte[] data=new byte[8200];int carry=0;
            boolean attached=false;
            while(id==generation){
                int n=frames.readUnsignedShort();
                if(n==65535)return true;
                if(n==0)continue;
                if(n>8192||n+carry>data.length)throw new IOException("Invalid terminal frame");
                frames.readFully(data,carry,n);
                int total=n+carry,end=Utf8.completeLength(data,0,total);
                synchronized(vt.getTermBufferMutex()){vt.putString(Utf8.decode(data,0,end));}
                carry=total-end;System.arraycopy(data,end,data,0,carry);
                if(!attached){
                    attached=true;
                    ui(id,()->{
                        if(live!=w)return;
                        canvas.attach(vt,new Keyboard(vt));
                        canvas.setStatus("Link  ·  Claude Code  ·  "+cols+"x"+rows);
                    });
                }
                canvas.repaint();
            }
            return false;
        }finally{writer.interrupt();}
    }
}
