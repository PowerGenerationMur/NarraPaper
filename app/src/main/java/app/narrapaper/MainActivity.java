package app.narrapaper;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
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
    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ready;
    private AudioManager audio;
    private AudioFocusRequest focus;
    private final Map<String, Voice> known = new ConcurrentHashMap<>();

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        web.setWebViewClient(new Client());
        web.addJavascriptInterface(new Bridge(), "Native");
        startSound();
        startVoice();
        web.loadUrl("https://" + HOST + "/index.html");
    }

    /** Reading stops for a phone call or for sound from another app. */
    private void startSound() {
        audio = getSystemService(AudioManager.class);
        AudioAttributes speech = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
        focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN).setAudioAttributes(speech).setWillPauseWhenDucked(true)
            .setOnAudioFocusChangeListener(change -> { if (change < 0) pause(); }).build();
    }

    private void pause() { js("window.NP_PAUSE&&NP_PAUSE()"); }

    private void startVoice() {
        tts = new TextToSpeech(this, status -> {
            ready = status == TextToSpeech.SUCCESS;
            js("window.NP_TTS&&NP_TTS.voices()");
        }, engine());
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
        // The page closes its top screen, or answers false when there is nothing left to close.
        web.evaluateJavascript("!!(window.NP_BACK&&NP_BACK())", r -> { if (!"true".equals(r)) super.onBackPressed(); });
    }

    /** There are no playback controls outside the app, so the voice pauses when the app leaves the screen. */
    @Override
    protected void onStop() {
        super.onStop();
        pause();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        int page = getColor(R.color.page);
        getWindow().setStatusBarColor(page);
        getWindow().setNavigationBarColor(page);
        boolean dark = (c.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        View v = getWindow().getDecorView();
        int f = v.getSystemUiVisibility();
        v.setSystemUiVisibility(dark ? f & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR : f | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
    }

    @Override
    protected void onResume() {
        super.onResume();
        // A voice may have been installed while the app was away.
        if (ready) js("window.NP_TTS&&NP_TTS.voices()");
    }

    @Override
    protected void onDestroy() {
        tts.shutdown();
        audio.abandonAudioFocusRequest(focus);
        pool.shutdownNow();
        pictures.shutdownNow();
        web.destroy();
        web = null;
        super.onDestroy();
    }

    private class Client extends WebViewClient {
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
            String type = p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : p.endsWith(".json") ? "application/json" : p.endsWith(".css") ? "text/css" : p.endsWith(".woff2") ? "font/woff2" : "application/octet-stream";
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
            if ("https".equals(u.getScheme())) open(new Intent(Intent.ACTION_VIEW, u));
            return true;
        }
    }

    private void open(Intent i) {
        try { startActivity(i); } catch (ActivityNotFoundException ignored) { }
    }

    private static class Page { byte[] body; String type; }

    private Page download(String address, int most) throws IOException {
        URL u = new URL(address);
        if (!"https".equals(u.getProtocol())) throw new IOException("https only");
        HttpURLConnection c = (HttpURLConnection) u.openConnection();
        try {
            c.setConnectTimeout(12000);
            c.setReadTimeout(15000);
            c.setRequestProperty("User-Agent", "Mozilla/5.0 (Android) NarraPaper/1.0");
            c.setRequestProperty("Accept", "application/rss+xml, application/xml, text/xml, text/html, */*");
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            try (InputStream in = c.getInputStream()) {
                for (int n; (n = in.read(b)) > 0 && out.size() < most; ) out.write(b, 0, n);
            }
            Page p = new Page();
            p.body = out.toByteArray();
            p.type = String.valueOf(c.getContentType());
            return p;
        } finally {
            c.disconnect();
        }
    }

    private static String text(Page p) {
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
        public void stop() { runOnUiThread(() -> { if (ready) tts.stop(); }); }

        @JavascriptInterface
        public void installVoices() { runOnUiThread(() -> open(new Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA))); }

        /** The page says when reading starts and stops: keep the screen on and take the sound for that long. */
        @JavascriptInterface
        public void keepAwake(boolean on) {
            runOnUiThread(() -> {
                if (!on) audio.abandonAudioFocusRequest(focus);
                else if (audio.requestAudioFocus(focus) == AudioManager.AUDIOFOCUS_REQUEST_FAILED) pause();
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }
    }
}
