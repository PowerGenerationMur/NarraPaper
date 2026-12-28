package app.narrapaper;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;

/** The pictures in the car's lists. A car takes them only from the phone, so this fetches one when it is asked for, and keeps it. Only the site's own small copies and the agency's photos go through here. */
public class Art extends ContentProvider {
    static Uri of(String picture) { return new Uri.Builder().scheme("content").authority("app.narrapaper.art").appendPath(picture).build(); }

    @Override
    public ParcelFileDescriptor openFile(Uri u, String mode) throws FileNotFoundException {
        String p = u.getLastPathSegment();
        if (!"r".equals(mode) || p == null || !p.matches("pics/[a-z0-9]{4,40}\\.webp|https://media\\.shafaq\\.com/[^?#]+")) throw new FileNotFoundException();
        File dir = new File(getContext().getCacheDir(), "art"), f = new File(dir, Integer.toHexString(p.hashCode()) + ".jpg");
        dir.mkdirs();
        if (!f.exists()) {
            File[] all = dir.listFiles();
            if (all != null && all.length > 300) for (File x : all) if (System.currentTimeMillis() - x.lastModified() > 86_400_000L) x.delete();
            try {
                Bitmap b = Car.small(Car.get(p.startsWith("https://") ? p : getContext().getString(R.string.site) + p, 6_000_000), 240);
                if (b == null) throw new IOException("no picture");
                File part = File.createTempFile("art", null, dir);
                try (FileOutputStream o = new FileOutputStream(part)) { b.compress(Bitmap.CompressFormat.JPEG, 82, o); }
                if (!part.renameTo(f)) part.delete();
            } catch (IOException | RuntimeException e) { throw new FileNotFoundException(e.getMessage()); }
        }
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri u) { return "image/jpeg"; }
    @Override public Cursor query(Uri u, String[] a, String b, String[] c, String d) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
