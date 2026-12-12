#include <android/log.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <jni.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "And64InlineHook.hpp"
#include "hooks/game_hooks.hpp"
#include "il2cpp/resolver.hpp"
#include "ui/overlay_menu.hpp"

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "VortexCore", __VA_ARGS__)

namespace {

using FnOpenAt = int (*)(int, const char*, int, mode_t);
using FnOpen = int (*)(const char*, int, mode_t);
using FnFopen = FILE* (*)(const char*, const char*);
using FnRegcomp = int (*)(void*, const char*, int);
using FnDlopen = void* (*)(const char*, int);
using FnAndroidDlopenExt = void* (*)(const char*, int, const void*);

FnOpenAt g_orig_openat = nullptr;
FnOpenAt g_orig_openat_2 = nullptr;
FnOpen g_orig_open = nullptr;
FnOpen g_orig_open_2 = nullptr;
FnFopen g_orig_fopen = nullptr;
FnRegcomp g_orig_regcomp = nullptr;
FnDlopen g_orig_dlopen = nullptr;
FnAndroidDlopenExt g_orig_android_dlopen_ext = nullptr;
const char* kOriginApk = "/data/user/0/com.garena.game.kgvn/files/origin.apk";

uintptr_t FindModuleBase(const char* name) {
    FILE* f = fopen("/proc/self/maps", "r");
    if (!f) return 0;
    char line[512];
    uintptr_t base = 0;
    while (fgets(line, sizeof(line), f)) {
        if (strstr(line, name)) {
            base = strtoull(line, nullptr, 16);
            break;
        }
    }
    fclose(f);
    return base;
}

uint32_t NoOpAnortVm(void*, void*, void*, void*, void*, void*, void*, int64_t) {
    return 0;
}

void PatchAnortIfLoaded() {
    static bool patched = false;
    if (patched) return;
    uintptr_t base = FindModuleBase("libanort.so");
    if (!base) return;
    patched = true;
    void* target = reinterpret_cast<void*>(base + 0x1588e0);
    void* orig = nullptr;
    A64HookFunction(target, reinterpret_cast<void*>(&NoOpAnortVm), &orig);
    LOGI("Patched libanort.so worker at 0x%zx (base=0x%zx)", static_cast<size_t>(base + 0x1588e0), static_cast<size_t>(base));
}

void* HookedDlopen(const char* filename, int flags) {
    void* ret = g_orig_dlopen(filename, flags);
    if (filename) LOGI("dlopen: %s -> %p", filename, ret);
    return ret;
}

void* HookedAndroidDlopenExt(const char* filename, int flags, const void* extinfo) {
    void* ret = g_orig_android_dlopen_ext(filename, flags, extinfo);
    if (filename) LOGI("android_dlopen_ext: %s -> %p", filename, ret);
    return ret;
}

const char* MaybeRedirectApk(const char* path, const char* api) {
    if (!path) return path;
    static int dbg_cnt = 0;
    if (dbg_cnt < 10) {
        ++dbg_cnt;
        LOGI("IO %s: %s", api, path);
    }
    if (strstr(path, ".apk")) {
        LOGI("APK %s: %s", api, path);
    }
    if (strstr(path, "com.garena.game.kgvn") && strstr(path, "/base.apk")) {
        if (access(kOriginApk, R_OK) == 0) {
            LOGI("Redirecting %s: %s -> %s", api, path, kOriginApk);
            return kOriginApk;
        }
    }
    return path;
}

int HookedOpenAt(int dirfd, const char* pathname, int flags, mode_t mode) {
    return g_orig_openat(dirfd, MaybeRedirectApk(pathname, "openat"), flags, mode);
}

int HookedOpenAt2(int dirfd, const char* pathname, int flags, mode_t mode) {
    return g_orig_openat_2(dirfd, MaybeRedirectApk(pathname, "__openat_2"), flags, mode);
}

int HookedOpen(const char* pathname, int flags, mode_t mode) {
    return g_orig_open(MaybeRedirectApk(pathname, "open"), flags, mode);
}

int HookedOpen2(const char* pathname, int flags, mode_t mode) {
    return g_orig_open_2(MaybeRedirectApk(pathname, "__open_2"), flags, mode);
}

FILE* HookedFopen(const char* pathname, const char* mode) {
    return g_orig_fopen(MaybeRedirectApk(pathname, "fopen"), mode);
}

int HookedRegcomp(void* preg, const char* pattern, int cflags) {
    LOGI("regcomp: pattern=%s cflags=0x%x", pattern ? pattern : "(null)", cflags);
    return g_orig_regcomp(preg, pattern, cflags);
}

void InstallOpenHook() {
    static bool done = false;
    if (done) return;
    done = true;
    void* libc = dlopen("libc.so", RTLD_NOLOAD);
    if (!libc) return;
    if (void* p = dlsym(libc, "openat")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedOpenAt), reinterpret_cast<void**>(&g_orig_openat));
    }
    if (void* p = dlsym(libc, "__openat_2")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedOpenAt2), reinterpret_cast<void**>(&g_orig_openat_2));
    }
    if (void* p = dlsym(libc, "open")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedOpen), reinterpret_cast<void**>(&g_orig_open));
    }
    if (void* p = dlsym(libc, "__open_2")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedOpen2), reinterpret_cast<void**>(&g_orig_open_2));
    }
    if (void* p = dlsym(libc, "fopen")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedFopen), reinterpret_cast<void**>(&g_orig_fopen));
    }
    if (void* p = dlsym(libc, "regcomp")) {
        A64HookFunction(p, reinterpret_cast<void*>(&HookedRegcomp), reinterpret_cast<void**>(&g_orig_regcomp));
    }
    if (void* libdl = dlopen("libdl.so", RTLD_NOLOAD)) {
        if (void* p = dlsym(libdl, "dlopen")) {
            A64HookFunction(p, reinterpret_cast<void*>(&HookedDlopen), reinterpret_cast<void**>(&g_orig_dlopen));
        }
        if (void* p = dlsym(libdl, "android_dlopen_ext")) {
            A64HookFunction(p, reinterpret_cast<void*>(&HookedAndroidDlopenExt), reinterpret_cast<void**>(&g_orig_android_dlopen_ext));
        }
    }
    PatchAnortIfLoaded();
    LOGI("Installed open/dlopen/anort hooks");
}

JavaVM* g_jvm = nullptr;

void* HiddenApiThread(void* arg) {
    auto* result = reinterpret_cast<jboolean*>(arg);
    *result = JNI_FALSE;
    if (!g_jvm) return nullptr;

    JNIEnv* env = nullptr;
    if (g_jvm->AttachCurrentThread(&env, nullptr) != JNI_OK || !env) {
        return nullptr;
    }

    jclass vm_runtime_cls = env->FindClass("dalvik/system/VMRuntime");
    if (env->ExceptionCheck()) env->ExceptionClear();
    if (vm_runtime_cls) {
        jmethodID get_runtime = env->GetStaticMethodID(
            vm_runtime_cls, "getRuntime", "()Ldalvik/system/VMRuntime;");
        if (env->ExceptionCheck()) env->ExceptionClear();

        jmethodID set_exemptions = env->GetMethodID(
            vm_runtime_cls, "setHiddenApiExemptions", "([Ljava/lang/String;)V");
        if (env->ExceptionCheck()) env->ExceptionClear();

        if (get_runtime && set_exemptions) {
            jobject runtime = env->CallStaticObjectMethod(vm_runtime_cls, get_runtime);
            if (runtime) {
                jclass str_cls = env->FindClass("java/lang/String");
                jobjectArray arr = env->NewObjectArray(1, str_cls, env->NewStringUTF("L"));
                env->CallVoidMethod(runtime, set_exemptions, arr);
                if (!env->ExceptionCheck()) {
                    *result = JNI_TRUE;
                } else {
                    env->ExceptionClear();
                }
                env->DeleteLocalRef(arr);
                env->DeleteLocalRef(str_cls);
                env->DeleteLocalRef(runtime);
            }
        }
        env->DeleteLocalRef(vm_runtime_cls);
    }

    g_jvm->DetachCurrentThread();
    return nullptr;
}

void* InitThread(void*) {
    LOGI("InitThread started, waiting for libil2cpp.so...");
    // Wait until libil2cpp.so (unpacked from libResources.so) and global-metadata.dat are loaded
    while (!vortex::il2cpp::Resolver::Initialize("libil2cpp.so", "com.garena.game.kgvn")) {
        sleep(1);
    }
    LOGI("Resolver initialized! Initializing OverlayMenu & Hooks...");
    vortex::ui::OverlayMenu::Initialize();
    vortex::hooks::InstallAllHooks();
    LOGI("VortexCore ready.");
    return nullptr;
}

} // namespace

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm, void*) {
    g_jvm = vm;
    LOGI("JNI_OnLoad called");
    InstallOpenHook();
    pthread_t tid;
    pthread_create(&tid, nullptr, InitThread, nullptr);
    pthread_detach(tid);
    return JNI_VERSION_1_6;
}

extern "C" JNIEXPORT jboolean JNICALL
Java_com_vortex_mod_SignatureBypass_nativeEnableHiddenApi(JNIEnv*, jclass) {
    jboolean ok = JNI_FALSE;
    pthread_t tid;
    if (pthread_create(&tid, nullptr, HiddenApiThread, &ok) == 0) {
        pthread_join(tid, nullptr);
    }
    LOGI("nativeEnableHiddenApi -> %s", ok ? "OK" : "FAILED");
    return ok;
}

extern "C" JNIEXPORT void JNICALL
Java_com_vortex_mod_LoaderInit_nativeSetFeature(JNIEnv*, jclass, jint feature_id, jboolean enabled) {
    auto& s = vortex::hooks::State();
    switch (feature_id) {
        case 1: s.map_visibility = enabled; break;
        case 2: s.cooldown_hud = enabled; break;
        case 3: s.aim_assist = enabled; break;
        case 4: s.auto_execute = enabled; break;
        case 5: s.auto_arctic_orb = enabled; break;
        case 6: s.auto_punish = enabled; break;
        case 7: s.unlock_skins = enabled; break;
        default: break;
    }
}

extern "C" JNIEXPORT void JNICALL
Java_com_vortex_mod_LoaderInit_nativeSetCameraDistance(JNIEnv*, jclass, jfloat distance) {
    vortex::hooks::State().camera_distance_offset = distance;
}

extern "C" JNIEXPORT void JNICALL
Java_com_vortex_mod_LoaderInit_nativeToggleMenu(JNIEnv*, jclass) {
    vortex::ui::OverlayMenu::ToggleVisible();
}
