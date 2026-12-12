package com.vortex.mod;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

public final class AuthDialog {
    private AuthDialog() {}

    public interface AuthCallback {
        void onAuthorized(String expiresAt);
    }

    public static void show(Activity activity, AuthCallback callback) {
        if (activity == null || activity.isFinishing()) return;

        Handler main = new Handler(Looper.getMainLooper());
        main.post(() -> {
            String deviceId = AuthClient.getDeviceId(activity);
            LinearLayout layout = new LinearLayout(activity);
            layout.setOrientation(LinearLayout.VERTICAL);
            int pad = (int) (16 * activity.getResources().getDisplayMetrics().density);
            layout.setPadding(pad, pad, pad, pad);

            TextView idView = new TextView(activity);
            idView.setText("Device ID: " + deviceId);
            layout.addView(idView);

            EditText input = new EditText(activity);
            input.setHint("Nhập Key kích hoạt (VORTEX-...)");
            String saved = KeyStorage.loadKey(activity);
            if (!saved.isEmpty()) input.setText(saved);
            layout.addView(input);

            AlertDialog dialog = new AlertDialog.Builder(activity)
                    .setTitle("Dự án Liên Quân — Kích Hoạt")
                    .setView(layout)
                    .setCancelable(false)
                    .setPositiveButton("Xác Nhận", null)
                    .setNeutralButton("Copy ID", (d, w) -> {
                        ClipboardManager cm = (ClipboardManager) activity.getSystemService(Context.CLIPBOARD_SERVICE);
                        if (cm != null) {
                            cm.setPrimaryClip(ClipData.newPlainText("DeviceID", deviceId));
                            Toast.makeText(activity, "Đã copy Device ID", Toast.LENGTH_SHORT).show();
                        }
                    })
                    .create();

            dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
                String key = input.getText().toString().trim();
                if (key.isEmpty()) {
                    Toast.makeText(activity, "Vui lòng nhập key", Toast.LENGTH_SHORT).show();
                    return;
                }
                new Thread(() -> {
                    AuthClient.VerifyResult res = AuthClient.verifyKey(activity, key);
                    main.post(() -> {
                        if (res.ok) {
                            KeyStorage.saveKey(activity, key);
                            Toast.makeText(activity, "Kích hoạt thành công (" + res.expiresAt + ")", Toast.LENGTH_LONG).show();
                            dialog.dismiss();
                            if (callback != null) callback.onAuthorized(res.expiresAt);
                        } else {
                            Toast.makeText(activity, "Lỗi: " + res.message, Toast.LENGTH_LONG).show();
                        }
                    });
                }).start();
            }));

            dialog.show();
        });
    }
}
