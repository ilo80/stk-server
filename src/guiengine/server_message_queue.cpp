//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2026 STK Server contributors
//
//  This program is free software; you can redistribute it and/or
//  modify it under the terms of the GNU General Public License
//  as published by the Free Software Foundation; either version 3
//  of the License, or (at your option) any later version.

#include "guiengine/message_queue.hpp"

namespace MessageQueue
{
void add(MessageType, const core::stringw&) {}
void addStatic(MessageType, const core::stringw&) {}
void showProgressBar(int, const core::stringw&) {}
void updatePosition() {}
void update(float) {}
void discardStatic() {}
void resetGlobalVariables() {}
}
