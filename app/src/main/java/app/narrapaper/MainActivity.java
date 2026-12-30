package app.narrapaper;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Insets;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.net.Uri;
import android.net.http.HttpResponseCache;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Base64;
import android.util.Log;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Shows the page from the app's own files, and lends it what a web page can't do: fetch feeds, use the phone's voices, save photos, keep the screen on. */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String GOOGLE_VOICES = "com.google.android.tts";
    private static final int MAX_BYTES = 8_000_000;
    private static final Pattern CHARSET = Pattern.compile("(?:charset|encoding)\\s*=\\s*[\"']?([\\w-]+)", Pattern.CASE_INSENSITIVE);
    private final ExecutorService pool = Executors.newFixedThreadPool(8);
    /** Pictures and saves have their own threads, so a slow feed never holds them up. */
    private final ExecutorService pictures = Executors.newFixedThreadPool(3);
    /** This screen, while a person can see it. */
    static volatile MainActivity now;
    /** Why the last update did not work; empty when the person said no to Android's question. */
    static volatile String failed;
    private FrameLayout root;
    private LinearLayout update;
    /** The screen with an outlet's own page, and that page. */
    private LinearLayout site;
    private WebView page;
    private int newest;
    private long asked;
    private boolean installing, later;
    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ready;
    private AudioManager audio;
    /** The page plays a recording: the web view then takes the sound itself, and stops for a call itself. */
    private volatile boolean byPage;
    private AudioFocusRequest focus;
    private String story;
    private boolean loaded;
    /** The old radio fills the screen. */
    private boolean whole;
    private String[] wanted;
    private final Map<String, Voice> known = new ConcurrentHashMap<>();

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        // A feed that has not changed since the last look is not sent again.
        try { HttpResponseCache.install(new File(getCacheDir(), "http"), 24_000_000); } catch (IOException ignored) { }
        web = new WebView(this);
        root = new FrameLayout(this);
        root.addView(web);
        web.setBackgroundColor(getColor(R.color.page));
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 35 && getApplicationInfo().targetSdkVersion >= 35) edges();
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setWebViewClient(new Client());
        web.addJavascriptInterface(new Bridge(), "Native");
        startSound();
        startVoice();
        // Without a saved state this is a real start, not Android bringing the app back.
        if (state == null) story(getIntent());
        SharedPreferences a = Alerts.prefs(this);
        if (!a.getString("mode", "off").equals("off")) Alerts.set(this, a.getString("mode", "off"), a.getString("lang", "en"));
        web.loadUrl("https://" + HOST + "/index.html");
        Update.watch(this);
    }

    @Override
    protected void onStart() {
        super.onStart();
        now = this;
        if (update != null) { if (failed != null) updateFailed(); else if (!installing) demand(); return; }
        if (Update.STORE || later || System.currentTimeMillis() - asked < 600_000) return;
        look(6);
    }

    /** Asks for the newest version. The connection may still be waking up when the app opens, so a check that fails is made again. */
    private void look(int tries) {
        asked = System.currentTimeMillis();
        pool.execute(() -> {
            try {
                int n = Update.newest(this);
                Log.i("NarraPaper", "NP_UPDATE newest " + n + ", this " + Update.mine(this));
                if (n > Update.mine(this)) runOnUiThread(() -> { newest = n; if (now == this) demand(); else asked = 0; });
            } catch (Exception e) {
                asked = 0;
                Log.i("NarraPaper", "NP_UPDATE " + e.getMessage());
                if (tries > 1) runOnUiThread(() -> root.postDelayed(() -> { if (now == this && update == null && asked == 0) look(tries - 1); }, 5000));
            }
        });
    }

    /** A new version comes before anything else. It starts at once if the person has allowed this app to install its updates, which Android asks for one time. */
    private void demand() {
        if (update == null) {
            pause();
            shut();
            web.setVisibility(View.INVISIBLE);
            update = new LinearLayout(this);
            update.setOrientation(LinearLayout.VERTICAL);
            update.setGravity(Gravity.CENTER);
            update.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] {0xff8a5230, 0xff61331a, 0xff2c1408}));
            root.addView(update);
        }
        if (Update.allowed(this)) start();
        else say("نسخة جديدة من NarraPaper", "اسمح للتطبيق بتثبيت تحديثاته، ثم ارجع إلى هنا. هذا مرة واحدة فقط.", "Allow NarraPaper to install its updates, then come back here. You do this only once.",
            "السماح  Allow", () -> open(Update.permit(this)), false);
    }

    private void start() {
        installing = true;
        failed = null;
        Alerts.prefs(this).edit().putBoolean("back", true).apply();
        say("جارٍ التحديث…", "يُغلق التطبيق لحظة. افتحه من جديد، وتبقى أخبارك وإعداداتك كما هي.", "Updating. The app closes for a moment. Open it again: your news and settings stay.", null, null, false);
        pool.execute(() -> {
            try { Update.install(this, newest); } catch (Exception e) { failed = String.valueOf(e.getMessage()); Log.i("NarraPaper", "NP_UPDATE failed: " + failed); runOnUiThread(this::updateFailed); }
        });
    }

    /** Nobody is locked out by a download that fails: after a failure the app can be used until it is opened again. */
    void updateFailed() {
        if (update == null || failed == null) return;
        boolean refused = failed.isEmpty();
        installing = false;
        failed = null;
        Alerts.prefs(this).edit().remove("back").apply();
        if (refused) say("نسخة جديدة من NarraPaper", "حدّث التطبيق حتى تستمر.", "Update the app to go on.", "تحديث  Update", this::start, false);
        else say("تعذّر التحديث", "تحقق من الاتصال وحاول من جديد.", "The update did not work. Check your connection and try again.", "حاول من جديد  Try again", this::start, true);
    }

    private void say(String title, String ar, String en, String button, Runnable tap, boolean skip) {
        update.removeAllViews();
        float d = getResources().getDisplayMetrics().density;
        int pad = (int) (28 * d);
        update.setPadding(pad, pad, pad, pad);
        ImageView icon = new ImageView(this);
        icon.setImageResource(R.mipmap.ic_launcher);
        update.addView(icon, new LinearLayout.LayoutParams((int) (96 * d), (int) (96 * d)));
        line(title, 24, 0xfffffaf0, 18).setTypeface(null, android.graphics.Typeface.BOLD);
        line(ar, 17, 0xfffffaf0, 10);
        line(en, 15, 0xfff3dfc0, 10);
        if (button != null) press(button, tap, 0xffecca93, 0xff2a1700, 26);
        if (skip) press("المتابعة الآن  Not now", () -> { later = true; root.removeView(update); update = null; web.setVisibility(View.VISIBLE); }, 0x22ffffff, 0xfffffaf0, 12);
    }

    private TextView line(String text, int size, int color, int above) {
        TextView v = new TextView(this);
        v.setText(text);
        v.setTextSize(size);
        v.setTextColor(color);
        put(v, above);
        return v;
    }

    private void press(String text, Runnable tap, int back, int color, int above) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextSize(18);
        b.setTextColor(color);
        GradientDrawable g = new GradientDrawable();
        g.setColor(back);
        g.setCornerRadius(14 * getResources().getDisplayMetrics().density);
        b.setBackground(g);
        b.setOnClickListener(v -> tap.run());
        put(b, above);
    }

    private void put(TextView v, int above) {
        float d = getResources().getDisplayMetrics().density;
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams((int) Math.min(420 * d, getResources().getDisplayMetrics().widthPixels - 56 * d), LinearLayout.LayoutParams.WRAP_CONTENT);
        p.topMargin = (int) (above * d);
        v.setGravity(Gravity.CENTER);
        update.addView(v, p);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        story(i);
        if (story != null) shut();
        if (loaded) openStory();
    }

    /** The story of an alert that was tapped. It waits here until the page is ready. */
    private void story(Intent i) {
        String s = i.getStringExtra("story");
        if (s != null) try { story = new JSONObject(s).toString(); } catch (JSONException ignored) { }
    }

    private void openStory() {
        if (story == null) return;
        js("window.NP_OPEN&&NP_OPEN(" + story + ")");
        story = null;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] given) {
        if (code == 2) turnOn();
    }

    /** Answers the page once the person has allowed or refused notifications. */
    private void turnOn() {
        if (wanted == null) return;
        String[] w = wanted;
        wanted = null;
        boolean ok = Alerts.allowed(this);
        Alerts.set(this, ok ? w[1] : "off", w[2]);
        if (ok) Alerts.show(this, "NarraPaper", w[2].equals("ar") ? "تنبيهات الأخبار العاجلة مفعّلة، وستظهر هنا." : "Breaking news alerts are on. They will appear here.", null, 1, System.currentTimeMillis());
        js("NP_LIVE.got(" + JSONObject.quote(w[0]) + ",true,'" + (ok ? "on" : "denied") + "')");
    }

    /** Reading stops for a phone call or for sound from another app. */
    private void startSound() {
        audio = getSystemService(AudioManager.class);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        AudioAttributes speech = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
        focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN).setAudioAttributes(speech).setWillPauseWhenDucked(true)
            .setOnAudioFocusChangeListener(change -> { if (change < 0 && !byPage) pause(); }).build();
    }

    /** The volume knob moves the phone's own volume, from 0 to 1. A number below 0 only asks. */
    private double volume(double to) {
        int most = Math.max(1, audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
        if (to >= 0) try { audio.setStreamVolume(AudioManager.STREAM_MUSIC, (int) Math.round(Math.min(1, to) * most), 0); } catch (SecurityException ignored) { }
        return (double) audio.getStreamVolume(AudioManager.STREAM_MUSIC) / most;
    }

    /** The knob follows the buttons on the side of the phone. */
    @Override
    public boolean onKeyUp(int code, KeyEvent e) {
        boolean done = super.onKeyUp(code, e);
        if (code == KeyEvent.KEYCODE_VOLUME_UP || code == KeyEvent.KEYCODE_VOLUME_DOWN) web.postDelayed(() -> js("window.NP_VOLUME&&NP_VOLUME(" + volume(-1) + ")"), 150);
        return done;
    }

    /** A key of the car's radio (Car), for the page that is on the screen. The answer is no when the page can't do it. False when there is no page to ask. */
    static boolean key(String k, Object v, java.util.function.Consumer<Boolean> done) {
        MainActivity a = now;
        if (a == null || a.web == null || !a.loaded || a.update != null) return false;
        a.web.evaluateJavascript("!!(window.NP_KEY&&NP_KEY(" + JSONObject.quote(k) + "," + v + "))", r -> done.accept("true".equals(r)));
        return true;
    }

    /** Newer Android draws an app under the bars of the phone. The page keeps clear of them, of the camera and of the keyboard, except as the radio that fills the screen. */
    private void edges() {
        root.setBackgroundColor(getColor(R.color.page));
        root.setOnApplyWindowInsetsListener((v, i) -> {
            Insets x = i.getInsets(WindowInsets.Type.ime() | (whole ? 0 : WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()));
            v.setPadding(x.left, x.top, x.right, x.bottom);
            return WindowInsets.CONSUMED;
        });
    }

    private void pause() { js("window.NP_PAUSE&&NP_PAUSE()"); }

    private void startVoice() {
        tts = new TextToSpeech(this, status -> {
            ready = status == TextToSpeech.SUCCESS;
            js("window.NP_TTS&&NP_TTS.voices()");
        }, engine());
        tts.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { event(id, "start", 0); }
            @Override public void onDone(String id) { event(id, "end", 0); }
            @Override public void onError(String id) { event(id, "error", 0); }
            @Override public void onError(String id, int code) { event(id, "error", code); }
            @Override public void onStop(String id, boolean interrupted) { event(id, "stop", 0); }
            @Override public void onRangeStart(String id, int start, int end, int frame) { event(id, "word", start); }
        });
    }

    /** Google's voices include a male Arabic and a male English one, so prefer them to the phone maker's own. */
    private String engine() {
        try { getPackageManager().getPackageInfo(GOOGLE_VOICES, 0); return GOOGLE_VOICES; } catch (PackageManager.NameNotFoundException e) { return null; }
    }

    private void event(String id, String type, int at) {
        js("window.NP_TTS&&NP_TTS.on(" + JSONObject.quote(id) + ",'" + type + "'," + at + ")");
    }

    private void js(String code) {
        runOnUiThread(() -> { if (web != null) web.evaluateJavascript(code, null); });
    }

    @Override
    public void onBackPressed() {
        if (update != null) { super.onBackPressed(); return; }
        if (site != null) { if (page.canGoBack()) page.goBack(); else shut(); return; }
        // The page closes its top screen, or answers false when there is nothing left to close.
        web.evaluateJavascript("!!(window.NP_BACK&&NP_BACK())", r -> { if (!"true".equals(r)) super.onBackPressed(); });
    }

    /** There are no playback controls outside the app, so the voice pauses when the app leaves the screen. */
    @Override
    protected void onStop() {
        super.onStop();
        if (now == this) now = null;
        // In a car the news goes on without this screen.
        if (Car.me != null) Car.me.left();
        pause();
        Widget.refresh(this);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        int page = getColor(R.color.page);
        getWindow().setStatusBarColor(page);
        getWindow().setNavigationBarColor(page);
    }

    /** The old radio fills the whole screen, also beside the camera. */
    @SuppressWarnings("deprecation")
    private void fill(boolean on) {
        whole = on;
        root.requestApplyInsets();
        int all = View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE;
        View v = getWindow().getDecorView();
        int f = v.getSystemUiVisibility();
        v.setSystemUiVisibility(on ? f | all : f & ~all);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams p = getWindow().getAttributes();
            p.layoutInDisplayCutoutMode = on ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT;
            getWindow().setAttributes(p);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        // A voice may have been installed while the app was away.
        if (ready) js("window.NP_TTS&&NP_TTS.voices()");
    }

    @Override
    protected void onDestroy() {
        shut();
        tts.shutdown();
        audio.abandonAudioFocusRequest(focus);
        pool.shutdownNow();
        pictures.shutdownNow();
        web.destroy();
        web = null;
        super.onDestroy();
    }

    private class Client extends WebViewClient {
        @Override
        public void onPageFinished(WebView v, String url) { loaded = true; openStory(); }

        /** Android may stop the page's process to free memory. Start again instead of closing the app. */
        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            recreate();
            return true;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            if (!HOST.equals(r.getUrl().getHost())) return null;
            String p = String.valueOf(r.getUrl().getPath()).substring(1);
            String type = p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : p.endsWith(".json") ? "application/json" : p.endsWith(".css") ? "text/css" : p.endsWith(".woff2") ? "font/woff2" : p.endsWith(".svg") ? "image/svg+xml" : p.endsWith(".webp") ? "image/webp" : "application/octet-stream";
            try {
                return new WebResourceResponse(type, "utf-8", getAssets().open(p));
            } catch (IOException e) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, new ByteArrayInputStream(new byte[0]));
            }
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (HOST.equals(u.getHost())) return false;
            if ("https".equals(u.getScheme())) read(u);
            else if ("mailto".equals(u.getScheme())) open(new Intent(Intent.ACTION_SENDTO, u));
            else if ("tel".equals(u.getScheme())) open(new Intent(Intent.ACTION_DIAL, u));
            return true;
        }
    }

    /** The outlet's own page, on a screen of the app itself, never in another app. That screen shares nothing with ours: it can't reach the phone or the news. */
    private void read(Uri u) {
        shut();
        float d = getResources().getDisplayMetrics().density;
        site = new LinearLayout(this);
        site.setOrientation(LinearLayout.VERTICAL);
        site.setBackgroundColor(0xff2c1408);
        site.setClickable(true);
        LinearLayout bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        bar.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] {0xff8a5230, 0xff61331a}));
        TextView back = new TextView(this), where = new TextView(this);
        back.setText("‹  NarraPaper");
        back.setTextSize(18);
        back.setTypeface(null, android.graphics.Typeface.BOLD);
        back.setTextColor(0xffecca93);
        back.setGravity(Gravity.CENTER_VERTICAL);
        back.setPadding((int) (18 * d), 0, (int) (18 * d), 0);
        back.setContentDescription("Back to NarraPaper  العودة إلى الأخبار");
        back.setOnClickListener(v -> shut());
        where.setText(u.getHost());
        where.setTextSize(14);
        where.setTextColor(0xfff3dfc0);
        where.setSingleLine(true);
        where.setGravity(Gravity.CENTER_VERTICAL | Gravity.RIGHT);
        where.setPadding(0, 0, (int) (18 * d), 0);
        bar.addView(back, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, (int) (54 * d)));
        bar.addView(where, new LinearLayout.LayoutParams(0, (int) (54 * d), 1));
        site.addView(bar);
        ProgressBar line = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        line.setProgressTintList(ColorStateList.valueOf(0xffecca93));
        site.addView(line, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, (int) (3 * d)));
        page = new WebView(this);
        WebSettings s = page.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        page.setWebChromeClient(new WebChromeClient() {
            @Override public void onProgressChanged(WebView v, int n) { line.setProgress(n); line.setVisibility(n < 100 ? View.VISIBLE : View.INVISIBLE); }
        });
        page.setWebViewClient(new WebViewClient() {
            @Override public void onPageStarted(WebView v, String url, Bitmap icon) { where.setText(Uri.parse(url).getHost()); }
            @Override public void onPageFinished(WebView v, String url) { Log.i("NarraPaper", "NP_READER " + Uri.parse(url).getHost()); }
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail gone) { shut(); return true; }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri to = r.getUrl();
                if ("https".equals(to.getScheme())) return false;
                // An old address is asked for safely; what would open another app stays closed.
                if ("http".equals(to.getScheme()) && r.isForMainFrame()) v.loadUrl(to.buildUpon().scheme("https").build().toString());
                return true;
            }
        });
        site.addView(page, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        web.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        root.addView(site);
        page.requestFocus();
        page.loadUrl(u.toString());
    }

    /** Back to the story. */
    private void shut() {
        if (site == null) return;
        root.removeView(site);
        page.destroy();
        site = null;
        page = null;
        web.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
        web.requestFocus();
        Log.i("NarraPaper", "NP_SHUT");
    }

    private void open(Intent i) {
        try { startActivity(i); } catch (ActivityNotFoundException ignored) { }
    }

    /** mark is what the outlet calls this version of the page, so that the next request can ask only for something newer. */
    static class Page { byte[] body; String type, mark; }

    private static Page download(String address, int most) throws IOException { return download(address, most, null); }

    /** Gives back nothing when the page is still the version named by old. */
    static Page download(String address, int most, String old) throws IOException {
        URL u = new URL(address);
        if (!"https".equals(u.getProtocol())) throw new IOException("https only");
        HttpURLConnection c = (HttpURLConnection) u.openConnection();
        try {
            c.setConnectTimeout(12000);
            c.setReadTimeout(15000);
            c.setRequestProperty("User-Agent", "Mozilla/5.0 (Android) NarraPaper/1.0");
            c.setRequestProperty("Accept", "application/rss+xml, application/xml, text/xml, text/html, */*");
            if (old != null) c.setRequestProperty(old.startsWith("E") ? "If-None-Match" : "If-Modified-Since", old.substring(1));
            if (old != null && c.getResponseCode() == 304) return null;
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            try (InputStream in = c.getInputStream()) {
                for (int n; (n = in.read(b)) > 0 && out.size() < most; ) out.write(b, 0, n);
            }
            Page p = new Page();
            p.body = out.toByteArray();
            p.type = String.valueOf(c.getContentType());
            String tag = c.getHeaderField("ETag"), date = c.getHeaderField("Last-Modified");
            p.mark = tag != null ? "E" + tag : date != null ? "D" + date : null;
            return p;
        } finally {
            c.disconnect();
        }
    }

    static String text(Page p) {
        Charset cs = StandardCharsets.UTF_8;
        String head = p.type + " " + new String(p.body, 0, Math.min(200, p.body.length), StandardCharsets.ISO_8859_1);
        Matcher m = CHARSET.matcher(head);
        if (m.find()) try { cs = Charset.forName(m.group(1)); } catch (IllegalArgumentException ignored) { }
        return new String(p.body, cs);
    }

    /** Puts a finished picture in the phone's photos, in an album called NarraPaper. */
    private String savePicture(String base64, String name) throws IOException {
        ContentValues v = new ContentValues();
        v.put(MediaStore.Images.Media.DISPLAY_NAME, name + ".jpg");
        v.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
        if (Build.VERSION.SDK_INT >= 29) v.put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/NarraPaper");
        Uri u = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
        if (u == null) throw new IOException("no photo store");
        try (OutputStream o = getContentResolver().openOutputStream(u)) {
            if (o == null) throw new IOException("photo store closed");
            o.write(Base64.decode(base64, Base64.DEFAULT));
        } catch (IOException | RuntimeException e) {
            getContentResolver().delete(u, null, null);
            throw e;
        }
        return u.toString();
    }

    private class Bridge {
        /** The page tells the car's radio what it plays, and hears whether there is one (Car.link). */
        @JavascriptInterface
        public int car(String state) {
            if (!state.isEmpty() && Car.link != 0) runOnUiThread(() -> {
                if (Car.me != null && now == MainActivity.this && update == null) try { Car.me.follow(new JSONObject(state)); } catch (JSONException ignored) { }
            });
            return Car.link;
        }

        /** Whether this is the edition for Google Play. */
        @JavascriptInterface
        public boolean store() { return Update.STORE; }

        /** A story was closed in silence: a moment at which Google's own rating window may appear (only in the edition for Google Play). */
        @JavascriptInterface
        public void review() { runOnUiThread(() -> Review.moment(MainActivity.this)); }

        /** The car's radio is speaking. */
        @JavascriptInterface
        public boolean carSpeaks() { return Car.playing; }

        @JavascriptInterface
        public double volume(double to) { return MainActivity.this.volume(to); }

        private void answer(String id, boolean ok, String body) {
            js("NP_LIVE.got(" + JSONObject.quote(id) + "," + ok + "," + JSONObject.quote(body) + ")");
        }

        @JavascriptInterface
        public void image(String id, String url) {
            pictures.execute(() -> {
                try {
                    Page p = download(url, MAX_BYTES);
                    String type = p.type.split(";")[0].trim();
                    if (!type.startsWith("image/")) type = "image/jpeg";
                    answer(id, true, "data:" + type + ";base64," + Base64.encodeToString(p.body, Base64.NO_WRAP));
                } catch (Exception e) { answer(id, false, String.valueOf(e.getMessage())); }
            });
        }

        @JavascriptInterface
        public void savePhoto(String id, String base64, String name) {
            if (Build.VERSION.SDK_INT < 29 && checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
                runOnUiThread(() -> requestPermissions(new String[] {Manifest.permission.WRITE_EXTERNAL_STORAGE}, 1));
                answer(id, true, "permission");
                return;
            }
            pictures.execute(() -> {
                try { answer(id, true, savePicture(base64, name.replaceAll("[^\\w-]", ""))); } catch (Exception e) { answer(id, false, String.valueOf(e.getMessage())); }
            });
        }

        @JavascriptInterface
        public void share(String uri) {
            if (!uri.startsWith("content://media/")) return;
            Intent i = new Intent(Intent.ACTION_SEND).setType("image/jpeg").putExtra(Intent.EXTRA_STREAM, Uri.parse(uri)).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            runOnUiThread(() -> open(Intent.createChooser(i, null)));
        }

        @JavascriptInterface
        public void get(String id, String url) {
            pool.execute(() -> {
                try { answer(id, true, text(download(url, MAX_BYTES))); } catch (Exception e) { answer(id, false, String.valueOf(e.getMessage())); }
            });
        }

        /** The first part of a web page, where it names its picture. */
        @JavascriptInterface
        public void head(String id, String url) {
            pool.execute(() -> {
                try { answer(id, true, text(download(url, 200_000))); } catch (Exception e) { answer(id, false, String.valueOf(e.getMessage())); }
            });
        }

        @JavascriptInterface
        public String voices() {
            JSONArray a = new JSONArray();
            if (!ready) return "[]";
            try {
                Set<Voice> all = tts.getVoices();
                if (all != null) for (Voice v : all) {
                    String lang = v.getLocale().getLanguage();
                    if (!lang.equals("ar") && !lang.equals("en")) continue;
                    if (v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                    known.put(v.getName(), v);
                    a.put(new JSONObject().put("name", v.getName()).put("lang", v.getLocale().toLanguageTag()).put("local", !v.isNetworkConnectionRequired()).put("quality", v.getQuality()));
                }
                // Some engines list no voices but still speak the language.
                for (String l : new String[] {"ar", "en"}) {
                    boolean has = a.toString().contains("\"lang\":\"" + l);
                    if (!has && tts.isLanguageAvailable(new Locale(l)) >= TextToSpeech.LANG_AVAILABLE)
                        a.put(new JSONObject().put("name", "").put("lang", l).put("local", true).put("quality", 300));
                }
            } catch (JSONException | RuntimeException e) { return a.toString(); }
            return a.toString();
        }

        @JavascriptInterface
        public void speak(String id, String text, String lang, String voice, float rate) {
            runOnUiThread(() -> {
                Voice v = known.get(voice);
                boolean set = v != null && tts.setVoice(v) == TextToSpeech.SUCCESS;
                if (!set && tts.setLanguage(Locale.forLanguageTag(lang)) < TextToSpeech.LANG_AVAILABLE) { event(id, "error", -1); return; }
                tts.setSpeechRate(rate);
                if (tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, id) != TextToSpeech.SUCCESS) event(id, "error", -2);
            });
        }

        @JavascriptInterface
        public void radio(boolean on) { runOnUiThread(() -> fill(on)); }

        @JavascriptInterface
        public void stop() { runOnUiThread(() -> { if (ready) tts.stop(); }); }

        @JavascriptInterface
        public void installVoices() { runOnUiThread(() -> open(new Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA))); }

        /** The language of the page, for the widget and the car. */
        @JavascriptInterface
        public void lang(String l) {
            if (l.matches("ar|en") && !l.equals(Alerts.prefs(MainActivity.this).getString("lang", ""))) Alerts.prefs(MainActivity.this).edit().putString("lang", l).commit();
            runOnUiThread(() -> Widget.refresh(MainActivity.this));
        }

        /** Turns alerts to "off", "all" (Iraq) or "world" (Iraq and the world); "iraq" is an older name for "all". An empty id only passes on a change of language. */
        @JavascriptInterface
        public void alerts(String id, String mode, String lang) {
            if (!mode.equals("iraq") && !mode.equals("all") && !mode.equals("world") && !mode.equals("off")) return;
            runOnUiThread(() -> {
                boolean was = !Alerts.prefs(MainActivity.this).getString("mode", "off").equals("off");
                if (mode.equals("off") || (was && Alerts.allowed(MainActivity.this))) {
                    Alerts.set(MainActivity.this, mode, lang);
                    if (!id.isEmpty()) answer(id, true, "on");
                    return;
                }
                if (id.isEmpty()) return;
                wanted = new String[] {id, mode, lang};
                if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 2);
                else turnOn();
            });
        }

        @JavascriptInterface
        public void openSettings() {
            runOnUiThread(() -> open(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName())));
        }

        /** The page says when reading starts and stops: keep the screen on and take the sound for that long. */
        @JavascriptInterface
        public void keepAwake(boolean on) {
            byPage = false;
            runOnUiThread(() -> {
                if (!on) audio.abandonAudioFocusRequest(focus);
                else if (audio.requestAudioFocus(focus) == AudioManager.AUDIOFOCUS_REQUEST_FAILED) pause();
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        /** The same while the page plays a recording. */
        @JavascriptInterface
        public void screen() {
            byPage = true;
            runOnUiThread(() -> {
                audio.abandonAudioFocusRequest(focus);
                getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }
    }
}
