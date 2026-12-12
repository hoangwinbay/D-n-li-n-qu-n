package com.vortex.mod;

import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.os.Build;

import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

public final class SignatureBypass {
    private static boolean installed = false;

    private SignatureBypass() {}

    private static native boolean nativeEnableHiddenApi();

    public static void enableHiddenApiAccess() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.P) return;
        try {
            System.loadLibrary("vortexcore");
            if (nativeEnableHiddenApi()) {
                android.util.Log.i("VortexCore", "HiddenApiBypass via native pthread OK");
                return;
            }
        } catch (Throwable t) {
            android.util.Log.e("VortexCore", "nativeEnableHiddenApi failed: " + t);
        }
        try {
            Method forName = Class.class.getDeclaredMethod("forName", String.class);
            Method getDeclaredMethod = Class.class.getDeclaredMethod("getDeclaredMethod", String.class, Class[].class);
            Class<?> vmRuntimeClass = (Class<?>) forName.invoke(null, "dalvik.system.VMRuntime");
            Method getRuntime = (Method) getDeclaredMethod.invoke(vmRuntimeClass, "getRuntime", new Class[0]);
            Method setExemptions = (Method) getDeclaredMethod.invoke(vmRuntimeClass, "setHiddenApiExemptions", new Class[]{String[].class});
            Object runtime = getRuntime.invoke(null);
            setExemptions.invoke(runtime, new Object[]{new String[]{"L"}});
            android.util.Log.i("VortexCore", "HiddenApiBypass via reflection OK");
        } catch (Throwable t) {
            android.util.Log.e("VortexCore", "HiddenApiBypass reflection failed: " + t);
        }
    }

    public static synchronized void install(Context context, String originalCertHex) {
        if (installed || originalCertHex == null || originalCertHex.isEmpty()) return;
        enableHiddenApiAccess();
        try {
            final String targetPkg = context.getPackageName();
            final Signature fakeSig = new Signature(originalCertHex);

            Class<?> activityThreadClass = Class.forName("android.app.ActivityThread");
            Method currentActivityThread = activityThreadClass.getDeclaredMethod("currentActivityThread");
            Object activityThread = currentActivityThread.invoke(null);

            Field sPackageManagerField = activityThreadClass.getDeclaredField("sPackageManager");
            sPackageManagerField.setAccessible(true);
            final Object originalPM = sPackageManagerField.get(activityThread);

            Class<?> iPackageManagerClass = Class.forName("android.content.pm.IPackageManager");
            Object proxyPM = Proxy.newProxyInstance(
                    iPackageManagerClass.getClassLoader(),
                    new Class<?>[]{iPackageManagerClass},
                    new InvocationHandler() {
                        @Override
                        public Object invoke(Object proxy, Method method, Object[] args) throws Throwable {
                            Object result = method.invoke(originalPM, args);
                            String name = method.getName();
                            if (args != null && args.length > 0 && targetPkg.equals(String.valueOf(args[0]))) {
                                android.util.Log.i("VortexCore", "IPM call: " + name);
                            }
                            if ("hasSigningCertificate".equals(name) || "hasUidSigningCertificate".equals(name)) {
                                if (args != null && args.length > 0 && targetPkg.equals(String.valueOf(args[0]))) {
                                    android.util.Log.i("VortexCore", "Spoofing " + name + " -> true");
                                    return Boolean.TRUE;
                                }
                            }
                            if (("getPackageInfo".equals(name) || "getPackageInfoVersioned".equals(name))
                                    && result instanceof PackageInfo) {
                                PackageInfo info = (PackageInfo) result;
                                if (targetPkg.equals(info.packageName)) {
                                    if (info.signatures != null && info.signatures.length > 0) {
                                        info.signatures[0] = fakeSig;
                                        android.util.Log.i("VortexCore", "Spoofed info.signatures[0]");
                                    }
                                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P && info.signingInfo != null) {
                                        try {
                                            Field detailsField = info.signingInfo.getClass().getDeclaredField("mSigningDetails");
                                            detailsField.setAccessible(true);
                                            Object details = detailsField.get(info.signingInfo);
                                            if (details != null) {
                                                for (String fn : new String[]{"signatures", "mSignatures"}) {
                                                    try {
                                                        Field sigsField = details.getClass().getDeclaredField(fn);
                                                        sigsField.setAccessible(true);
                                                        sigsField.set(details, new Signature[]{fakeSig});
                                                        break;
                                                    } catch (NoSuchFieldException ignored) {}
                                                }
                                                for (String fn : new String[]{"pastSigningCertificates", "mPastSigningCertificates"}) {
                                                    try {
                                                        Field pastField = details.getClass().getDeclaredField(fn);
                                                        pastField.setAccessible(true);
                                                        if (pastField.get(details) != null) {
                                                            pastField.set(details, new Signature[]{fakeSig});
                                                        }
                                                        break;
                                                    } catch (NoSuchFieldException ignored) {}
                                                }
                                            }
                                            Signature[] apkSigs = info.signingInfo.getApkContentsSigners();
                                            android.util.Log.i("VortexCore", "After spoof getApkContentsSigners len="
                                                    + (apkSigs != null ? apkSigs.length : -1)
                                                    + (apkSigs != null && apkSigs.length > 0 ? " match=" + fakeSig.equals(apkSigs[0]) : ""));
                                        } catch (Throwable t) {
                                            android.util.Log.e("VortexCore", "signingInfo spoof err: " + t);
                                        }
                                    }
                                }
                            }
                            return result;
                        }
                    });

            sPackageManagerField.set(activityThread, proxyPM);
            PackageManager pm = context.getPackageManager();
            Field mPmField = pm.getClass().getDeclaredField("mPM");
            mPmField.setAccessible(true);
            mPmField.set(pm, proxyPM);
            installed = true;
            android.util.Log.i("VortexCore", "SignatureBypass installed OK for " + targetPkg);
        } catch (Throwable t) {
            android.util.Log.e("VortexCore", "SignatureBypass.install failed: " + t, t);
        }
    }
}
