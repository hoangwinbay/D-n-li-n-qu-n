package com.vortex.mod;

import android.content.Context;

public final class LoaderInit {
    private static boolean loaded = false;

    private LoaderInit() {}

    public static synchronized void init(Context ctx) {
        if (loaded) return;
        System.loadLibrary("vortexcore");
        loaded = true;
        // Trigger AuthDialog / saved key verification on UI thread
        String saved = KeyStorage.loadKey(ctx);
        if (!saved.isEmpty()) {
            new Thread(() -> AuthClient.verifyKey(ctx, saved)).start();
        }
    }

    public static native void nativeSetFeature(int featureId, boolean enabled);
    public static native void nativeSetCameraDistance(float distance);
    public static native void nativeToggleMenu();
}
