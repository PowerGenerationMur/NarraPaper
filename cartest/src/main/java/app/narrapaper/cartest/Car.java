package app.narrapaper.cartest;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.MediaMetadata;
import android.media.browse.MediaBrowser;
import android.media.session.MediaController;
import android.media.session.PlaybackState;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.widget.ImageView;
import java.util.List;

/** Plays the part of a car for the test (tools/car-test.sh): it asks the app's radio for its sections, its stories and a picture, plays, turns to the next story and holds, and reports each step. */
public class Car extends Activity {
    private final Handler h = new Handler(Looper.getMainLooper());
    private MediaBrowser car;
    private MediaController keys;
    private ImageView screen;
    private String first;
    private int skips;
    private boolean held;

    private static void say(String s) { Log.i("CarTest", s); }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        screen = new ImageView(this);
        setContentView(screen);
        car = new MediaBrowser(this, new ComponentName("app.narrapaper", "app.narrapaper.Car"), new MediaBrowser.ConnectionCallback() {
            @Override public void onConnected() {
                keys = new MediaController(Car.this, car.getSessionToken());
                if (getIntent().hasExtra("link")) { link(); return; }
                keys.registerCallback(watch, h);
                car.subscribe(car.getRoot(), new MediaBrowser.SubscriptionCallback() {
                    @Override public void onChildrenLoaded(String p, List<MediaBrowser.MediaItem> all) {
                        StringBuilder s = new StringBuilder("SECTIONS " + all.size());
                        for (MediaBrowser.MediaItem i : all) s.append(" ").append(i.getMediaId());
                        say(s.toString());
                        // English is read within a minute, so there is always something to play.
                        stories("en-iraq");
                    }
                });
            }
            @Override public void onConnectionFailed() { say("REFUSED"); }
        }, null);
        car.connect();
    }

    /** For tools/car-link-test.sh: presses the keys it is told to, and says every second what the car shows. */
    private void link() {
        registerReceiver(new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) {
                String k = i.getStringExtra("key");
                MediaController.TransportControls t = keys.getTransportControls();
                say("KEY " + k);
                if ("play".equals(k)) t.play(); else if ("pause".equals(k)) t.pause(); else if ("next".equals(k)) t.skipToNext();
            }
        }, new IntentFilter("app.narrapaper.cartest.KEY"), RECEIVER_EXPORTED);
        h.post(new Runnable() {
            @Override public void run() {
                PlaybackState s = keys.getPlaybackState();
                MediaMetadata m = keys.getMetadata();
                if (s != null && m != null) say("LINK " + s.getState() + " " + (s.getPosition() + (s.getState() == PlaybackState.STATE_PLAYING ? (long) ((SystemClock.elapsedRealtime() - s.getLastPositionUpdateTime()) * s.getPlaybackSpeed()) : 0)) / 1000
                    + " " + m.getLong(MediaMetadata.METADATA_KEY_DURATION) / 1000 + " " + m.getString(MediaMetadata.METADATA_KEY_TITLE));
                h.postDelayed(this, 1000);
            }
        });
    }

    private void stories(String section) {
        car.subscribe(section, new MediaBrowser.SubscriptionCallback() {
            @Override public void onChildrenLoaded(String p, List<MediaBrowser.MediaItem> all) {
                say("STORIES " + p + " " + all.size());
                if (all.isEmpty()) { if (section.equals("en-iraq")) stories("en-world"); return; }
                for (MediaBrowser.MediaItem i : all) if (i.getDescription().getIconUri() != null) {
                    new Thread(() -> {
                        try { Bitmap m = BitmapFactory.decodeStream(getContentResolver().openInputStream(i.getDescription().getIconUri())); say("PICTURE " + m.getWidth() + "x" + m.getHeight()); } catch (Exception e) { say("NO PICTURE " + e); }
                    }).start();
                    break;
                }
                first = all.get(0).getMediaId();
                keys.getTransportControls().playFromMediaId(first, null);
            }
        });
    }

    private final MediaController.Callback watch = new MediaController.Callback() {
        @Override public void onMetadataChanged(MediaMetadata m) {
            if (m == null) return;
            Bitmap c = m.getBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART);
            say("SHOWS " + m.getString(MediaMetadata.METADATA_KEY_TITLE) + " | " + m.getString(MediaMetadata.METADATA_KEY_ARTIST) + (c == null ? "" : " | cover " + c.getWidth()));
            if (c != null) screen.setImageBitmap(c);
        }
        @Override public void onPlaybackStateChanged(PlaybackState s) {
            if (s == null) return;
            boolean next = (s.getActions() & PlaybackState.ACTION_SKIP_TO_NEXT) != 0;
            say("STATE " + s.getState() + " next " + next + " extra " + s.getCustomActions().size() + (s.getErrorMessage() == null ? "" : " " + s.getErrorMessage()));
            if (s.getState() != PlaybackState.STATE_PLAYING || held) return;
            h.removeCallbacksAndMessages(null);
            // Five stories, then the break, where the key for the next story is gone.
            if (!next) { say("BREAK"); held = true; h.postDelayed(() -> keys.getTransportControls().skipToNext(), 1000); h.postDelayed(() -> { say("PAUSING"); keys.getTransportControls().pause(); }, 3000); h.postDelayed(() -> say("DONE " + keys.getPlaybackState().getState()), 5000); return; }
            h.postDelayed(() -> { skips++; say("NEXT " + skips); keys.getTransportControls().skipToNext(); }, 2500);
        }
    };

    @Override
    protected void onDestroy() { car.disconnect(); super.onDestroy(); }
}
