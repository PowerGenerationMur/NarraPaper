package app.narrapaper;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Looks for breaking news about every 15 minutes, also when the app is closed, and shows it as a notification. The rule itself is in breaking.js. Once a day it invites to the news of the day. */
public class Alerts extends JobService {
    private static final int JOB = 1;
    private static final String CHANNEL = "breaking", TAG = "NarraPaper";
    private WebView web;
    private Thread work;

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("alerts", MODE_PRIVATE); }

    /** Turns the checks on or off. */
    static void set(Context c, String mode, String lang) {
        prefs(c).edit().putString("mode", mode).putString("lang", lang).apply();
        Widget.refresh(c);
        JobScheduler jobs = c.getSystemService(JobScheduler.class);
        if (mode.equals("off")) { jobs.cancel(JOB); return; }
        channel(c, lang);
        if (jobs.getPendingJob(JOB) != null) return;
        jobs.schedule(new JobInfo.Builder(JOB, new ComponentName(c, Alerts.class))
            .setPeriodic(15 * 60_000L).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    static void channel(Context c, String lang) {
        NotificationChannel n = new NotificationChannel(CHANNEL, lang.equals("ar") ? "الأخبار العاجلة" : "Breaking news", NotificationManager.IMPORTANCE_HIGH);
        c.getSystemService(NotificationManager.class).createNotificationChannel(n);
    }

    static boolean allowed(Context c) { return c.getSystemService(NotificationManager.class).areNotificationsEnabled(); }

    static void show(Context c, String title, String text, String story, int id, long time) {
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK).setAction("story" + id);
        if (story != null) open.putExtra("story", story);
        Notification.Builder n = new Notification.Builder(c, CHANNEL).setSmallIcon(R.drawable.ic_note).setColor(0xffc4170c)
            .setContentTitle(title).setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
            .setCategory(Notification.CATEGORY_RECOMMENDATION).setWhen(time).setShowWhen(true).setAutoCancel(true)
            .setContentIntent(PendingIntent.getActivity(c, id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        // A story can be heard from its notification, without opening the app (Car.hear).
        if (story != null) n.addAction(new Notification.Action.Builder(android.graphics.drawable.Icon.createWithResource(c, R.drawable.car_play), prefs(c).getString("lang", "en").equals("ar") ? "استمع" : "Listen",
            PendingIntent.getForegroundService(c, id, new Intent(c, Car.class).setAction(Car.HEAR).putExtra("story", story).putExtra("note", id), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)).build());
        c.getSystemService(NotificationManager.class).notify(id, n.build());
    }

    /** The invitation to the news of the day, at the first check after seven in the evening in Baghdad. It has a channel of its own, so that it can be switched off alone. tools/watch.mjs sends the same to the web version. */
    private void daily() {
        java.time.ZonedDateTime now = java.time.ZonedDateTime.now(java.time.ZoneId.of("Asia/Baghdad"));
        String day = now.toLocalDate().toString();
        SharedPreferences p = prefs(this);
        if (now.getHour() < 19 || now.getHour() >= 23 || day.equals(p.getString("daily", ""))) return;
        p.edit().putString("daily", day).apply();
        boolean ar = p.getString("lang", "en").equals("ar");
        String text = ar ? "أدخلوا على التطبيق واستمعوا للاخبار الي تهمكم اليوم!" : "Open the app and listen to the news that matters to you today!";
        NotificationManager m = getSystemService(NotificationManager.class);
        m.createNotificationChannel(new NotificationChannel("daily", ar ? "تذكير يومي" : "Daily reminder", NotificationManager.IMPORTANCE_DEFAULT));
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK).setAction("daily");
        m.notify(3, new Notification.Builder(this, "daily").setSmallIcon(R.drawable.ic_note).setColor(0xffc4170c)
            .setContentTitle(ar ? "تفضلوا أغاتي!" : "Welcome!").setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
            .setCategory(Notification.CATEGORY_REMINDER).setAutoCancel(true)
            .setContentIntent(PendingIntent.getActivity(this, 3, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)).build());
        Log.i(TAG, "NP_DAILY " + day);
    }

    @Override
    public boolean onStartJob(JobParameters job) {
        if (!allowed(this)) return false;
        daily();
        work = new Thread(() -> {
            try {
                String call = question();
                new Handler(Looper.getMainLooper()).post(() -> ask(job, call));
            } catch (Exception e) {
                Log.w(TAG, "NP_CHECK failed: " + e);
                jobFinished(job, false);
            }
        });
        work.start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters job) {
        if (work != null) work.interrupt();
        close();
        return false;
    }

    /** Fetches the feeds and writes the call that asks breaking.js about them. */
    private String question() throws Exception {
        SharedPreferences p = prefs(this);
        String lang = p.getString("lang", "en");
        JSONArray feeds = new JSONArray(asset("feeds.json")), pages = new JSONArray();
        ExecutorService pool = Executors.newFixedThreadPool(4);
        int asked = 0;
        try {
            List<Future<JSONObject>> all = new ArrayList<>();
            for (int i = 0; i < feeds.length(); i++) {
                JSONObject f = feeds.getJSONObject(i);
                // The outlets of the other language are read too: they may confirm a report.
                if (f.optBoolean("alert")) all.add(pool.submit(() -> new JSONObject().put("feed", f).put("text", fetch(f.getString("url")))));
            }
            asked = all.size();
            for (Future<JSONObject> x : all) try { pages.put(x.get()); } catch (java.util.concurrent.ExecutionException e) { Log.i(TAG, "NP_CHECK missed a feed: " + e.getCause()); }
        } finally {
            pool.shutdownNow();
        }
        if (pages.length() == 0 && asked > 0) throw new IOException("no outlet answered");
        return asset("breaking.js") + "\nJSON.stringify(NPBreaking.check(" + pages + "," + JSONObject.quote(p.getString("mode", "off")) + "," + JSONObject.quote(lang) + "," + p.getString("told", "[]") + "," + System.currentTimeMillis() + "))";
    }

    /** A feed that has not changed is read from the phone, which saves the listener's data. */
    private String fetch(String url) throws IOException {
        SharedPreferences p = getSharedPreferences("feeds", MODE_PRIVATE);
        File kept = new File(getCacheDir(), "feed-" + Integer.toHexString(url.hashCode()));
        String old = kept.exists() ? p.getString(url, null) : null;
        MainActivity.Page page = MainActivity.download(url, 1_000_000, old);
        if (page == null) return new String(Files.readAllBytes(kept.toPath()), StandardCharsets.UTF_8);
        String text = MainActivity.text(page);
        if (page.mark != null) { Files.write(kept.toPath(), text.getBytes(StandardCharsets.UTF_8)); p.edit().putString(url, page.mark).apply(); }
        return text;
    }

    private String asset(String name) throws IOException {
        try (InputStream in = getAssets().open(name)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[8192];
            for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
            return out.toString("UTF-8");
        }
    }

    private void ask(JobParameters job, String call) {
        try {
            web = new WebView(this);
            web.getSettings().setJavaScriptEnabled(true);
            web.setWebViewClient(new WebViewClient() {
                private boolean asked;
                @Override public void onPageFinished(WebView v, String url) {
                    if (asked || web == null) return;
                    asked = true;
                    v.evaluateJavascript(call, r -> { answer(r); close(); jobFinished(job, false); });
                }
            });
            web.loadDataWithBaseURL(null, "<html></html>", "text/html", "utf-8", null);
        } catch (RuntimeException e) {
            // Android may be updating its browser engine at this moment. The next check will do.
            Log.w(TAG, "NP_CHECK failed: " + e);
            close();
            jobFinished(job, false);
        }
    }

    private void close() { if (web != null) { web.destroy(); web = null; } }

    private void answer(String quoted) {
        try {
            JSONObject r = new JSONObject(new JSONArray("[" + quoted + "]").getString(0));
            JSONArray alerts = r.getJSONArray("alerts");
            Log.i(TAG, "NP_CHECK read " + r.getInt("read") + " stories, alert: " + (alerts.length() == 0 ? "none" : alerts.getJSONObject(0).getString("h")));
            if (alerts.length() == 0) return;
            SharedPreferences p = prefs(this);
            String lang = p.getString("lang", "en");
            JSONArray told = new JSONArray(p.getString("told", "[]")), keep = new JSONArray();
            for (int i = Math.max(0, told.length() - 60); i < told.length(); i++) keep.put(told.get(i));
            for (int i = 0; i < alerts.length(); i++) keep.put(new JSONObject().put("h", alerts.getJSONObject(i).getString("h")).put("at", System.currentTimeMillis()));
            p.edit().putString("told", keep.toString()).apply();
            for (int i = 0; i < alerts.length(); i++) {
                JSONObject a = alerts.getJSONObject(i);
                show(this, a.getString("title"), a.getString("h"), a.put("lang", lang).toString(), a.getString("id").hashCode(), a.optLong("time", System.currentTimeMillis()));
            }
        } catch (JSONException | RuntimeException e) {
            Log.w(TAG, "NP_CHECK failed: " + e);
        }
    }
}
