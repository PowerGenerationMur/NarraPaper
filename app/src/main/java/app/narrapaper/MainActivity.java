package app.narrapaper;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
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
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Shows the page from the app's own files, and lends it three things a web page can't do: fetch feeds, use the phone's voices, keep the screen on. */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int MAX_BYTES = 8_000_000;
    private static final Pattern CHARSET = Pattern.compile("(?:charset|encoding)\\s*=\\s*[\"']?([\\w-]+)", Pattern.CASE_INSENSITIVE);
    private final ExecutorService pool = Executors.newFixedThreadPool(8);
    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ready;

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
        startVoice();
        web.loadUrl("https://" + HOST + "/index.html");
    }

    private void startVoice() {
        tts = new TextToSpeech(this, status -> {
            ready = status == TextToSpeech.SUCCESS;
            js("window.NP_TTS&&NP_TTS.voices()");
        });
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { event(id, "start", 0); }
            @Override public void onDone(String id) { event(id, "end", 0); }
            @Override public void onError(String id) { event(id, "error", 0); }
            @Override public void onError(String id, int code) { event(id, "error", code); }
            @Override public void onStop(String id, boolean interrupted) { event(id, "stop", 0); }
            @Override public void onRangeStart(String id, int start, int end, int frame) { event(id, "word", start); }
        });
    }

    private void event(String id, String type, int at) {
        js("window.NP_TTS&&NP_TTS.on(" + JSONObject.quote(id) + ",'" + type + "'," + at + ")");
    }

    private void js(String code) {
        runOnUiThread(() -> { if (web != null) web.evaluateJavascript(code, null); });
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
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
        pool.shutdownNow();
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
            String type = p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : p.endsWith(".json") ? "application/json" : "application/octet-stream";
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

    private String download(String address) throws IOException {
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
                for (int n; (n = in.read(b)) > 0 && out.size() < MAX_BYTES; ) out.write(b, 0, n);
            }
            byte[] all = out.toByteArray();
            Charset cs = StandardCharsets.UTF_8;
            String head = c.getContentType() + " " + new String(all, 0, Math.min(200, all.length), StandardCharsets.ISO_8859_1);
            Matcher m = CHARSET.matcher(head);
            if (m.find()) try { cs = Charset.forName(m.group(1)); } catch (IllegalArgumentException ignored) { }
            return new String(all, cs);
        } finally {
            c.disconnect();
        }
    }

    private class Bridge {
        @JavascriptInterface
        public void get(String id, String url) {
            pool.execute(() -> {
                String body = "";
                boolean ok = false;
                try { body = download(url); ok = true; } catch (Exception e) { body = String.valueOf(e.getMessage()); }
                js("NP_LIVE.got(" + JSONObject.quote(id) + "," + ok + "," + JSONObject.quote(body) + ")");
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
                boolean set = false;
                try {
                    Set<Voice> all = voice.isEmpty() ? null : tts.getVoices();
                    if (all != null) for (Voice v : all) if (v.getName().equals(voice)) { set = tts.setVoice(v) == TextToSpeech.SUCCESS; break; }
                } catch (RuntimeException ignored) { }
                if (!set && tts.setLanguage(Locale.forLanguageTag(lang)) < TextToSpeech.LANG_AVAILABLE) { event(id, "error", -1); return; }
                tts.setSpeechRate(rate);
                if (tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, id) != TextToSpeech.SUCCESS) event(id, "error", -2);
            });
        }

        @JavascriptInterface
        public void stop() { if (ready) tts.stop(); }

        @JavascriptInterface
        public void installVoices() { runOnUiThread(() -> open(new Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA))); }

        @JavascriptInterface
        public void keepAwake(boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }
    }
}
