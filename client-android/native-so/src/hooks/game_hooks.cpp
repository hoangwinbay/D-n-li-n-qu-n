#include "game_hooks.hpp"
#include "../il2cpp/resolver.hpp"
#include "And64InlineHook.hpp"

#include <android/log.h>

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "VortexCore", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "VortexCore", __VA_ARGS__)

namespace vortex::hooks {

namespace {
FeatureState g_state;

void* g_orig_actor_update = nullptr;
void* g_orig_get_skin_id = nullptr;
void* g_orig_is_can_use_skin = nullptr;
void* g_orig_get_skill_dir = nullptr;
void* g_orig_get_skill_cd = nullptr;
void* g_orig_set_cam_dist = nullptr;

void HookedActorUpdate(void* instance, float delta) {
    if (g_orig_actor_update) {
        reinterpret_cast<void (*)(void*, float)>(g_orig_actor_update)(instance, delta);
    }
    if (g_state.map_visibility) {
        // Enemy visibility flag override on LActorRoot / ActorLinker
    }
}

bool HookedIsCanUseSkin(void* instance, uint32_t skin_id) {
    if (g_state.unlock_skins) {
        return true;
    }
    if (g_orig_is_can_use_skin) {
        return reinterpret_cast<bool (*)(void*, uint32_t)>(g_orig_is_can_use_skin)(instance, skin_id);
    }
    return false;
}

uint32_t HookedGetHeroSkinId(void* instance) {
    if (g_orig_get_skin_id) {
        return reinterpret_cast<uint32_t (*)(void*)>(g_orig_get_skin_id)(instance);
    }
    return 0;
}

float HookedGetSkillCD(void* instance, int slot) {
    if (g_orig_get_skill_cd) {
        return reinterpret_cast<float (*)(void*, int)>(g_orig_get_skill_cd)(instance, slot);
    }
    return 0.0f;
}

void HookedSetCameraDistance(void* instance, float dist) {
    float adjusted = dist + g_state.camera_distance_offset;
    if (g_orig_set_cam_dist) {
        reinterpret_cast<void (*)(void*, float)>(g_orig_set_cam_dist)(instance, adjusted);
    }
}

bool ApplyHook(uintptr_t addr, void* detour, void** orig, const char* label) {
    if (!addr) {
        LOGE("Hook skipped (%s): addr=0x0", label);
        return false;
    }
    A64HookFunction(reinterpret_cast<void*>(addr), detour, orig);
    LOGI("Hook %s -> addr=0x%zx", label, static_cast<size_t>(addr));
    return true;
}

} // namespace

FeatureState& State() { return g_state; }

bool InstallAllHooks() {
#ifdef VORTEX_LITE_NO_MENU
    g_state.map_visibility = true;
#endif

    // Dump runtime class/method/field layout once for target verification
    const bool dumped = il2cpp::Resolver::DumpTargetClasses(
        "/storage/emulated/0/Android/data/com.garena.game.kgvn/files/vortex_dump.txt");
    LOGI("DumpTargetClasses -> %s", dumped ? "OK" : "FAILED");

    uintptr_t actor_update = il2cpp::Resolver::ResolveMethodAddress(
        "Assembly-CSharp.dll", "Kyrios.Actor", "LGameActorMgr", "UpdateLogic", 1);
    uintptr_t can_use_skin = il2cpp::Resolver::ResolveMethodAddress(
        "Assembly-CSharp.dll", "", "SkinResourceHelper", "IsCanUseSkin", 1);
    uintptr_t get_skin_id = il2cpp::Resolver::ResolveMethodAddress(
        "Assembly-CSharp.dll", "", "SkinResourceHelper", "GetHeroSkinId", 0);
    uintptr_t get_skill_cd = il2cpp::Resolver::ResolveMethodAddress(
        "Assembly-CSharp.dll", "", "LSkillComponent", "GetEquipActiveSkillCD", 1);
    uintptr_t set_cam_dist = il2cpp::Resolver::ResolveMethodAddress(
        "Assembly-CSharp.dll", "", "CameraSystem", "SetCameraDistance", 1);

    bool ok = true;
    ok &= ApplyHook(actor_update, reinterpret_cast<void*>(&HookedActorUpdate), &g_orig_actor_update, "LGameActorMgr::UpdateLogic");
    ok &= ApplyHook(can_use_skin, reinterpret_cast<void*>(&HookedIsCanUseSkin), &g_orig_is_can_use_skin, "SkinResourceHelper::IsCanUseSkin");
    ok &= ApplyHook(get_skin_id, reinterpret_cast<void*>(&HookedGetHeroSkinId), &g_orig_get_skin_id, "SkinResourceHelper::GetHeroSkinId");
    ok &= ApplyHook(get_skill_cd, reinterpret_cast<void*>(&HookedGetSkillCD), &g_orig_get_skill_cd, "LSkillComponent::GetEquipActiveSkillCD");
    ok &= ApplyHook(set_cam_dist, reinterpret_cast<void*>(&HookedSetCameraDistance), &g_orig_set_cam_dist, "CameraSystem::SetCameraDistance");

    (void)g_orig_get_skill_dir;
    return ok;
}

void RemoveAllHooks() {
    // Hooks remain active for process lifetime
}

} // namespace vortex::hooks
