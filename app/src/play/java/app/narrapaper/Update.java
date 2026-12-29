package app.narrapaper;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;

/** The edition for Google Play: the store keeps it up to date, so it neither looks for a new version nor installs anything. */
final class Update {
    private Update() { }
    static final boolean STORE = true;
    static int mine(Context c) {
        try { return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionCode; } catch (PackageManager.NameNotFoundException e) { return 0; }
    }
    static int newest(Context c) { return 0; }
    static boolean allowed(Context c) { return false; }
    static Intent permit(Context c) { return new Intent(); }
    static void install(Context c, int code) { }
    static void watch(Context c) { }
}
