//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2026 STK Server contributors
//
//  This program is free software; you can redistribute it and/or
//  modify it under the terms of the GNU General Public License
//  as published by the Free Software Foundation; either version 3
//  of the License, or (at your option) any later version.

#include "guiengine/abstract_state_manager.hpp"

namespace GUIEngine
{
AbstractStateManager::AbstractStateManager()
{
    m_game_mode.store(MENU);
}

void AbstractStateManager::enterGameState()
{
    m_menu_stack.clear();
    setGameState(GAME);
}

GameState AbstractStateManager::getGameState()
{
    return m_game_mode.load();
}

void AbstractStateManager::setGameState(GameState state)
{
    if (m_game_mode.load() == state)
        return;
    m_game_mode.store(state);
    onGameStateChange(state);
}

void AbstractStateManager::pushMenu(Screen*) {}
void AbstractStateManager::pushScreen(Screen*) {}
void AbstractStateManager::replaceTopMostScreen(Screen*, GameState) {}
void AbstractStateManager::reshowTopMostMenu() {}
void AbstractStateManager::popMenu() {}

void AbstractStateManager::resetAndGoToScreen(Screen*)
{
    m_menu_stack.clear();
    setGameState(MENU);
}

void AbstractStateManager::resetAndSetStack(Screen**)
{
    m_menu_stack.clear();
    setGameState(MENU);
}
}
