package com.vortex.mod;

import android.os.Build;
import android.provider.Settings;
import android.content.Context;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public final class AuthClient {
    private static final String API_BASE = "http://127.0.0.1:8000";
    private static final String HMAC_SECRET = "change-me-in-production-hmac-key";

    public static final class VerifyResult {
        public final boolean ok;
        public final String message;
        public final String expiresAt;

        public VerifyResult(boolean ok, String message, String expiresAt) {
            this.ok = ok;
            this.message = message;
            this.expiresAt = expiresAt;
        }
    }

    private AuthClient() {}

    public static String getDeviceId(Context ctx) {
        String androidId = Settings.Secure.getString(ctx.getContentResolver(), Settings.Secure.ANDROID_ID);
        return androidId != null ? androidId : "UNKNOWN-DEVICE";
    }

    public static VerifyResult verifyKey(Context ctx, String key) {
        try {
            String deviceId = getDeviceId(ctx);
            String pkg = ctx.getPackageName();
            long ts = System.currentTimeMillis() / 1000L;
            String payload = key + "|" + deviceId + "|" + pkg + ":" + ts;
            String sig = hmacSha256(payload, HMAC_SECRET);

            JSONObject body = new JSONObject();
            body.put("key", key);
            body.put("device_id", deviceId);
            body.put("device_model", Build.MODEL);
            body.put("app_version", "1.0.0");
            body.put("package_name", pkg);
            body.put("timestamp", ts);
            body.put("signature", sig);

            URL url = new URL(API_BASE + "/api/v1/auth/verify");
            HttpURLConnection conn = (HttpURLConnection) url.openConnection();
            conn.setRequestMethod("POST");
            conn.setRequestProperty("Content-Type", "application/json");
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(5000);
            conn.setDoOutput(true);

            try (OutputStream os = conn.getOutputStream()) {
                os.write(body.toString().getBytes(StandardCharsets.UTF_8));
            }

            int code = conn.getResponseCode();
            BufferedReader br = new BufferedReader(new InputStreamReader(
                    code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream(),
                    StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = br.readLine()) != null) sb.append(line);
            JSONObject resp = new JSONObject(sb.toString());

            if (code == 200 && resp.optBoolean("ok", false)) {
                return new VerifyResult(true, "OK", resp.optString("expires_at", ""));
            }
            return new VerifyResult(false, resp.optString("detail", "Auth failed"), "");
        } catch (Exception e) {
            return new VerifyResult(false, e.getMessage(), "");
        }
    }

    private static String hmacSha256(String data, String secret) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        byte[] raw = mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
        StringBuilder hex = new StringBuilder();
        for (byte b : raw) hex.append(String.format("%02x", b));
        return hex.toString();
    }
}
