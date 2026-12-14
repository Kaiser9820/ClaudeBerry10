package berryssh.device;
import android.media.*;
import java.io.*;
/** PCM adapter for ClaudeBerry's existing push-to-talk protocol. */
public final class VoiceRecorder {
    private AudioRecord audio;
    private Thread reader;
    private volatile boolean active;
    private ByteArrayOutputStream data;
    public synchronized String start() throws IOException {
        if(active)return locator();
        final int rate=16000, mono=AudioFormat.CHANNEL_IN_MONO, pcm=AudioFormat.ENCODING_PCM_16BIT;
        int size=AudioRecord.getMinBufferSize(rate,mono,pcm);
        if(size<=0)throw new IOException("16 kHz microphone unavailable");
        try{
            audio=new AudioRecord(MediaRecorder.AudioSource.MIC,rate,mono,pcm,Math.max(8192,size*2));
            audio.startRecording();
            if(audio.getRecordingState()!=AudioRecord.RECORDSTATE_RECORDING)throw new IllegalStateException();
        }catch(RuntimeException e){cancel();throw new IOException("Microphone unavailable");}
        final AudioRecord mic=audio;
        final ByteArrayOutputStream buffer=new ByteArrayOutputStream();
        data=buffer;active=true;
        reader=new Thread(new Runnable(){public void run(){
            byte[] chunk=new byte[2048];
            while(active && buffer.size()<1920000){
                int n=mic.read(chunk,0,chunk.length);
                if(n<=0)break;
                buffer.write(chunk,0,n);
            }
        }});
        reader.start();return locator();
    }
    public String locator(){return "capture://audio?encoding=pcm&rate=16000&bits=16&channels=1";}
    public boolean recording(){return active;}
    public synchronized byte[] stop(String[] type)throws IOException{
        if(!active)throw new IOException("No recording");
        cancel();type[0]="audio/pcm";return data.toByteArray();
    }
    public synchronized void cancel(){
        active=false;
        if(audio!=null){
            try{audio.stop();}catch(RuntimeException ignored){}
            if(reader!=null)try{reader.join(1000);}catch(InterruptedException e){Thread.currentThread().interrupt();}
            audio.release();audio=null;reader=null;
        }
    }
}
