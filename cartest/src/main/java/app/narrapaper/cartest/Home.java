package app.narrapaper.cartest;

import android.app.Activity;
import android.appwidget.AppWidgetHost;
import android.appwidget.AppWidgetHostView;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.os.Bundle;
import android.util.Log;
import android.view.Gravity;
import android.widget.LinearLayout;

/** Plays the part of a home screen for the test (tools/car-test.sh): the app's widget as four by three cells of a usual phone, and below it in the smallest size it takes. */
public class Home extends Activity {
    private AppWidgetHost host;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout all = new LinearLayout(this);
        all.setOrientation(LinearLayout.VERTICAL);
        all.setGravity(Gravity.CENTER);
        all.setBackgroundColor(0xff5b7f95);
        setContentView(all);
        host = new AppWidgetHost(this, 1);
        host.deleteHost();
        AppWidgetManager m = AppWidgetManager.getInstance(this);
        float d = getResources().getDisplayMetrics().density;
        for (int[] s : new int[][] {{350, 280}, {250, 180}}) {
            int id = host.allocateAppWidgetId();
            boolean ok = m.bindAppWidgetIdIfAllowed(id, new ComponentName("app.narrapaper", "app.narrapaper.Widget"));
            Log.i("CarTest", "WIDGET " + s[0] + "x" + s[1] + " " + ok);
            if (!ok) continue;
            AppWidgetHostView v = host.createView(this, id, m.getAppWidgetInfo(id));
            v.setPadding(0, 0, 0, 0);
            v.updateAppWidgetSize(null, s[0], s[1], s[0], s[1]);
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams((int) (s[0] * d), (int) (s[1] * d));
            p.bottomMargin = (int) (24 * d);
            all.addView(v, p);
        }
    }

    @Override protected void onStart() { super.onStart(); host.startListening(); }
    @Override protected void onStop() { super.onStop(); host.stopListening(); }
}
