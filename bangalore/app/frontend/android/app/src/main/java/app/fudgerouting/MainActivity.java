package app.fudgerouting;

import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import app.fudgerouting.health.FudgeHealthPlugin;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(FudgeHealthPlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
    }
}
