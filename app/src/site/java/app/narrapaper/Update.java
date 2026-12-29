package app.narrapaper;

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
    private static final long HOUR = 3600_000L;
    private static final String TAG = "NarraPaper";
    private Thread work;

    /** Whether this is the edition for Google Play. */
    static final boolean STORE = false;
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

    /** Where the person allows it. */
    static Intent permit(Context c) { return new Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, android.net.Uri.parse("package:" + c.getPackageName())); }

    /** Fetches a version and hands it to Android. What becomes of it arrives at Done. A phone that is just changing its network gets two more tries. */
    static void install(Context c, int code) throws IOException {
        for (int left = 2; ; left--) try { fetch(c, code); return; } catch (IOException e) {
            Log.i(TAG, "NP_UPDATE " + e.getMessage() + ", tries left " + left);
            if (left == 0) throw e;
            try { Thread.sleep(3000); } catch (InterruptedException stop) { Thread.currentThread().interrupt(); throw e; }
        }
    }

    private static void fetch(Context c, int code) throws IOException {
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

    /** Looks for a new version every hour, also when the app is closed. */
    static void watch(Context c) {
        JobScheduler jobs = c.getSystemService(JobScheduler.class);
        JobInfo old = jobs.getPendingJob(JOB);
        if (old == null || old.getIntervalMillis() != HOUR) jobs.schedule(new JobInfo.Builder(JOB, new ComponentName(c, Update.class))
            .setPeriodic(HOUR).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    @Override
    public boolean onStartJob(JobParameters p) {
        work = new Thread(() -> {
            try {
                int code = newest(this);
                boolean go = code > mine(this) && Build.VERSION.SDK_INT >= 31 && allowed(this) && MainActivity.now == null && !Car.playing;
                Log.i(TAG, "NP_UPDATE newest " + code + ", this " + mine(this) + (go ? ", installing" : ""));
                if (go) install(this, code);
                else if (code > mine(this) && MainActivity.now == null) offer(this, code);
            } catch (Exception e) { Log.i(TAG, "NP_UPDATE " + e.getMessage()); }
            jobFinished(p, false);
        });
        work.start();
        return true;
    }

    /** Where Android does not let the app update itself, a notification brings the person to the update. Once for each version. */
    private static void offer(Context c, int code) {
        android.content.SharedPreferences a = Alerts.prefs(c);
        if (a.getInt("offered", 0) >= code || !Alerts.allowed(c)) return;
        boolean ar = a.getString("lang", "ar").equals("ar");
        Alerts.channel(c, ar ? "ar" : "en");
        Alerts.show(c, ar ? "تحديث جديد" : "New version", ar ? "نزلت نسخة جديدة من NarraPaper. اضغط لتحديث التطبيق." : "A new version of NarraPaper is out. Tap to update.", null, 2, System.currentTimeMillis());
        a.edit().putInt("offered", code).apply();
        Log.i(TAG, "NP_UPDATE offered " + code);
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
                android.content.SharedPreferences a = Alerts.prefs(c);
                // Everybody hears that the version is new. Who was looking at the app when it closed gets the way back with it.
                if (Alerts.allowed(c)) {
                    boolean ar = a.getString("lang", "ar").equals("ar");
                    Alerts.channel(c, ar ? "ar" : "en");
                    Alerts.show(c, ar ? "تحديث جديد" : "New version", ar ? "تم تحديث NarraPaper. اضغط لفتح التطبيق." : "NarraPaper was updated. Tap to open the app.", null, 2, System.currentTimeMillis());
                }
                a.edit().remove("back").apply();
                return;
            }
            int status = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
            MainActivity open = MainActivity.now;
            if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent ask = i.getParcelableExtra(Intent.EXTRA_INTENT);
                if (open != null && ask != null) open.startActivity(ask);
                else try { c.getPackageManager().getPackageInstaller().abandonSession(i.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1)); } catch (RuntimeException ignored) { }
            } else if (status != PackageInstaller.STATUS_SUCCESS) {
                String why = String.valueOf(i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
                Log.i(TAG, "NP_UPDATE failed: " + status + " " + why);
                MainActivity.failed = status == PackageInstaller.STATUS_FAILURE_ABORTED ? "" : why;
                if (open != null) open.updateFailed();
            }
        }
    }
}
