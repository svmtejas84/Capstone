package app.fudgerouting;

import android.content.Intent;
import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import app.fudgerouting.auth.FudgeAuthPlugin;
import app.fudgerouting.health.FudgeHealthPlugin;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    private static final String HC_RATIONALE = "androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE";
    private static final String PERMISSION_USAGE = "android.intent.action.VIEW_PERMISSION_USAGE";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(FudgeHealthPlugin.class);
        registerPlugin(FudgeAuthPlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        showPrivacyIfAsked(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        showPrivacyIfAsked(intent);
    }

    /** Health Connect opens the app with these actions to show how health data is used. */
    private void showPrivacyIfAsked(Intent intent) {
        if (intent == null || getBridge() == null) return;
        String action = intent.getAction();
        if (HC_RATIONALE.equals(action) || PERMISSION_USAGE.equals(action)) {
            getBridge().getWebView().post(() -> getBridge().getWebView().loadUrl(getBridge().getLocalUrl() + "/privacy"));
        }
    }
}
