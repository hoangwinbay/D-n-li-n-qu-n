package com.vortex.mod;

import android.content.Context;
import android.content.SharedPreferences;

public final class KeyStorage {
    private static final String PREFS_NAME = "vortex_secure_prefs";
    private static final String KEY_LICENSE = "license_key";

    private KeyStorage() {}

    public static void saveKey(Context ctx, String key) {
        SharedPreferences prefs = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        prefs.edit().putString(KEY_LICENSE, key).apply();
    }

    public static String loadKey(Context ctx) {
        SharedPreferences prefs = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        return prefs.getString(KEY_LICENSE, "");
    }

    public static void clearKey(Context ctx) {
        SharedPreferences prefs = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        prefs.edit().remove(KEY_LICENSE).apply();
    }
}
