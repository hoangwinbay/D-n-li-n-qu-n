#pragma once

#include <cstdint>
#include <string>

namespace vortex::hooks {

struct FeatureState {
    bool map_visibility = false;
    bool cooldown_hud = false;
    float camera_distance_offset = 0.0f;
    bool aim_assist = false;
    bool auto_execute = false;
    bool auto_arctic_orb = false;
    bool auto_punish = false;

    bool unlock_skins = false;
    int selected_button_skin = 0;
    int selected_kill_effect = 0;
    bool show_match_history = false;

    std::string spoofed_name;
    int language_idx = 0; // 0 = VI, 1 = EN
};

FeatureState& State();
bool InstallAllHooks();
void RemoveAllHooks();

} // namespace vortex::hooks
