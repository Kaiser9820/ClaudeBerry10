package berryssh.device;
import android.content.*;
import android.os.BatteryManager;
/** Compatibility probe: BB10 must forward Android power and battery broadcasts. */
public final class UsbLaunchReceiver extends BroadcastReceiver {
    public void onReceive(Context context, Intent event) {
        if (!Intent.ACTION_POWER_CONNECTED.equals(event.getAction())) return;
        Intent battery=context.registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if(battery==null || battery.getIntExtra(BatteryManager.EXTRA_PLUGGED,0)!=BatteryManager.BATTERY_PLUGGED_USB)return;
        long now=android.os.SystemClock.elapsedRealtime();
        SharedPreferences prefs=context.getSharedPreferences("usbLaunch",0);
        long last=prefs.getLong("last",0);
        if(now>=last && now-last<3000)return;
        prefs.edit().putLong("last",now).apply();
        Intent app=new Intent(context,BerrysshMIDlet.class);
        app.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_SINGLE_TOP);
        context.startActivity(app);
    }
}
