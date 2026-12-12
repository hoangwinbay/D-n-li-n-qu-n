package com.vortex.mod;

import android.content.Context;
import com.garena.game.kgtw.NGameApplication;

public class VortexApplication extends NGameApplication {
    // Populate with hex-encoded X.509 certificate from base com.garena.game.kgvn.apk
    private static final String GARENA_ORIGINAL_CERT_HEX = "3082019d30820106a003020102020463257a3f300d06092a864886f70d010105050030123110300e060355040a0c0754656e63656e743020170d3136303331353039303431335a180f32303636303330333039303431335a30123110300e060355040a0c0754656e63656e7430819f300d06092a864886f70d010101050003818d0030818902818100b53e640f86ee356dfa59ea1459c460250b883d95e539a8887dcfab30d836f10e5ccd90c73a2b931ec4848afd0c37393b87a33a8a66e9e5f56617d1fe86ce271023834395e89eac5ed7dd1f0b3964c9197d6d531c62fb33c9db8e244ea3beb5da0aa73701bebbaade9280aff8b8b2af294d65ce259a1c81842fdb9c5ca1fea1470203010001300d06092a864886f70d01010505000381810099a327d149220ac199fed36a7c6fc026237f9589b473b9f2454266259f7a92718b17b571ffea7cd4c0c7e44478142ac3273bd6e5af7eb2025054d23797505e4cd17d1f69be8ba5f814cd6b4ae9edd45dfe3513a221907fb2eff10a4f5eefe4818dfc093ab19628231068790cc3b615a5d103341e6ab88c6438d3f02f5d947d55";

    @Override
    protected void attachBaseContext(Context base) {
        android.util.Log.i("VortexCore", "VortexApplication.attachBaseContext");
        SignatureBypass.install(base, GARENA_ORIGINAL_CERT_HEX);
        super.attachBaseContext(base);
    }

    @Override
    public void onCreate() {
        android.util.Log.i("VortexCore", "VortexApplication.onCreate");
        super.onCreate();
        LoaderInit.init(this);
    }
}
