#include "overlay_menu.hpp"
#include "../hooks/game_hooks.hpp"
#include "And64InlineHook.hpp"
#include "imgui.h"
#include "imgui_impl_android.h"
#include "imgui_impl_opengl3.h"

#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <dlfcn.h>

namespace vortex::ui {

namespace {
bool g_visible = false;
bool g_imgui_ready = false;
int g_active_tab = 0;

using FnEglSwapBuffers = EGLBoolean (*)(EGLDisplay, EGLSurface);
FnEglSwapBuffers g_orig_egl_swap = nullptr;

EGLBoolean HookedEglSwapBuffers(EGLDisplay dpy, EGLSurface surface) {
#ifndef VORTEX_LITE_NO_MENU
    if (!g_imgui_ready) {
        EGLint w = 0, h = 0;
        eglQuerySurface(dpy, surface, EGL_WIDTH, &w);
        eglQuerySurface(dpy, surface, EGL_HEIGHT, &h);
        if (w > 0 && h > 0) {
            IMGUI_CHECKVERSION();
            ImGui::CreateContext();
            ImGuiIO& io = ImGui::GetIO();
            io.DisplaySize = ImVec2(static_cast<float>(w), static_cast<float>(h));
            ImGui::StyleColorsDark();
            ImGui_ImplOpenGL3_Init("#version 300 es");
            g_imgui_ready = true;
        }
    }

    if (g_imgui_ready && g_visible) {
        ImGui_ImplOpenGL3_NewFrame();
        ImGui::NewFrame();
        OverlayMenu::RenderFrame();
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
    }
#endif
    return g_orig_egl_swap(dpy, surface);
}

} // namespace

void OverlayMenu::Initialize() {
#ifdef VORTEX_LITE_NO_MENU
    g_visible = false;
#else
    void* sym = dlsym(RTLD_DEFAULT, "eglSwapBuffers");
    if (!sym) {
        void* egl = dlopen("libEGL.so", RTLD_NOLOAD);
        if (egl) sym = dlsym(egl, "eglSwapBuffers");
    }
    if (sym) {
        A64HookFunction(sym, reinterpret_cast<void*>(&HookedEglSwapBuffers),
                        reinterpret_cast<void**>(&g_orig_egl_swap));
    }
#endif
}

void OverlayMenu::ToggleVisible() {
#ifndef VORTEX_LITE_NO_MENU
    g_visible = !g_visible;
#endif
}

bool OverlayMenu::IsVisible() { return g_visible; }

void OverlayMenu::RenderFrame() {
#ifdef VORTEX_LITE_NO_MENU
    return;
#else
    if (!g_visible) return;

    auto& s = hooks::State();
    ImGui::SetNextWindowSize(ImVec2(480, 340), ImGuiCond_FirstUseEver);
    if (ImGui::Begin("Du An Lien Quan Overlay", &g_visible)) {
        if (ImGui::BeginTabBar("VortexTabs")) {
            if (ImGui::BeginTabItem("Combat & Map")) {
                ImGui::Checkbox("Map Visibility", &s.map_visibility);
                ImGui::Checkbox("Cooldown & Ulti HUD", &s.cooldown_hud);
                ImGui::SliderFloat("Camera Distance", &s.camera_distance_offset, 0.0f, 15.0f);
                ImGui::Checkbox("Skill Aim Assist (High Risk)", &s.aim_assist);
                ImGui::Checkbox("Auto Execute", &s.auto_execute);
                ImGui::Checkbox("Auto Arctic Orb", &s.auto_arctic_orb);
                ImGui::Checkbox("Auto Punish", &s.auto_punish);
                ImGui::EndTabItem();
            }
            if (ImGui::BeginTabItem("Visuals & Skins")) {
                ImGui::Checkbox("Client Skin Override", &s.unlock_skins);
                ImGui::Checkbox("Show Match History", &s.show_match_history);
                ImGui::EndTabItem();
            }
            if (ImGui::BeginTabItem("System")) {
                const char* langs[] = {"Tieng Viet", "English"};
                ImGui::Combo("Language", &s.language_idx, langs, 2);
                ImGui::EndTabItem();
            }
            ImGui::EndTabBar();
        }
    }
    ImGui::End();
    (void)g_active_tab;
#endif
}

} // namespace vortex::ui
