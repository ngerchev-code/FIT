package bg.ngerchev.fit.wear;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Сигнали за почивката на часовника — работят и при изгаснал екран и затворен FIT:
 * 10 сек преди края — две кратки вибрации; краят — три дълги вибрации и известие „Време е за серия N“.
 * Ако FIT е отворен на екрана, сигналите ги дава самият екран (без двойни вибрации).
 */
public class WatchRest extends BroadcastReceiver {
    static final String WARN = "bg.ngerchev.fit.wear.REST_WARN";
    static final String END = "bg.ngerchev.fit.wear.REST_END";
    static final String CH = "fit_rest_w1";
    static final int NID = 4712;
    static final long[] P_END = {0, 600, 200, 600, 200, 900};
    static final long[] P_WARN = {0, 140, 120, 140};
    static final long[] P_START = {0, 90};

    static PendingIntent pi(Context c, String action) {
        Intent i = new Intent(c, WatchRest.class).setAction(action);
        return PendingIntent.getBroadcast(c, WARN.equals(action) ? 31 : 32, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Насрочва (или маха) сигналите според последното състояние от телефона. */
    static void sync(Context c, JSONObject s) {
        long until = s.optLong("restUntil", 0), now = System.currentTimeMillis();
        boolean resting = s.optBoolean("active", false) && s.optJSONObject("set") == null && !"paused".equals(s.optString("state")) && until > now + 1500;
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        if (!resting) { am.cancel(pi(c, WARN)); am.cancel(pi(c, END)); return; }
        if (until - 10000 > now + 1000) at(am, until - 10000, pi(c, WARN)); else am.cancel(pi(c, WARN));
        at(am, until, pi(c, END));
    }

    static void at(AlarmManager am, long t, PendingIntent p) {
        try {
            if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, p);
            else am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, p);
        } catch (Exception e) {
            try { am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, p); } catch (Exception ignored) { }
        }
    }

    static void buzz(Context c, long[] pattern) {
        try {
            Vibrator v;
            if (Build.VERSION.SDK_INT >= 31) v = ((VibratorManager) c.getSystemService(Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator();
            else v = (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null) v.vibrate(VibrationEffect.createWaveform(pattern, -1));
        } catch (Exception ignored) { }
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (WatchActivity.live != null) return; // екранът е отворен — той дава сигнала
        JSONObject s;
        try { s = new JSONObject(c.getSharedPreferences(WatchActivity.PREFS, Context.MODE_PRIVATE).getString("state", "{}")); }
        catch (Exception e) { return; }
        if (!s.optBoolean("active", false) || s.optJSONObject("set") != null) return;
        if (WARN.equals(i.getAction())) { buzz(c, P_WARN); return; }
        if (!END.equals(i.getAction())) return;
        buzz(c, P_END);
        String name = "Следваща серия";
        JSONArray ex = s.optJSONArray("ex");
        String cur = s.optString("cur", "");
        if (ex != null) for (int k = 0; k < ex.length(); k++) {
            JSONObject e = ex.optJSONObject(k);
            if (e != null && cur.equals(e.optString("id"))) { String m = e.optString("machine", ""); name = m.isEmpty() ? e.optString("name", name) : m; }
        }
        double kg = s.optDouble("kg", 0);
        String what = "Серия " + s.optInt("setNo", 1) + (kg > 0 ? " · " + WatchActivity.fmtKg(kg) + " kg" : "");
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm.getNotificationChannel(CH) == null) {
                NotificationChannel ch = new NotificationChannel(CH, "Край на почивката", NotificationManager.IMPORTANCE_HIGH);
                ch.enableVibration(true);
                ch.setVibrationPattern(P_END);
                nm.createNotificationChannel(ch);
            }
            Intent open = new Intent(c, WatchActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            PendingIntent op = PendingIntent.getActivity(c, 2, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            Notification n = new Notification.Builder(c, CH)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle("Време е! " + name)
                .setContentText(what)
                .setContentIntent(op)
                .setFullScreenIntent(op, true)
                .setAutoCancel(true)
                .setCategory(Notification.CATEGORY_ALARM)
                .build();
            nm.notify(NID, n);
        } catch (Exception ignored) { }
    }
}
