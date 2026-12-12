#pragma once

namespace vortex::ui {

class OverlayMenu {
public:
    static void Initialize();
    static void ToggleVisible();
    static bool IsVisible();
    static void RenderFrame();
};

} // namespace vortex::ui
