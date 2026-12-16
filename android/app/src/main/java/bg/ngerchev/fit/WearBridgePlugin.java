package bg.ngerchev.fit;

import android.content.Context;
import android.content.SharedPreferences;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import android.content.Intent;
import android.net.Uri;
import androidx.wear.remote.interactions.RemoteActivityHelper;
import com.google.android.gms.wearable.CapabilityClient;
import com.google.android.gms.wearable.CapabilityInfo;
import com.google.android.gms.wearable.MessageClient;
import com.google.android.gms.wearable.MessageEvent;
import com.google.android.gms.wearable.Node;
import com.google.android.gms.wearable.Wearable;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import org.json.JSONArray;

/** Мост телефон ↔ часовник (Wear OS Data Layer). Действията от часовника стигат до JS като събитие "watchAction". */
@CapacitorPlugin(name = "WearBridge")
public class WearBridgePlugin extends Plugin implements MessageClient.OnMessageReceivedListener {
    static final String PATH_ACTION = "/fit/action";
    static final String PATH_STATE = "/fit/state";
    static final String PREFS = "fit_wear";
    static volatile WearBridgePlugin instance;
    static final String CAP = "fit_watch_app";
    static final Executor BG = Executors.newSingleThreadExecutor();

    @Override
    public void load() {
        instance = this;
        Wearable.getMessageClient(getContext()).addListener(this);
    }

    @Override
    protected void handleOnDestroy() {
        Wearable.getMessageClient(getContext()).removeListener(this);
        if (instance == this) instance = null;
    }

    @Override
    public void onMessageReceived(MessageEvent event) {
        if (!PATH_ACTION.equals(event.getPath())) return;
        deliver(new String(event.getData(), StandardCharsets.UTF_8));
    }

    void deliver(String json) {
        JSObject o = new JSObject();
        o.put("json", json);
        notifyListeners("watchAction", o, true);
    }

    /** Опашка, събрана от WearListenerService, докато FIT е бил затворен. */
    static synchronized void enqueue(Context ctx, String json) {
        SharedPreferences sp = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        try {
            JSONArray q = new JSONArray(sp.getString("queue", "[]"));
            q.put(json);
            while (q.length() > 500) q.remove(0);
            sp.edit().putString("queue", q.toString()).apply();
        } catch (Exception ignored) { }
    }

    @PluginMethod
    public void drainQueue(PluginCall call) {
        String q;
        synchronized (WearBridgePlugin.class) {
            SharedPreferences sp = getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            q = sp.getString("queue", "[]");
            sp.edit().putString("queue", "[]").apply();
        }
        JSObject r = new JSObject();
        r.put("items", q);
        call.resolve(r);
    }

    @PluginMethod
    public void sendState(PluginCall call) {
        final byte[] data = call.getString("json", "{}").getBytes(StandardCharsets.UTF_8);
        Wearable.getNodeClient(getContext()).getConnectedNodes()
            .addOnSuccessListener((List<Node> nodes) -> {
                for (Node n : nodes) Wearable.getMessageClient(getContext()).sendMessage(n.getId(), PATH_STATE, data);
                JSObject r = new JSObject();
                r.put("nodes", nodes.size());
                call.resolve(r);
            })
            .addOnFailureListener(e -> {
                JSObject r = new JSObject();
                r.put("nodes", 0);
                call.resolve(r);
            });
    }

    @PluginMethod
    public void showWorkout(PluginCall call) {
        WorkoutNotifier.show(getContext(), call.getString("json", "{}"));
        call.resolve();
    }

    @PluginMethod
    public void clearWorkout(PluginCall call) {
        WorkoutNotifier.clear(getContext());
        call.resolve();
    }

    @PluginMethod
    public void status(PluginCall call) {
        Wearable.getNodeClient(getContext()).getConnectedNodes()
            .addOnSuccessListener((List<Node> nodes) -> {
                StringBuilder names = new StringBuilder();
                for (Node n : nodes) { if (names.length() > 0) names.append(", "); names.append(n.getDisplayName()); }
                JSObject r = new JSObject();
                r.put("nodes", nodes.size());
                r.put("names", names.toString());
                call.resolve(r);
            })
            .addOnFailureListener(e -> {
                JSObject r = new JSObject();
                r.put("nodes", 0);
                r.put("names", "");
                call.resolve(r);
            });
    }

    /** Свързан ли е часовник и има ли FIT на него (същият пакет и подпис). */
    @PluginMethod
    public void watchInfo(PluginCall call) {
        Wearable.getNodeClient(getContext()).getConnectedNodes()
            .addOnSuccessListener((List<Node> nodes) -> Wearable.getCapabilityClient(getContext())
                .getCapability(CAP, CapabilityClient.FILTER_REACHABLE)
                .addOnSuccessListener((CapabilityInfo info) -> {
                    StringBuilder names = new StringBuilder();
                    for (Node n : nodes) { if (names.length() > 0) names.append(", "); names.append(n.getDisplayName()); }
                    JSObject r = new JSObject();
                    r.put("nodes", nodes.size());
                    r.put("names", names.toString());
                    r.put("withApp", info.getNodes().size());
                    call.resolve(r);
                })
                .addOnFailureListener(e -> {
                    JSObject r = new JSObject();
                    r.put("nodes", nodes.size());
                    r.put("withApp", -1);
                    call.resolve(r);
                }))
            .addOnFailureListener(e -> {
                JSObject r = new JSObject();
                r.put("nodes", 0);
                r.put("withApp", 0);
                call.resolve(r);
            });
    }

    /** Отваря FIT на часовника от телефона (без ограниченията за стартиране от фона на Wear OS). */
    @PluginMethod
    public void openOnWatch(PluginCall call) {
        final android.content.Context ctx = getContext();
        Wearable.getCapabilityClient(ctx).getCapability(CAP, CapabilityClient.FILTER_REACHABLE)
            .addOnSuccessListener((CapabilityInfo info) -> {
                Set<String> ids = new HashSet<>();
                for (Node n : info.getNodes()) ids.add(n.getId());
                JSObject r = new JSObject();
                r.put("opened", ids.size());
                if (ids.isEmpty()) { call.resolve(r); return; }
                RemoteActivityHelper helper = new RemoteActivityHelper(ctx, BG);
                Intent i = new Intent(Intent.ACTION_VIEW).addCategory(Intent.CATEGORY_BROWSABLE).setData(Uri.parse("fitwatch://open"));
                for (String id : ids) {
                    try {
                        com.google.common.util.concurrent.ListenableFuture<Void> f = helper.startRemoteActivity(i, id);
                        f.addListener(() -> {
                            try { f.get(); }
                            catch (Exception e) { Wearable.getMessageClient(ctx).sendMessage(id, "/fit/open", new byte[0]); }
                        }, BG);
                    } catch (Exception e) {
                        Wearable.getMessageClient(ctx).sendMessage(id, "/fit/open", new byte[0]);
                    }
                }
                call.resolve(r);
            })
            .addOnFailureListener(e -> { JSObject r = new JSObject(); r.put("opened", 0); call.resolve(r); });
    }
}
