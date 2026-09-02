//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2026 STK Server contributors
//
//  This program is free software; you can redistribute it and/or
//  modify it under the terms of the GNU General Public License
//  as published by the Free Software Foundation; either version 3
//  of the License, or (at your option) any later version.

#include "guiengine/engine.hpp"
#include "guiengine/widget.hpp"

namespace GUIEngine
{
namespace Private
{
    irr::gui::IGUIEnvironment* g_env = nullptr;
    Skin* g_skin = nullptr;
    irr::gui::ScalableFont* g_small_font = nullptr;
    irr::gui::ScalableFont* g_font = nullptr;
    irr::gui::ScalableFont* g_outline_font = nullptr;
    irr::gui::ScalableFont* g_large_font = nullptr;
    irr::gui::ScalableFont* g_title_font = nullptr;
    irr::gui::ScalableFont* g_small_title_font = nullptr;
    irr::gui::ScalableFont* g_tiny_title_font = nullptr;
    irr::gui::ScalableFont* g_digit_font = nullptr;
    irr::IrrlichtDevice* g_device = nullptr;
    irr::video::IVideoDriver* g_driver = nullptr;
    Screen* g_current_screen = nullptr;
    AbstractStateManager* g_state_manager = nullptr;
    Widget* g_focus_for_player[MAX_PLAYER_COUNT] = {};
}

PtrVector<Widget, REF> needsUpdate;

Widget* getFocusForPlayer(const unsigned int) { return nullptr; }
void focusNothingForPlayer(const unsigned int) {}
bool isFocusedForPlayer(const Widget*, const unsigned int) { return false; }

void init(irr::IrrlichtDevice*, irr::video::IVideoDriver*,
          AbstractStateManager*, bool) {}
void cleanUp() {}
void deallocate() {}
void resetGlobalVariables() {}
void clearScreenCache() {}
Screen* getScreenNamed(const char*) { return nullptr; }
int getTitleFontHeight() { return 0; }
int getFontHeight() { return 0; }
int getSmallFontHeight() { return 0; }
float getLatestDt() { return 0.0f; }
void showMessage(const irr::core::stringw&, const float) {}
void addScreenToList(Screen*) {}
void removeScreen(Screen*) {}
void switchToScreen(Screen*) {}
void clear() {}
void update(float) {}
void cleanForGame() {}
void reshowCurrentScreen() {}
void render(float, bool) {}
void clearLoadingTips() {}
void renderLoading(bool, bool, bool) {}
void flushRenderLoading(bool) {}
void reserveLoadingIcons(int) {}
void addLoadingIcon(irr::video::ITexture*) {}
Widget* getWidget(const char*) { return nullptr; }
Widget* getWidget(const int) { return nullptr; }
void reloadSkin() {}
void reloadForNewSize() {}
void addGUIFunctionBeforeRendering(std::function<void()> func) { func(); }
}
