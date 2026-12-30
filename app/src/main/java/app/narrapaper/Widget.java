package app.narrapaper;

import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.RemoteViews;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.TimeZone;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * The radio on the home screen, four cells wide and three high: Baghdad's clock, the dollar, and the news of Iraq one story at a time.
 * The knobs turn the news, the wide key reads it through Car.java without opening the app, and a tap on the story opens it in the app.
 * The stories are the car's (car/ar.json, car/en.json), so every one of them can be heard. It looks for new ones every half hour, when the app leaves the screen, and when it is asked to.
 */
public class Widget extends AppWidgetProvider {
    private static final String TAG = "NarraPaper", NEXT = "app.narrapaper.NEXT", PREV = "app.narrapaper.PREV", FRESH = "app.narrapaper.FRESH";
    private static final String DOLLAR = "https://raw.githubusercontent.com/HusseinKh90/Iraq-parallel-exchange-rate/main/data/daily_fx.csv";
    private static final int JOB = 3, MOST = 60;
    private static final long MINUTE = 60_000L, HOUR = 60 * MINUTE;
    /** What the radio does with a story: nothing, reading it, getting ready, or the break. */
    static final int SILENT = 0, READS = 1, WAITS = 2, BREAK = 3;
    /** One for what is quick, so that a knob answers at once, and one for what comes over the net. */
    private static final ExecutorService pool = Executors.newSingleThreadExecutor(), net = Executors.newSingleThreadExecutor();
    private static volatile String told = "";
    private static volatile int does;
    /** The picture that was shown last (draw). */
    private static String pictured;
    private static Bitmap picture;

    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences("widget", Context.MODE_PRIVATE); }
    private static String lang(Context c) { return Alerts.prefs(c).getString("lang", "ar").equals("en") ? "en" : "ar"; }
    private static int[] ids(Context c) { AppWidgetManager m = AppWidgetManager.getInstance(c); return m == null ? new int[0] : m.getAppWidgetIds(new ComponentName(c, Widget.class)); }

    /* ---------- when something happens ---------- */

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        watch(c);
        later(c, () -> draw(c), () -> { if (fetch(c, MINUTE)) draw(c); });
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle size) { later(c, () -> draw(c), null); }

    @Override
    public void onDisabled(Context c) { c.getSystemService(JobScheduler.class).cancel(JOB); }

    @Override
    public void onReceive(Context c, Intent i) {
        String a = String.valueOf(i.getAction());
        if (a.equals(FRESH)) later(c, () -> busy(c), () -> { if (fetch(c, 0) && does == SILENT) prefs(c).edit().remove("id").apply(); draw(c); });
        else if (a.equals(NEXT) || a.equals(PREV)) {
            int by = a.equals(NEXT) ? 1 : -1;
            // While the radio reads, the knob turns the radio, and that brings the widget along (told).
            if (Car.me != null && Car.me.turn(by)) return;
            later(c, () -> {
                List<JSONObject> all = stories(c);
                if (all.isEmpty()) return;
                int at = Math.floorMod(at(c, all) + by, all.size());
                prefs(c).edit().putString("id", all.get(at).optString("id")).putLong("turned", System.currentTimeMillis()).apply();
                draw(c);
            }, null);
        } else super.onReceive(c, i);
    }

    /** Work that takes longer than a broadcast may: Android waits for its end, for about ten seconds. */
    private void later(Context c, Runnable quick, Runnable slow) {
        BroadcastReceiver.PendingResult end = goAsync();
        pool.execute(() -> {
            safely(quick);
            net.execute(() -> { if (slow != null) safely(slow); net.execute(() -> { if (end != null) end.finish(); }); });
        });
    }

    private static void safely(Runnable r) { try { r.run(); } catch (RuntimeException e) { Log.w(TAG, "NP_WIDGET " + e); } }

    /** The app has news, or speaks another language now. */
    static void refresh(Context c) {
        Context a = c.getApplicationContext();
        if (ids(a).length > 0) net.execute(() -> safely(() -> { fetch(a, 5 * MINUTE); draw(a); }));
    }

    /** The radio says which story it has and what it does with it. */
    static void told(Context c, String id, int now) {
        String s = id == null ? "" : id;
        if (now == does && s.equals(told)) return;
        told = s; does = now;
        Context a = c.getApplicationContext();
        if (ids(a).length > 0) pool.execute(() -> {
            if (now != SILENT && !s.isEmpty()) prefs(a).edit().putString("id", s).putLong("turned", System.currentTimeMillis()).apply();
            safely(() -> draw(a));
        });
    }

    private static void watch(Context c) {
        JobScheduler jobs = c.getSystemService(JobScheduler.class);
        if (jobs.getPendingJob(JOB) == null) jobs.schedule(new JobInfo.Builder(JOB, new ComponentName(c, Fresh.class))
            .setPeriodic(HOUR / 2).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    /** Looks for new stories every half hour while there is a widget. */
    public static class Fresh extends JobService {
        @Override public boolean onStartJob(JobParameters p) {
            if (ids(this).length == 0) { getSystemService(JobScheduler.class).cancel(JOB); return false; }
            net.execute(() -> { safely(() -> { fetch(this, 5 * MINUTE); draw(this); }); net.execute(() -> jobFinished(p, false)); });
            return true;
        }
        @Override public boolean onStopJob(JobParameters p) { return false; }
    }

    /* ---------- what it shows ---------- */

    private static File kept(Context c, String name) { return new File(c.getFilesDir(), "widget-" + name); }

    /** Fetches what is older than this. True when there is something new. Not for the main thread. */
    private static boolean fetch(Context c, long older) {
        SharedPreferences p = prefs(c);
        String lang = lang(c);
        long now = System.currentTimeMillis();
        boolean got = false;
        if (now - p.getLong("news-" + lang, 0) >= older) try {
            byte[] b = Car.get(c.getString(R.string.site) + "car/" + lang + ".json", 3_000_000);
            new JSONObject(new String(b, StandardCharsets.UTF_8)).getJSONArray("stories");
            Files.write(kept(c, lang).toPath(), b);
            SharedPreferences.Editor e = p.edit().putLong("news-" + lang, now);
            // The newest story comes first again, unless the reader is in the middle of the others.
            if (does == SILENT && now - p.getLong("turned", 0) > 10 * MINUTE) e.remove("id");
            e.apply();
            got = true;
        } catch (IOException | JSONException e) { Log.i(TAG, "NP_WIDGET no news: " + e); }
        // Baghdad's market gives a price twice a day.
        if (now - p.getLong("asked", 0) >= 3 * HOUR) try {
            p.edit().putLong("asked", now).apply();
            String[] rows = new String(Car.get(DOLLAR, 3_000_000), StandardCharsets.UTF_8).trim().split("\\r?\\n");
            String usd = dollar(rows, now);
            if (usd != null) { p.edit().putString("usd", usd).putLong("priced", now).apply(); got = true; }
        } catch (IOException | RuntimeException e) { Log.i(TAG, "NP_WIDGET no dollar: " + e); }
        return got;
    }

    /** Dinars for 100 dollars, from the market's last day in this file, as in prices.js: none older than two weeks. */
    static String dollar(String[] rows, long now) {
        List<String> head = java.util.Arrays.asList(rows[0].split(","));
        int d = head.indexOf("date"), o = head.indexOf("baghdad_open"), z = head.indexOf("baghdad_close");
        if (d < 0 || o < 0 || z < 0) return null;
        for (int i = rows.length - 1; i > 0; i--) {
            String[] r = rows[i].split(",", -1);
            if (r.length <= Math.max(d, Math.max(o, z))) continue;
            try {
                if (now - java.time.LocalDate.parse(r[d]).toEpochDay() * 24 * HOUR > 14 * 24 * HOUR) return null;
                double v = Double.parseDouble(r[z].isEmpty() ? r[o] : r[z]);
                if (v > 500 && v < 5000) return String.format(Locale.ENGLISH, "%,d", Math.round(v * 100 / 50) * 50);
            } catch (RuntimeException e) { /* The market was closed that day. */ }
        }
        return null;
    }

    private static List<JSONObject> stories(Context c) {
        List<JSONObject> out = new ArrayList<>();
        try {
            JSONArray a = new JSONObject(new String(Files.readAllBytes(kept(c, lang(c)).toPath()), StandardCharsets.UTF_8)).getJSONArray("stories");
            for (int i = 0; i < a.length() && out.size() < MOST; i++) if (a.getJSONObject(i).optString("region").equals("iraq")) out.add(a.getJSONObject(i));
        } catch (IOException | JSONException e) { /* None yet. */ }
        return out;
    }

    private static int at(Context c, List<JSONObject> all) {
        String id = prefs(c).getString("id", "");
        for (int i = 0; i < all.size(); i++) if (all.get(i).optString("id").equals(id)) return i;
        return 0;
    }

    private static void busy(Context c) {
        RemoteViews v = new RemoteViews(c.getPackageName(), lang(c).equals("ar") ? R.layout.widget_ar : R.layout.widget_en);
        v.setTextViewText(R.id.w_time, lang(c).equals("ar") ? "جارٍ التحديث" : "Refreshing");
        AppWidgetManager.getInstance(c).partiallyUpdateAppWidget(ids(c), v);
    }

    /** Draws every widget. The story's words come at once, its picture when it is there. Not for the main thread. */
    private static synchronized void draw(Context c) {
        if (ids(c).length == 0) return;
        List<JSONObject> all = stories(c);
        int at = at(c, all);
        JSONObject s = all.isEmpty() ? null : all.get(at);
        String pic = s == null || s.isNull("pic") ? null : s.optString("pic", null);
        boolean have = pic != null && pic.equals(pictured);
        put(c, lang(c).equals("ar"), all.size(), at, s, have ? picture : null);
        if (pic != null && !have) net.execute(() -> safely(() -> hang(c, pic)));
    }

    /** Fetches a picture, unless the reader has turned on already. */
    private static void hang(Context c, String pic) {
        List<JSONObject> all = stories(c);
        if (all.isEmpty() || !pic.equals(all.get(at(c, all)).optString("pic"))) return;
        try (InputStream in = c.getContentResolver().openInputStream(Art.of(pic))) {
            Bitmap b = BitmapFactory.decodeStream(in);
            if (b == null) return;
            synchronized (Widget.class) { picture = b; pictured = pic; draw(c); }
        } catch (IOException e) { Log.i(TAG, "NP_WIDGET no picture: " + e); }
    }

    private static void put(Context c, boolean ar, int many, int at, JSONObject s, Bitmap pic) {
        SharedPreferences p = prefs(c);
        RemoteViews v = new RemoteViews(c.getPackageName(), ar ? R.layout.widget_ar : R.layout.widget_en);
        String usd = System.currentTimeMillis() - p.getLong("priced", 0) < 7 * 24 * HOUR ? p.getString("usd", null) : null;
        v.setTextViewText(R.id.w_price, usd == null ? "" : "$100 = " + usd);
        v.setContentDescription(R.id.w_price, usd == null ? null : ar ? "سعر 100 دولار في بغداد: " + usd + " دينار" : "100 US dollars in Baghdad: " + usd + " IQD");
        v.setContentDescription(R.id.w_clock, ar ? "الساعة في بغداد" : "The time in Baghdad");
        Intent app = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        v.setOnClickPendingIntent(R.id.w_top, PendingIntent.getActivity(c, 100, app, PendingIntent.FLAG_IMMUTABLE));
        int now = s != null && (told.isEmpty() || told.equals(s.optString("id"))) ? does : SILENT;
        v.setTextViewText(R.id.w_head, s != null ? s.optString("h") : ar ? "لا توجد أخبار بعد. تحقق من الاتصال ثم اضغط زر التحديث." : "No news yet. Check your connection, then press the refresh key.");
        v.setTextViewText(R.id.w_time, now == READS ? ar ? "على الهواء" : "On air" : s == null ? "" : time(s.optLong("time"), ar));
        v.setTextViewText(R.id.w_count, s == null ? "" : at + 1 + " / " + many);
        v.setImageViewBitmap(R.id.w_scale, scale(ar, many < 2 ? 0 : at / (float) (many - 1)));
        v.setInt(R.id.w_glass, "setBackgroundResource", now == SILENT ? R.drawable.w_glass : R.drawable.w_glass_on);
        if (pic != null) v.setImageViewBitmap(R.id.w_picture, pic);
        v.setViewVisibility(R.id.w_picture, pic != null ? View.VISIBLE : View.INVISIBLE);
        v.setImageViewResource(R.id.w_icon, now == SILENT ? R.drawable.car_play : R.drawable.car_pause);
        v.setViewVisibility(R.id.w_icon, now == BREAK ? View.GONE : View.VISIBLE);
        String say = now == BREAK ? ar ? "فاصل قصير" : "Short break" : now == WAITS ? ar ? "لحظة" : "Wait" : now == READS ? ar ? "إيقاف" : "Pause" : ar ? "استمع" : "Listen";
        v.setTextViewText(R.id.w_say, say);
        v.setContentDescription(R.id.w_play, now == READS || now == WAITS ? ar ? "أوقف القراءة" : "Pause the reading" : now == BREAK ? say : ar ? "استمع إلى الخبر" : "Listen to this story");
        v.setContentDescription(R.id.w_prev, ar ? "الخبر السابق" : "Previous story");
        v.setContentDescription(R.id.w_next, ar ? "الخبر التالي" : "Next story");
        v.setContentDescription(R.id.w_fresh, ar ? "حدّث الأخبار" : "Refresh the news");
        v.setOnClickPendingIntent(R.id.w_prev, press(c, PREV));
        v.setOnClickPendingIntent(R.id.w_next, press(c, NEXT));
        v.setOnClickPendingIntent(R.id.w_fresh, press(c, FRESH));
        Intent story = new Intent(app).setAction("widget");
        if (s != null) try {
            String x = new JSONObject().put("id", s.getString("id")).put("h", s.getString("h")).put("lang", ar ? "ar" : "en").put("iraq", true).toString();
            story.putExtra("story", x);
            v.setOnClickPendingIntent(R.id.w_play, PendingIntent.getForegroundService(c, 101, new Intent(c, Car.class).setAction(Car.TURN).putExtra("story", x).putExtra("all", true), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        } catch (JSONException ignored) { } else v.setOnClickPendingIntent(R.id.w_play, press(c, FRESH));
        v.setOnClickPendingIntent(R.id.w_story, PendingIntent.getActivity(c, 102, story, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        for (int id : ids(c)) {
            // In a low widget the headline needs the dial's room.
            int high = m.getAppWidgetOptions(id).getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT);
            v.setViewVisibility(R.id.w_scale, high > 0 && high < 215 ? View.GONE : View.VISIBLE);
            m.updateAppWidget(id, v);
        }
        Log.i(TAG, "NP_WIDGET " + (s == null ? "empty" : s.optString("id") + " " + (at + 1) + "/" + many) + " does " + now + (pic == null ? "" : " with its picture") + (usd == null ? "" : ", dollar " + usd));
    }

    private static PendingIntent press(Context c, String what) { return PendingIntent.getBroadcast(c, 0, new Intent(c, Widget.class).setAction(what), PendingIntent.FLAG_IMMUTABLE); }

    /** The hour in Baghdad, which stays true however long the widget waits for its next look; with the day when it is not today's. */
    private static String time(long t, boolean ar) {
        TimeZone z = TimeZone.getTimeZone("Asia/Baghdad");
        SimpleDateFormat hour = new SimpleDateFormat("HH:mm", Locale.ENGLISH), day = new SimpleDateFormat("d/M", Locale.ENGLISH);
        hour.setTimeZone(z); day.setTimeZone(z);
        Date at = new Date(t);
        return day.format(at).equals(day.format(new Date())) ? hour.format(at) : day.format(at) + (ar ? "، " : ", ") + hour.format(at);
    }

    /** The radio's dial: the needle moves with every story, from the side where the language begins. */
    private static Bitmap scale(boolean ar, float at) {
        int w = 480, h = 33;
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(0xff8d7a50);
        for (int i = 0; i <= 40; i++) { float x = 3 + i * (w - 6) / 40f; c.drawRect(x - 1, i % 5 == 0 ? 8 : 18, x + 1, h - 2, p); }
        c.drawRect(2, h - 3, w - 2, h - 1, p);
        p.setColor(0xffc4170c);
        float x = 4 + (ar ? 1 - at : at) * (w - 8);
        c.drawRect(x - 3, 0, x + 3, h, p);
        return b;
    }
}
