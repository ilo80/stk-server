//
//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2018 SuperTuxKart-Team
//
//  This program is free software; you can redistribute it and/or
//  modify it under the terms of the GNU General Public License
//  as published by the Free Software Foundation; either version 3
//  of the License, or (at your option) any later version.
//
//  This program is distributed in the hope that it will be useful,
//  but WITHOUT ANY WARRANTY; without even the implied warranty of
//  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
//  GNU General Public License for more details.
//
//  You should have received a copy of the GNU General Public License
//  along with this program; if not, write to the Free Software
//  Foundation, Inc., 59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.

#include "network/smooth_network_body.hpp"
#include "config/stk_config.hpp"

#include <algorithm>

// ----------------------------------------------------------------------------
SmoothNetworkBody::SmoothNetworkBody(bool enable)
{
    reset();
    m_enabled = enable;
    m_smooth_rotation = true;
    m_adjust_vertical_offset = true;
    m_min_adjust_length = stk_config->m_snb_min_adjust_length;
    m_max_adjust_length = stk_config->m_snb_max_adjust_length;
    m_min_adjust_speed = stk_config->m_snb_min_adjust_speed;
    m_max_adjust_time = stk_config->m_snb_max_adjust_time;
    m_adjust_length_threshold = stk_config->m_snb_adjust_length_threshold;
}   // SmoothNetworkBody

// ----------------------------------------------------------------------------
void SmoothNetworkBody::prepareSmoothing(const btTransform& current_transform,
                                         const Vec3& current_velocity)
{
}   // prepareSmoothing

// ----------------------------------------------------------------------------
/** Adds a new error between graphical and physical position/rotation. Called
 * in case of a rewind to allow to for smoothing the visuals in case of
 * incorrect client prediction.
 */
void SmoothNetworkBody::checkSmoothing(const btTransform& current_transform,
                                       const Vec3& current_velocity)
{
}   // checkSmoothing

// ------------------------------------------------------------------------
void SmoothNetworkBody::updateSmoothedGraphics(
    const btTransform& current_transform, const Vec3& current_velocity,
    float dt)
{
}   // updateSmoothedGraphics
