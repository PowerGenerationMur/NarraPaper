package app.narrapaper;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.os.Build;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Keeps everybody on the newest version. A closed app updates itself quietly where Android allows it (Android 12 and later); an open one asks for the update before anything else (MainActivity.demand).
 * Android itself refuses a file that is not signed with the same key as this app.
 */
public class Update extends JobService {
    private static final int JOB = 2;
    private static final String CHANNEL = "updates";
    private static final String TAG = "NarraPaper";
    private Thread work;

    /** The number of this version. */
    static int mine(Context c) {
        try { return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionCode; } catch (PackageManager.NameNotFoundException e) { return Integer.MAX_VALUE; }
    }

    /** The number of the newest version. */
    static int newest(Context c) throws IOException, JSONException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        copy(c.getString(R.string.site) + "version.json", b);
        return new JSONObject(new String(b.toByteArray(), StandardCharsets.UTF_8)).getInt("code");
    }

    private static void copy(String address, OutputStream to) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(address).openConnection();
        try {
            c.setConnectTimeout(12000);
            c.setReadTimeout(30000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            byte[] b = new byte[16384];
            try (InputStream in = c.getInputStream()) { for (int n; (n = in.read(b)) > 0; ) to.write(b, 0, n); }
        } finally { c.disconnect(); }
    }

    static boolean allowed(Context c) { return c.getPackageManager().canRequestPackageInstalls(); }

    /** Fetches a version and hands it to Android. What becomes of it arrives at Done. */
    static void install(Context c, int code) throws IOException {
        PackageInstaller all = c.getPackageManager().getPackageInstaller();
        for (PackageInstaller.SessionInfo old : all.getMySessions()) try { all.abandonSession(old.getSessionId()); } catch (RuntimeException ignored) { }
        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        p.setAppPackageName(c.getPackageName());
        if (Build.VERSION.SDK_INT >= 31) p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        int id = all.createSession(p);
        try (PackageInstaller.Session s = all.openSession(id)) {
            try (OutputStream o = s.openWrite("app", 0, -1)) {
                copy(c.getString(R.string.site) + "NarraPaper.apk?v=" + code, o);
                s.fsync(o);
            }
            Intent done = new Intent(c, Done.class).setAction("app.narrapaper.DONE");
            s.commit(PendingIntent.getBroadcast(c, id, done, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0)).getIntentSender());
        } catch (IOException | RuntimeException e) {
            try { all.abandonSession(id); } catch (RuntimeException ignored) { }
            throw e;
        }
    }

    /** Says something about updates in a notification, in the person's language. */
    private static void say(Context c, String ar, String en) {
        if (!Alerts.allowed(c)) return;
        boolean arabic = Alerts.prefs(c).getString("lang", java.util.Locale.getDefault().getLanguage()).equals("ar");
        NotificationChannel n = new NotificationChannel(CHANNEL, arabic ? "تحديثات التطبيق" : "App updates", NotificationManager.IMPORTANCE_DEFAULT);
        c.getSystemService(NotificationManager.class).createNotificationChannel(n);
        Alerts.show(c, CHANNEL, "NarraPaper", arabic ? ar : en, null, 2, System.currentTimeMillis());
    }

    /** A version that can't install itself quietly is announced once. A tap opens the app, which then asks for the update. */
    private static void tell(Context c, int code) {
        if (code <= mine(c) || code == Alerts.prefs(c).getInt("toldVersion", 0) || !Alerts.allowed(c)) return;
        Alerts.prefs(c).edit().putInt("toldVersion", code).apply();
        Log.i(TAG, "NP_UPDATE told about " + code);
        say(c, "نسخة جديدة من التطبيق جاهزة. اضغط للتحديث.", "A new version is ready. Tap to update.");
    }

    /** Looks for a new version every six hours, also when the app is closed. */
    static void watch(Context c) {
        JobScheduler jobs = c.getSystemService(JobScheduler.class);
        if (jobs.getPendingJob(JOB) == null) jobs.schedule(new JobInfo.Builder(JOB, new ComponentName(c, Update.class))
            .setPeriodic(6 * 3600_000L).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    @Override
    public boolean onStartJob(JobParameters p) {
        work = new Thread(() -> {
            try {
                int code = newest(this);
                boolean closed = MainActivity.now == null, go = code > mine(this) && Build.VERSION.SDK_INT >= 31 && allowed(this) && closed;
                Log.i(TAG, "NP_UPDATE newest " + code + ", this " + mine(this) + (go ? ", installing" : ""));
                Alerts.prefs(this).edit().putInt("newest", code).apply();
                if (go) install(this, code);
                else if (closed) tell(this, code);
            } catch (Exception e) { Log.i(TAG, "NP_UPDATE " + e.getMessage()); }
            jobFinished(p, false);
        });
        work.start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters p) { return false; }

    /** What Android says about an update, and the first moment of a new version. */
    public static class Done extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction())) {
                Log.i(TAG, "NP_UPDATE done, this is " + mine(c));
                watch(c);
                // After every update, also a quiet one. If the person was looking at the app when it closed, this is the way back.
                say(c, "تم تحديث التطبيق إلى النسخة 1." + mine(c) + ". اضغط لفتحه.", "Updated to version 1." + mine(c) + ". Tap to open it.");
                return;
            }
            int status = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
            MainActivity open = MainActivity.now;
            if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent ask = i.getParcelableExtra(Intent.EXTRA_INTENT);
                if (open != null && ask != null) open.startActivity(ask);
                else {
                    tell(c, Alerts.prefs(c).getInt("newest", 0));
                    try { c.getPackageManager().getPackageInstaller().abandonSession(i.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1)); } catch (RuntimeException ignored) { }
                }
            } else if (status != PackageInstaller.STATUS_SUCCESS) {
                String why = String.valueOf(i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
                Log.i(TAG, "NP_UPDATE failed: " + status + " " + why);
                MainActivity.failed = status == PackageInstaller.STATUS_FAILURE_ABORTED ? "" : why;
                if (open != null) open.updateFailed();
            }
        }
    }
}
