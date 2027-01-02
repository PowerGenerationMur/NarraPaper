package app.narrapaper;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.Icon;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaDescription;
import android.media.MediaMetadata;
import android.media.MediaPlayer;
import android.media.browse.MediaBrowser.MediaItem;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.service.media.MediaBrowserService;
import android.text.format.DateUtils;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * The radio on the screen of a car (Android Auto). The car draws the lists and the keys itself; this gives it the stories that the announcers have read,
 * plays them one after the other, and hangs the story's picture in a wooden radio. It works without the app being open. The stories come from car/ar.json and car/en.json (tools/car.mjs).
 * There is only one radio: while the app is on the phone's screen its page plays, the car shows the same story at the same second, and the car's keys work the page (follow, key).
 * When the app leaves the screen this goes on from there (left), and when it comes back the page takes over again (offer).
 * A notification's "Listen" comes here as well (hear): that one story is read, and then this goes away.
 * The widget on the home screen works the same way (toggle), but there the news goes on, and each change is told to it (Widget.told).
 * What it hands out is public news, so any app that asks may browse it.
 */
public class Car extends MediaBrowserService {
    private static final String TAG = "NarraPaper", CHANNEL = "radio", SPEED = "speed", SECTION = "section";
    static final String HEAR = "app.narrapaper.HEAR", KEY = "app.narrapaper.KEY", TURN = "app.narrapaper.TURN";
    private static final float[] RATES = {1f, 1.2f, 1.4f, 0.8f};
    private static final int BREAK_AFTER = 5;
    /** True while it speaks: an update then waits (Update). */
    static volatile boolean playing;
    /** For the page: 0 when there is no radio, otherwise a number for this one, which is odd while a car listens. */
    static volatile int link;
    private static int made;
    /** Only for the main thread. */
    static Car me;

    /** One thing to play: a story, or a part of the break. */
    private static class Item { String id, key, title, region, audio, picture; long time; double seconds; }

    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService pool = Executors.newFixedThreadPool(3);
    private final Map<String, JSONObject> kept = new HashMap<>();
    private final Map<String, Long> read = new HashMap<>();
    private MediaSession session;
    private MediaPlayer player;
    private AudioFocusRequest focus;
    private List<Item> queue = new ArrayList<>();
    /** The parts of the break that are still to come. */
    private final List<Item> pause = new ArrayList<>();
    private String section = "iraq", heard = "";
    private int at, since, breaks, lost, turn;
    /** The story the listener went back to: it doesn't count, and no break comes before it. */
    private String back;
    private boolean prepared, want, again, brk, front, noisy;
    private Bitmap cover;
    /** The page leads: what it plays, and where it was at a moment. */
    private boolean led, asked, opening, onPlay, onWait;
    private Item shown;
    private double onSpot;
    private long onTime;
    /** The story that was asked for from its notification, and what keeps the phone awake until its recording is there. */
    private String one;
    /** It was asked for from the widget: the news goes on after it. */
    private boolean all;
    private PowerManager.WakeLock awake;
    /** Where in the story to begin, in milliseconds. */
    private int from;

    private final BroadcastReceiver unplugged = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) { hold(); }
    };

    @Override
    public void onCreate() {
        super.onCreate();
        me = this;
        link = ++made * 2;
        section = prefs().getString("section", ar() ? "iraq" : "en");
        session = new MediaSession(this, "NarraPaper");
        session.setSessionActivity(PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE));
        session.setCallback(new Keys(), main);
        state(PlaybackState.STATE_NONE);
        setSessionToken(session.getSessionToken());
        AudioAttributes voice = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
        focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN).setAudioAttributes(voice).setWillPauseWhenDucked(true).setOnAudioFocusChangeListener(f -> {
            if (f == AudioManager.AUDIOFOCUS_GAIN) { if (again) go(); }
            else { boolean was = want; hold(); again = was && f != AudioManager.AUDIOFOCUS_LOSS; }
        }, main).build();
    }

    private SharedPreferences prefs() { return getSharedPreferences("car", MODE_PRIVATE); }
    /** The language of the app on this phone. */
    private boolean ar() { return Alerts.prefs(this).getString("lang", "ar").equals("ar"); }
    private static String lang(String section) { return section.startsWith("en") ? "en" : "ar"; }
    private boolean arabic() { return lang(section).equals("ar"); }

    /* ---------- what the car lists ---------- */

    @Override
    public BrowserRoot onGetRoot(String app, int uid, Bundle hints) {
        if (app.equals("com.google.android.projection.gearhead") || app.endsWith(".cartest")) link |= 1;
        Bundle b = new Bundle();
        b.putBoolean("android.media.browse.CONTENT_STYLE_SUPPORTED", true);
        b.putInt("android.media.browse.CONTENT_STYLE_PLAYABLE_HINT", 1);
        b.putInt("android.media.browse.CONTENT_STYLE_BROWSABLE_HINT", 1);
        return new BrowserRoot("root", b);
    }

    @Override
    public void onLoadChildren(String parent, Result<List<MediaItem>> result) {
        List<MediaItem> out = new ArrayList<>();
        if (parent.equals("root")) {
            String[][] all = {{"iraq", "العراق"}, {"world", "بقية العالم"}, {"en-iraq", "Iraq"}, {"en-world", "World"}};
            for (int i = 0; i < 4; i++) { String[] x = all[ar() ? i : (i + 2) % 4]; out.add(new MediaItem(new MediaDescription.Builder().setMediaId(x[0]).setTitle(x[1]).build(), MediaItem.FLAG_BROWSABLE)); }
            result.sendResult(out);
            return;
        }
        result.detach();
        pool.execute(() -> {
            for (Item x : list(parent)) out.add(new MediaItem(describe(x, parent), MediaItem.FLAG_PLAYABLE));
            Log.i(TAG, "NP_CAR " + parent + ": " + out.size() + " stories");
            result.sendResult(out);
        });
    }

    private static boolean fits(Item x, String query) {
        for (String w : query.toLowerCase().trim().split("\\s+")) if (!x.title.toLowerCase().contains(w)) return false;
        return true;
    }

    private MediaDescription describe(Item x, String in) {
        MediaDescription.Builder b = new MediaDescription.Builder().setMediaId(in + "/" + x.id).setTitle(x.title).setSubtitle(age(x, lang(in).equals("ar")));
        if (x.picture != null) b.setIconUri(Art.of(x.picture));
        return b.build();
    }

    private static String age(Item x, boolean ar) {
        long m = Math.max(1, (System.currentTimeMillis() - x.time) / DateUtils.MINUTE_IN_MILLIS), h = m / 60, d = h / 24;
        if (!ar) return m < 60 ? m + " min ago" : h < 24 ? h + " h ago" : d + (d == 1 ? " day ago" : " days ago");
        return m < 60 ? "قبل " + m + " دقيقة" : h == 1 ? "قبل ساعة" : h == 2 ? "قبل ساعتين" : h < 11 ? "قبل " + h + " ساعات" : h < 24 ? "قبل " + h + " ساعة" : d == 1 ? "أمس" : d == 2 ? "قبل يومين" : "قبل " + d + " أيام";
    }

    /** The stories of one section, the newest first; what the phone kept, when there is no connection. Not for the main thread. */
    private List<Item> list(String section) {
        List<Item> out = new ArrayList<>();
        String region = section.endsWith("world") ? "world" : "iraq";
        try {
            JSONArray a = stories(lang(section)).getJSONArray("stories");
            for (int i = 0; i < a.length() && out.size() < 60; i++) {
                JSONObject s = a.getJSONObject(i);
                if (!s.getString("region").equals(region)) continue;
                Item x = new Item();
                x.id = s.getString("id"); x.key = s.getString("key"); x.title = s.getString("h"); x.region = region; x.time = s.getLong("time"); x.seconds = s.optDouble("sec", 0);
                x.audio = "voice/" + x.key + ".mp3";
                x.picture = s.isNull("pic") ? null : s.optString("pic", null);
                out.add(x);
            }
        } catch (JSONException | IOException | RuntimeException e) { Log.w(TAG, "NP_CAR no list: " + e); }
        return out;
    }

    private JSONObject stories(String lang) throws IOException, JSONException {
        synchronized (kept) {
            Long t = read.get(lang);
            if (t != null && System.currentTimeMillis() - t < 60_000) return kept.get(lang);
            File f = new File(getCacheDir(), "car-" + lang);
            JSONObject x;
            try {
                byte[] b = get(address("car/" + lang + ".json"), 3_000_000);
                x = new JSONObject(new String(b, StandardCharsets.UTF_8));
                x.getJSONArray("stories");
                Files.write(f.toPath(), b);
                read.put(lang, System.currentTimeMillis());
            } catch (IOException | JSONException e) {
                if (kept.containsKey(lang)) return kept.get(lang);
                if (!f.exists()) throw e;
                x = new JSONObject(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
            }
            kept.put(lang, x);
            return x;
        }
    }

    private String address(String path) { return path.startsWith("http") ? path : getString(R.string.site) + path; }

    static byte[] get(String address, int most) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(address).openConnection();
        try {
            c.setConnectTimeout(10000);
            c.setReadTimeout(20000);
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            try (InputStream in = c.getInputStream()) { for (int n; (n = in.read(b)) > 0; ) { out.write(b, 0, n); if (out.size() > most) throw new IOException("too large"); } }
            return out.toByteArray();
        } finally { c.disconnect(); }
    }

    /* ---------- one radio with the page ---------- */

    /** Gives a key to the page when it is the one that plays, or has the screen while this is silent. */
    private void key(String k, Object v, Runnable own) {
        if (!led && want) { own.run(); return; }
        if (!MainActivity.key(k, v, ok -> { if (!ok) { alone(); own.run(); } })) { alone(); own.run(); }
    }

    /** What the page shows and plays now, several times a second when something changes. */
    void follow(JSONObject x) {
        if (opening) return;
        if (!led) {
            if (!asked && !queue.isEmpty()) { offer(); return; }
            if (want && !x.optBoolean("play")) return;
            lead();
        }
        try {
            if (x.has("q")) {
                section = x.getString("in");
                prefs().edit().putString("section", section).apply();
                JSONArray a = x.getJSONArray("q");
                List<Item> all = new ArrayList<>();
                for (int i = 0; i < a.length(); i++) all.add(item(a.getJSONObject(i)));
                fill(all);
            }
            at = Math.max(0, Math.min(queue.size() - 1, x.optInt("at")));
            since = x.optInt("n", since);
            float r = (float) x.optDouble("rate", 1);
            if (r != rate()) prefs().edit().putFloat("rate", r).apply();
            if (onPlay != x.optBoolean("play")) Log.i(TAG, "NP_CAR the app " + (onPlay ? "holds" : "plays"));
            onPlay = x.optBoolean("play"); onWait = x.optBoolean("wait"); onSpot = x.optDouble("pos", 0); onTime = SystemClock.elapsedRealtime();
            Item i = item(x);
            boolean rest = x.optBoolean("brk");
            if (shown == null || rest != brk || !rest && !i.id.equals(shown.id)) {
                brk = rest;
                shown = i;
                if (!rest) heard = i.id;
                turn++;
                show(i);
                Log.i(TAG, "NP_CAR follows the app: " + i.title);
            }
            if (onPlay) session.setActive(true);
            state();
        } catch (JSONException e) { Log.w(TAG, "NP_CAR " + e); }
    }

    private static Item item(JSONObject s) throws JSONException {
        Item x = new Item();
        x.id = s.optString("id"); x.title = s.getString("h"); x.region = s.optString("region"); x.time = s.optLong("time"); x.seconds = s.optDouble("sec", 0);
        x.audio = s.optString("audio"); x.picture = s.isNull("pic") || s.optString("pic").isEmpty() ? null : s.optString("pic");
        return x;
    }

    /** The app came to the screen while this holds a story: the page goes on with it. */
    private void offer() {
        asked = true;
        try {
            Item x = queue.get(at);
            JSONObject o = new JSONObject().put("id", x.id).put("h", x.title).put("lang", lang(section)).put("region", section.endsWith("world") ? "world" : "iraq").put("n", brk ? BREAK_AFTER + 1 : x.id.equals(back) ? Math.min(since, BREAK_AFTER) : since)
                .put("pos", brk ? 0 : spot() / 1000.0).put("play", want).put("rate", Double.parseDouble(Float.toString(rate())));
            MainActivity.key("take", o, ok -> { Log.i(TAG, "NP_CAR gives " + x.title + (ok ? " to the app" : ", which the app does not have")); if (ok) lead(); });
        } catch (JSONException | RuntimeException e) { Log.w(TAG, "NP_CAR " + e); }
    }

    private void lead() {
        led = true;
        one = null;
        shown = null;
        want = again = playing = brk = false;
        from = 0;
        pause.clear();
        drop();
        quiet();
        Widget.told(this, null, Widget.SILENT);
        getSystemService(AudioManager.class).abandonAudioFocusRequest(focus);
        if (front) { stopForeground(STOP_FOREGROUND_REMOVE); front = false; }
        stopSelf();
    }

    /** This plays again; it knows the page's stories and where the page was. */
    private void alone() {
        if (!led) return;
        from = brk || queue.isEmpty() || shown == null || !queue.get(at).id.equals(shown.id) ? 0 : (int) spot();
        led = asked = brk = false;
    }

    /** The app leaves the screen. In a car the news goes on. */
    void left() {
        asked = false;
        if (!led) return;
        boolean go = onPlay && (link & 1) == 1;
        alone();
        if (queue.isEmpty()) return;
        Log.i(TAG, "NP_CAR " + (go ? "goes on at " : "holds at ") + from / 1000 + " s");
        if (go) start(); else state();
    }

    /** Where the story is, in milliseconds. */
    private long spot() {
        if (led) return (long) (1000 * onSpot + (onPlay && !onWait ? (SystemClock.elapsedRealtime() - onTime) * (brk ? 1f : rate()) : 0));
        return prepared ? player.getCurrentPosition() : from;
    }

    @Override
    public boolean onUnbind(Intent i) { link &= ~1; return super.onUnbind(i); }

    /* ---------- the keys ---------- */

    private class Keys extends MediaSession.Callback {
        @Override public void onPlay() { key("play", null, () -> { if (queue.isEmpty()) open(section, null); else go(); }); }
        @Override public void onPause() { key("pause", null, Car.this::hold); }
        @Override public void onStop() { key("pause", null, () -> { hold(); leave(); }); }
        @Override public void onSkipToNext() { key("next", null, () -> move(1)); }
        /** As on every player: first back to the beginning of the story, then to the one before. */
        @Override public void onSkipToPrevious() { key("prev", null, () -> { if (!brk && prepared && player.getCurrentPosition() > 5000) { player.seekTo(0); state(); } else move(-1); }); }
        @Override public void onSkipToQueueItem(long id) { if (!brk && id >= 0 && id < queue.size()) { Item x = queue.get((int) id); key("story", pick(section, x), () -> { at = (int) id; from = 0; start(); }); } }
        @Override public void onSeekTo(long to) { key("seek", to / 1000.0, () -> { if (!brk && prepared) { player.seekTo((int) to); state(); } }); }
        @Override public void onFastForward() { jump(10_000); }
        @Override public void onRewind() { jump(-10_000); }
        @Override public void onPlayFromMediaId(String id, Bundle extras) { int i = id.indexOf('/'); if (i < 0) open(id, null); else open(id.substring(0, i), id.substring(i + 1)); }
        @Override public void onPlayFromSearch(String query, Bundle extras) { seek(query == null ? "" : query); }
        @Override public void onCustomAction(String action, Bundle extras) {
            if (action.equals(SPEED)) key("speed", null, () -> {
                int i = 0; while (i < RATES.length && RATES[i] != rate()) i++;
                prefs().edit().putFloat("rate", RATES[(i + 1) % RATES.length]).apply();
                speed(); state();
            }); else if (action.equals(SECTION) && !brk) open(section.endsWith("world") ? section.replace("world", "iraq") : section.replace("iraq", "world"), null);
        }
    }

    private float rate() { return prefs().getFloat("rate", 1f); }
    private void jump(int by) { if (led) key("seek", Math.max(0, spot() + by) / 1000.0, () -> { }); else if (!brk && prepared) { player.seekTo(Math.max(0, Math.min(player.getDuration() - 500, player.getCurrentPosition() + by))); state(); } }

    /** Opens a section at one story, or at its newest. */
    private void open(String where, String story) {
        one = null;
        if (!where.matches("(en-)?(iraq|world)")) where = where.startsWith("en") ? "en-iraq" : "iraq";
        String s = where;
        opening = true;
        if (!led) want = true;
        state(PlaybackState.STATE_CONNECTING);
        int my = ++turn;
        pool.execute(() -> { List<Item> a = list(s); main.post(() -> { if (my == turn) fill(s, a, story); }); });
    }

    private void seek(String query) {
        one = null;
        opening = true;
        if (!led) want = true;
        state(PlaybackState.STATE_CONNECTING);
        int my = ++turn;
        pool.execute(() -> {
            String[] all = arabic() ? new String[] {"iraq", "world", "en-iraq", "en-world"} : new String[] {"en-iraq", "en-world", "iraq", "world"};
            if (!query.trim().isEmpty()) for (String s : all) { List<Item> a = list(s); for (Item x : a) if (fits(x, query)) { main.post(() -> { if (my == turn) fill(s, a, x.id); }); return; } }
            List<Item> a = list(section);
            main.post(() -> { if (my == turn) fill(section, a, null); });
        });
    }

    private void fill(String where, List<Item> a, String story) {
        if (a.isEmpty()) { opening = false; if (led) state(); else fail(); return; }
        Item x = a.get(0);
        for (Item i : a) if (i.id.equals(story)) x = i;
        Item first = x;
        if (!MainActivity.key("story", pick(where, x), ok -> { if (ok) { opening = false; lead(); } else begin(where, a, first); })) begin(where, a, first);
    }

    private static JSONObject pick(String where, Item x) {
        try { return new JSONObject().put("id", x.id).put("h", x.title).put("lang", lang(where)).put("region", where.endsWith("world") ? "world" : "iraq"); } catch (JSONException e) { return new JSONObject(); }
    }

    private void begin(String where, List<Item> a, Item first) {
        led = opening = brk = false;
        section = where;
        prefs().edit().putString("section", where).apply();
        fill(a);
        at = a.indexOf(first);
        lost = from = 0;
        if (all) { one = null; all = false; }
        start();
    }

    private void fill(List<Item> a) {
        queue = a;
        List<MediaSession.QueueItem> q = new ArrayList<>();
        for (int i = 0; i < a.size(); i++) q.add(new MediaSession.QueueItem(describe(a.get(i), section), i));
        session.setQueue(q);
        session.setQueueTitle(title(section));
    }

    private static String title(String where) { return where.equals("iraq") ? "العراق" : where.equals("world") ? "بقية العالم" : where.equals("en-iraq") ? "Iraq" : "World"; }

    /** The widget's knobs. False when nothing is being read: then the widget turns on its own. */
    boolean turn(int by) {
        if (led || !want) return false;
        if (!opening) move(by);
        return true;
    }

    /** Nobody passes the break. */
    private void move(int by) {
        if (brk || queue.isEmpty()) return;
        one = null;
        if (at + by >= queue.size()) { open(section, null); return; }
        at = Math.max(0, at + by);
        back = by < 0 ? queue.get(at).id : null;
        from = 0;
        start();
    }

    /* ---------- playing ---------- */

    /** Begins the story at the needle. After every five stories the break comes first, as in the app; a radio that was just turned on begins with the news. */
    private void start() {
        Item x = queue.get(at);
        turn++;
        opening = false;
        want = true;
        boolean returned = x.id.equals(back);
        if (!brk && !x.id.equals(heard)) { heard = x.id; if (!returned) since++; }
        if (!brk && !returned && since > BREAK_AFTER) { int then = from; from = 0; if (rest()) return; from = then; }
        play(x);
    }

    private boolean rest() {
        try {
            JSONObject b = kept.get(lang(section)).getJSONObject("breaks");
            JSONArray a = b.getJSONArray("parts");
            if (a.length() == 0) return false;
            JSONObject x = a.getJSONObject(prefs().getInt("breaks", 0) % a.length());
            pause.clear();
            for (JSONObject p : new JSONObject[] {x.getJSONObject("open"), b.getJSONObject("music"), x.getJSONObject("back")}) {
                Item i = new Item();
                i.title = x.getJSONObject("open").getString("say"); i.audio = "breaks/" + p.getString("src"); i.seconds = p.optDouble("sec", 5);
                pause.add(i);
            }
            brk = true;
            Log.i(TAG, "NP_CAR break");
            play(pause.remove(0));
            return true;
        } catch (JSONException | RuntimeException e) { return false; }
    }

    private void over() {
        if (brk) {
            if (!pause.isEmpty()) { play(pause.remove(0)); return; }
            brk = false;
            since = 1;
            prefs().edit().putInt("breaks", prefs().getInt("breaks", 0) + 1).apply();
            play(queue.get(at));
        } else if (one != null && (link & 1) == 0) leave(); else move(1);
    }

    private void play(Item x) {
        drop();
        if (!grab()) { want = false; state(PlaybackState.STATE_PAUSED); return; }
        show(x);
        state(PlaybackState.STATE_BUFFERING);
        MediaPlayer p = player = new MediaPlayer();
        int my = turn;
        p.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
        p.setAudioAttributes(focus.getAudioAttributes());
        p.setOnPreparedListener(m -> { if (m != player) return; prepared = true; lost = 0; if (from > 0 && !brk) m.seekTo(from); from = 0; if (want) { speed(); if (!m.isPlaying()) m.start(); playing = true; Log.i(TAG, "NP_CAR plays " + x.audio + ", " + m.getDuration() / 1000 + " s"); } state(); });
        p.setOnCompletionListener(m -> { if (m == player) over(); });
        p.setOnErrorListener((m, a, b) -> { if (m == player) { Log.w(TAG, "NP_CAR lost " + x.audio + " " + a + " " + b); if (++lost > 3 && !brk) fail(); else over(); } return true; });
        try { p.setDataSource(address(x.audio)); p.prepareAsync(); } catch (IOException | RuntimeException e) { fail(); }
        raise();
    }

    /** The break always plays at its own speed. */
    private void speed() {
        if (!prepared) return;
        try { if (want) player.setPlaybackParams(player.getPlaybackParams().setSpeed(brk ? 1f : rate())); } catch (RuntimeException e) { Log.w(TAG, "NP_CAR speed: " + e); }
    }

    private void go() {
        if (queue.isEmpty()) { open(section, null); return; }
        if (!grab()) return;
        want = true;
        if (player == null) { start(); return; }
        if (prepared) { speed(); player.start(); playing = true; }
        raise();
        state();
    }

    private void hold() {
        if (one != null && opening) { leave(); return; }
        want = again = false;
        playing = false;
        if (prepared && player.isPlaying()) player.pause();
        quiet();
        state();
        if (front) { stopForeground(STOP_FOREGROUND_DETACH); front = false; }
    }

    private void quiet() { if (noisy) { unregisterReceiver(unplugged); noisy = false; } }

    private boolean grab() {
        again = false;
        if (getSystemService(AudioManager.class).requestAudioFocus(focus) != AudioManager.AUDIOFOCUS_REQUEST_GRANTED) return false;
        if (!noisy) { registerReceiver(unplugged, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY)); noisy = true; }
        session.setActive(true);
        return true;
    }

    private void drop() {
        prepared = false;
        if (player != null) { MediaPlayer p = player; player = null; p.release(); }
    }

    private void fail() {
        drop();
        want = playing = brk = false;
        if (one != null) { leave(); return; }
        Widget.told(this, null, Widget.SILENT);
        session.setPlaybackState(new PlaybackState.Builder().setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PLAY_FROM_MEDIA_ID).setState(PlaybackState.STATE_ERROR, 0, 0)
            .setErrorMessage(ar() ? "تعذّر الوصول إلى الأخبار. تحقق من الاتصال." : "The news can't be reached. Check your connection.").build());
    }

    private void leave() {
        turn++;
        drop();
        want = again = playing = brk = opening = false;
        one = null;
        all = false;
        Widget.told(this, null, Widget.SILENT);
        wake(false);
        quiet();
        getSystemService(AudioManager.class).abandonAudioFocusRequest(focus);
        session.setActive(false);
        stopForeground(STOP_FOREGROUND_REMOVE);
        front = false;
        stopSelf();
    }

    /* ---------- what the car shows ---------- */

    private void state() { if (led) state(!onPlay ? PlaybackState.STATE_PAUSED : onWait ? PlaybackState.STATE_BUFFERING : PlaybackState.STATE_PLAYING); else state(!prepared && want ? PlaybackState.STATE_BUFFERING : want ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED); }

    private void state(int s) {
        long can = PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE | PlaybackState.ACTION_STOP | PlaybackState.ACTION_PLAY_FROM_MEDIA_ID | PlaybackState.ACTION_PLAY_FROM_SEARCH;
        if (!brk) can |= PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_SKIP_TO_QUEUE_ITEM | PlaybackState.ACTION_SEEK_TO | PlaybackState.ACTION_FAST_FORWARD | PlaybackState.ACTION_REWIND;
        PlaybackState.Builder b = new PlaybackState.Builder().setActions(can).setActiveQueueItemId(at).setState(s, spot(), s == PlaybackState.STATE_PLAYING ? brk ? 1f : rate() : 0);
        if (!brk) {
            float r = rate();
            b.addCustomAction(new PlaybackState.CustomAction.Builder(SPEED, (ar() ? "السرعة " : "Speed ") + r + "×", r == 1f ? R.drawable.car_1 : r == 1.2f ? R.drawable.car_12 : r == 1.4f ? R.drawable.car_14 : R.drawable.car_08).build());
            b.addCustomAction(new PlaybackState.CustomAction.Builder(SECTION, title(section.endsWith("world") ? section.replace("world", "iraq") : section.replace("iraq", "world")), R.drawable.car_dial).build());
        }
        session.setPlaybackState(b.build());
        if (front) getSystemService(NotificationManager.class).notify(7, note());
        String id = led ? shown == null ? null : shown.id : opening ? one : queue.isEmpty() ? null : queue.get(at).id;
        Widget.told(this, id, !(led ? onPlay : want) ? Widget.SILENT : brk ? Widget.BREAK : s == PlaybackState.STATE_PLAYING ? Widget.READS : Widget.WAITS);
    }

    private void show(Item x) {
        cover = null;
        tell(x);
        int my = turn;
        boolean rest = brk;
        pool.execute(() -> {
            Bitmap p = null;
            if (x.picture != null) try { p = small(get(address(x.picture), 6_000_000), 640); } catch (IOException | RuntimeException ignored) { }
            Bitmap c = radio(p, rest ? (arabic() ? (Update.STORE ? "فاصل قصير" : "فاصل إعلاني قصير") : "A short break") : title(section));
            main.post(() -> { if (my != turn || rest != brk) return; cover = c; tell(x); if (front) state(); });
        });
    }

    private void tell(Item x) {
        MediaMetadata.Builder b = new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_MEDIA_ID, String.valueOf(x.id)).putString(MediaMetadata.METADATA_KEY_TITLE, x.title).putString(MediaMetadata.METADATA_KEY_DISPLAY_TITLE, x.title)
            .putString(MediaMetadata.METADATA_KEY_ARTIST, brk ? (arabic() ? (Update.STORE ? "فاصل قصير" : "فاصل إعلاني قصير") : "A short break") : title(section) + (arabic() ? "، " : ", ") + age(x, arabic()))
            .putString(MediaMetadata.METADATA_KEY_ALBUM, "NarraPaper").putLong(MediaMetadata.METADATA_KEY_DURATION, (long) (x.seconds * 1000));
        b.putString(MediaMetadata.METADATA_KEY_DISPLAY_SUBTITLE, brk ? "NarraPaper" : age(x, arabic()));
        if (cover != null) b.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, cover);
        session.setMetadata(b.build());
    }

    static Bitmap small(byte[] b, int side) {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        BitmapFactory.decodeByteArray(b, 0, b.length, o);
        o.inSampleSize = Math.max(1, Math.min(o.outWidth, o.outHeight) / side);
        o.inJustDecodeBounds = false;
        return BitmapFactory.decodeByteArray(b, 0, b.length, o);
    }

    /** The app's wooden radio, with the story's picture in its window and the name of the section on the lit dial. */
    private static Bitmap radio(Bitmap picture, String word) {
        int n = 640;
        Bitmap out = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(out);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        p.setShader(new LinearGradient(0, 0, 0, n, new int[] {0xff8a5230, 0xff61331a, 0xff2c1408}, null, Shader.TileMode.CLAMP));
        c.drawRect(0, 0, n, n, p);
        p.setShader(null);
        RectF win = new RectF(34, 34, n - 34, 430);
        frame(c, p, win);
        c.save();
        Path hole = new Path();
        hole.addRoundRect(win, 22, 22, Path.Direction.CW);
        c.clipPath(hole);
        p.setColor(0xff1a0d06);
        c.drawRect(win, p);
        if (picture != null) {
            float k = Math.max(win.width() / picture.getWidth(), win.height() / picture.getHeight()), w = picture.getWidth() * k, h = picture.getHeight() * k;
            c.drawBitmap(picture, null, new RectF(win.centerX() - w / 2, win.centerY() - h / 2, win.centerX() + w / 2, win.centerY() + h / 2), p);
        } else text(c, p, "NarraPaper", win.centerX(), win.centerY() + 24, 76, 0xffecca93);
        c.restore();
        RectF dial = new RectF(150, 466, n - 150, 566);
        frame(c, p, dial);
        p.setShader(new LinearGradient(0, dial.top, 0, dial.bottom, 0xfffdeeb5, 0xffe9a94f, Shader.TileMode.CLAMP));
        c.drawRoundRect(dial, 18, 18, p);
        p.setShader(null);
        text(c, p, word, n / 2f, 530, 40, 0xff2a1700);
        for (float x : new float[] {82, n - 82}) {
            p.setColor(0xff1a0d06); c.drawCircle(x, 516, 50, p);
            p.setShader(new LinearGradient(x - 40, 476, x + 40, 556, new int[] {0xfff3dfa8, 0xffa67c3d, 0xffecca93}, null, Shader.TileMode.CLAMP)); c.drawCircle(x, 516, 41, p); p.setShader(null);
            p.setColor(0xff3a1a0a); p.setStrokeWidth(7); c.drawLine(x, 482, x, 502, p);
        }
        if (picture != null) text(c, p, "NarraPaper", n / 2f, 616, 32, 0xffecca93);
        return out;
    }

    private static void frame(Canvas c, Paint p, RectF r) {
        p.setColor(0xffc9a463);
        c.drawRoundRect(new RectF(r.left - 9, r.top - 9, r.right + 9, r.bottom + 9), 28, 28, p);
    }

    private static void text(Canvas c, Paint p, String s, float x, float y, float size, int color) {
        p.setColor(color);
        p.setTypeface(Typeface.DEFAULT_BOLD);
        p.setTextAlign(Paint.Align.CENTER);
        p.setTextSize(size);
        c.drawText(s, x, y, p);
    }

    /* ---------- the phone keeps it alive while it speaks ---------- */

    private void raise() {
        if (front || !want) return;
        try {
            startForegroundService(new Intent(this, Car.class));
            if (Build.VERSION.SDK_INT >= 29) startForeground(7, note(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK); else startForeground(7, note());
            front = true;
        } catch (RuntimeException e) { Log.w(TAG, "NP_CAR stays with the car: " + e); /* The car's own connection keeps it alive as well. */ }
    }

    private Notification note() {
        getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel(CHANNEL, ar() ? "الراديو" : "Radio", NotificationManager.IMPORTANCE_LOW));
        MediaMetadata m = session.getController().getMetadata();
        Notification.MediaStyle style = new Notification.MediaStyle().setMediaSession(session.getSessionToken());
        Notification.Builder b = new Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_note).setColor(0xff61331a).setContentTitle(m == null ? "NarraPaper" : m.getString(MediaMetadata.METADATA_KEY_TITLE))
            .setContentText(m == null ? "" : m.getString(MediaMetadata.METADATA_KEY_ARTIST)).setContentIntent(session.getController().getSessionActivity()).setOngoing(want)
            .setStyle(style);
        if (cover != null) b.setLargeIcon(cover);
        // From Android 13 on the system draws the keys itself.
        if (Build.VERSION.SDK_INT < 33) {
            b.addAction(new Notification.Action.Builder(Icon.createWithResource(this, want ? R.drawable.car_pause : R.drawable.car_play), want ? ar() ? "إيقاف" : "Pause" : ar() ? "استمع" : "Listen",
                PendingIntent.getForegroundService(this, 0, new Intent(this, Car.class).setAction(KEY), PendingIntent.FLAG_IMMUTABLE)).build());
            style.setShowActionsInCompactView(0);
        }
        return b.build();
    }

    @Override
    public int onStartCommand(Intent i, int flags, int id) {
        String a = i == null ? null : i.getAction();
        if (HEAR.equals(a)) hear(i);
        else if (TURN.equals(a)) toggle(i);
        else if (KEY.equals(a)) {
            stand();
            if (want) hold(); else if (queue.isEmpty()) leave(); else go();
        }
        return START_NOT_STICKY;
    }

    /** Android wants to see a notification within seconds after a tap that starts this. */
    private void stand() {
        try {
            if (Build.VERSION.SDK_INT >= 29) startForeground(7, note(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK); else startForeground(7, note());
            front = true;
        } catch (RuntimeException e) { Log.w(TAG, "NP_CAR can't stand: " + e); }
    }

    /** The widget's key: stops the reading, goes on with a story that was stopped, or reads the one that the widget shows and those after it. */
    private void toggle(Intent i) {
        stand();
        if (led) {
            stopForeground(STOP_FOREGROUND_REMOVE);
            front = false;
            key(onPlay ? "pause" : "play", null, onPlay ? this::hold : this::go);
            return;
        }
        if (want) { if (!brk) hold(); return; }
        String id = "";
        try { id = new JSONObject(String.valueOf(i.getStringExtra("story"))).optString("id"); } catch (JSONException ignored) { }
        if (!queue.isEmpty() && (brk || queue.get(at).id.equals(id))) { go(); if (!want) hold(); } else hear(i);
    }

    /** "Listen" on a notification. A breaking story may be there before the announcer has read it: then this waits for him, at most ten minutes. */
    private void hear(Intent i) {
        if (brk) { stand(); return; }
        try {
            JSONObject s = new JSONObject(String.valueOf(i.getStringExtra("story")));
            String id = s.getString("id"), en = s.optString("lang").equals("en") ? "en-" : "";
            getSystemService(NotificationManager.class).cancel(i.getIntExtra("note", -1));
            drop();
            one = id;
            all = i.getBooleanExtra("all", false);
            opening = want = true;
            cover = null;
            session.setMetadata(new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, s.optString("h")).putString(MediaMetadata.METADATA_KEY_ARTIST, en.isEmpty() ? "المذيع يستعد لقراءة الخبر" : "The announcer is getting ready").build());
            state(PlaybackState.STATE_CONNECTING);
            session.setActive(true);
            stand();
            wake(true);
            look(++turn, id, s.optBoolean("iraq", true) ? new String[] {en + "iraq", en + "world"} : new String[] {en + "world", en + "iraq"}, 0);
        } catch (JSONException e) { stand(); leave(); }
    }

    private void look(int my, String id, String[] where, int times) {
        pool.execute(() -> {
            if (times > 0) synchronized (kept) { read.remove(lang(where[0])); }
            for (String s : where) { List<Item> a = list(s); for (Item x : a) if (x.id.equals(id)) { main.post(() -> { if (my != turn) return; Log.i(TAG, "NP_HEAR " + x.title); wake(false); fill(s, a, id); }); return; } }
            main.post(() -> {
                if (my != turn) return;
                Log.i(TAG, "NP_HEAR waits for the announcer");
                if (times >= 20) fail(); else main.postDelayed(() -> { if (my == turn) look(my, id, where, times + 1); }, 30_000);
            });
        });
    }

    private void wake(boolean on) {
        if (awake != null) { if (awake.isHeld()) awake.release(); awake = null; }
        if (on) { awake = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "narrapaper:hear"); awake.acquire(11 * 60_000L); }
    }

    /** The app was swiped away: a radio that is silent goes with it. */
    @Override
    public void onTaskRemoved(Intent i) { if (!want) leave(); }

    @Override
    public void onDestroy() {
        want = playing = false;
        Widget.told(this, null, Widget.SILENT);
        link = 0;
        me = null;
        turn++;
        drop();
        quiet();
        wake(false);
        getSystemService(AudioManager.class).abandonAudioFocusRequest(focus);
        session.release();
        pool.shutdownNow();
        super.onDestroy();
    }
}
