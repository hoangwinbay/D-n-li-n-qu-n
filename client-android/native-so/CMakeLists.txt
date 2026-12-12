cmake_minimum_required(VERSION 3.22.1)
project(vortexcore LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

option(VORTEX_LITE_NO_MENU "Build lite version without ImGui menu" OFF)

set(IMGUI_DIR ${CMAKE_CURRENT_SOURCE_DIR}/third_party/imgui)
set(HOOK_DIR ${CMAKE_CURRENT_SOURCE_DIR}/third_party/And64InlineHook)

add_library(vortexcore SHARED
    src/main.cpp
    src/il2cpp/resolver.cpp
    src/hooks/game_hooks.cpp
    src/ui/overlay_menu.cpp
    ${HOOK_DIR}/And64InlineHook.cpp
    ${IMGUI_DIR}/imgui.cpp
    ${IMGUI_DIR}/imgui_draw.cpp
    ${IMGUI_DIR}/imgui_tables.cpp
    ${IMGUI_DIR}/imgui_widgets.cpp
    ${IMGUI_DIR}/backends/imgui_impl_opengl3.cpp
    ${IMGUI_DIR}/backends/imgui_impl_android.cpp
)

if(VORTEX_LITE_NO_MENU)
    target_compile_definitions(vortexcore PRIVATE VORTEX_LITE_NO_MENU=1)
endif()

target_include_directories(vortexcore PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${HOOK_DIR}
    ${IMGUI_DIR}
    ${IMGUI_DIR}/backends
)

find_library(log-lib log)
find_library(android-lib android)
find_library(egl-lib EGL)
find_library(gles3-lib GLESv3)

target_link_libraries(vortexcore
    ${log-lib}
    ${android-lib}
    ${egl-lib}
    ${gles3-lib}
)
