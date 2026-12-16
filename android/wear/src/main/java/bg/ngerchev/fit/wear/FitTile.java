package bg.ngerchev.fit.wear;

import android.content.Context;
import android.content.SharedPreferences;
import androidx.wear.protolayout.ActionBuilders;
import androidx.wear.protolayout.ColorBuilders;
import androidx.wear.protolayout.DimensionBuilders;
import androidx.wear.protolayout.LayoutElementBuilders;
import androidx.wear.protolayout.ModifiersBuilders;
import androidx.wear.protolayout.ResourceBuilders;
import androidx.wear.protolayout.TimelineBuilders;
import androidx.wear.tiles.RequestBuilders;
import androidx.wear.tiles.TileBuilders;
import androidx.wear.tiles.TileService;
import com.google.common.util.concurrent.Futures;
import com.google.common.util.concurrent.ListenableFuture;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Плочка FIT: от циферблата плъзгаш наляво и с едно докосване пускаш тренировката (или се връщаш в текущата).
 * Ръчният старт не зависи от телефона — FIT на часовника праща START_PLAN и телефонът записва тренировката.
 */
public class FitTile extends TileService {
    static final String RES_VER = "1";

    static void refresh(Context c) {
        try { TileService.getUpdater(c).requestUpdate(FitTile.class); } catch (Exception ignored) { }
    }

    @Override
    protected ListenableFuture<TileBuilders.Tile> onTileRequest(RequestBuilders.TileRequest req) {
        SharedPreferences sp = getSharedPreferences(WatchActivity.PREFS, Context.MODE_PRIVATE);
        boolean active = false;
        String line = "Днешна тренировка";
        try {
            JSONObject s = new JSONObject(sp.getString("state", "{}"));
            active = s.optBoolean("active", false);
            if (active) {
                JSONArray ex = s.optJSONArray("ex");
                String cur = s.optString("cur", "");
                if (ex != null) for (int i = 0; i < ex.length(); i++) {
                    JSONObject e = ex.optJSONObject(i);
                    if (e != null && cur.equals(e.optString("id"))) {
                        String m = e.optString("machine", "");
                        line = (m.isEmpty() ? e.optString("name", "Тренировка") : m) + " · серия " + s.optInt("setNo", 1);
                    }
                }
            } else if (!s.optString("summary", "").isEmpty()) line = s.optString("summary");
        } catch (Exception ignored) { }

        ActionBuilders.AndroidActivity.Builder activity = new ActionBuilders.AndroidActivity.Builder()
            .setPackageName(getPackageName())
            .setClassName(WatchActivity.class.getName());
        if (!active) activity.addKeyToExtraMapping(WatchActivity.EXTRA_START, new ActionBuilders.AndroidStringExtra.Builder().setValue("1").build());
        ModifiersBuilders.Clickable click = new ModifiersBuilders.Clickable.Builder()
            .setId(active ? "open" : "start")
            .setOnClick(new ActionBuilders.LaunchAction.Builder().setAndroidActivity(activity.build()).build())
            .build();

        LayoutElementBuilders.Text logo = text("FIT", 26, 0xFF12A150, true);
        LayoutElementBuilders.Text info = text(line, 14, 0xFFECEEF2, false);
        LayoutElementBuilders.Box button = new LayoutElementBuilders.Box.Builder()
            .setWidth(DimensionBuilders.dp(150))
            .setHeight(DimensionBuilders.dp(56))
            .setModifiers(new ModifiersBuilders.Modifiers.Builder()
                .setClickable(click)
                .setBackground(new ModifiersBuilders.Background.Builder()
                    .setColor(ColorBuilders.argb(active ? 0xFFFF6A1A : 0xFF12A150))
                    .setCorner(new ModifiersBuilders.Corner.Builder().setRadius(DimensionBuilders.dp(28)).build())
                    .build())
                .build())
            .addContent(text(active ? "Към тренировката" : "▶  Тренировка", 16, 0xFFFFFFFF, true))
            .build();

        LayoutElementBuilders.Column col = new LayoutElementBuilders.Column.Builder()
            .setHorizontalAlignment(LayoutElementBuilders.HORIZONTAL_ALIGN_CENTER)
            .addContent(logo)
            .addContent(new LayoutElementBuilders.Spacer.Builder().setHeight(DimensionBuilders.dp(6)).build())
            .addContent(info)
            .addContent(new LayoutElementBuilders.Spacer.Builder().setHeight(DimensionBuilders.dp(12)).build())
            .addContent(button)
            .build();
        LayoutElementBuilders.Box root = new LayoutElementBuilders.Box.Builder()
            .setWidth(DimensionBuilders.expand())
            .setHeight(DimensionBuilders.expand())
            .addContent(col)
            .build();

        TileBuilders.Tile tile = new TileBuilders.Tile.Builder()
            .setResourcesVersion(RES_VER)
            .setFreshnessIntervalMillis(5 * 60 * 1000)
            .setTileTimeline(TimelineBuilders.Timeline.fromLayoutElement(root))
            .build();
        return Futures.immediateFuture(tile);
    }

    @Override
    protected ListenableFuture<ResourceBuilders.Resources> onTileResourcesRequest(RequestBuilders.ResourcesRequest req) {
        return Futures.immediateFuture(new ResourceBuilders.Resources.Builder().setVersion(RES_VER).build());
    }

    static LayoutElementBuilders.Text text(String s, float sp, int color, boolean bold) {
        return new LayoutElementBuilders.Text.Builder()
            .setText(s)
            .setMaxLines(2)
            .setFontStyle(new LayoutElementBuilders.FontStyle.Builder()
                .setSize(DimensionBuilders.sp(sp))
                .setWeight(bold ? LayoutElementBuilders.FONT_WEIGHT_BOLD : LayoutElementBuilders.FONT_WEIGHT_NORMAL)
                .setColor(ColorBuilders.argb(color))
                .build())
            .build();
    }
}
