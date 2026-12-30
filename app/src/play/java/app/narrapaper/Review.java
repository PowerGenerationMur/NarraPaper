package app.narrapaper;

import android.app.Activity;
import android.content.SharedPreferences;
import android.util.Log;
import com.google.android.play.core.review.ReviewManager;
import com.google.android.play.core.review.ReviewManagerFactory;

/**
 * Google's own rating window, inside the app. Google's rules: no key opens it, nothing is asked before it, it comes seldom,
 * and it never tells what the reader did. So it comes by itself after a story was closed, from the third day of use, at most every 35 days.
 */
final class Review {
    private Review() { }
    static void moment(Activity a) {
        SharedPreferences kept = a.getSharedPreferences("review", 0);
        long today = System.currentTimeMillis() / 86400000L;
        int days = kept.getInt("days", 0);
        if (kept.getLong("day", 0) != today) kept.edit().putLong("day", today).putInt("days", ++days).apply();
        if (days < 3 || today - kept.getLong("asked", 0) < 35) { Log.i("NarraPaper", "NP_REVIEW not yet, day " + days); return; }
        ReviewManager google = ReviewManagerFactory.create(a);
        google.requestReviewFlow().addOnCompleteListener(got -> {
            Log.i("NarraPaper", "NP_REVIEW " + (got.isSuccessful() ? "asks" : "refused: " + got.getException()));
            if (!got.isSuccessful() || a.isFinishing() || a.isDestroyed() || !a.hasWindowFocus()) return;
            kept.edit().putLong("asked", today).apply();
            google.launchReviewFlow(a, got.getResult());
        });
    }
}
