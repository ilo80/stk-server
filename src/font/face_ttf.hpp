//
//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2016 SuperTuxKart-Team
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

#ifndef HEADER_FACE_TTF_HPP
#define HEADER_FACE_TTF_HPP

#include "utils/no_copy.hpp"

#include <cassert>
#include <map>
#include <string>
#include <utility>
#include <vector>

/** Glyph metrics for each glyph loaded. */
struct FontArea
{
    FontArea() : advance_x(0), bearing_x(0), offset_y(0), offset_y_bt(0),
                 spriteno(0) {}
    /** Advance width for horizontal layout. */
    int advance_x;
    /** Left side bearing for horizontal layout. */
    int bearing_x;
    /** Top side bearing for horizontal layout. */
    int offset_y;
    /** Top side bearing for horizontal layout used in billboard text. */
    int offset_y_bt;
    /** Index number in sprite bank of \ref FontWithFace. */
    int spriteno;
};

/** This class will load a list of TTF files from \ref FontManager, and save
 *  them inside \ref m_ft_faces for \ref FontWithFace to load glyph.
 *  \ingroup font
 */
class FaceTTF : public NoCopy
{
public:
    LEAK_CHECK()
    // ------------------------------------------------------------------------
    FaceTTF() {}
    // ------------------------------------------------------------------------
    ~FaceTTF() {}
    // ------------------------------------------------------------------------
    void reset()
    {
    }

};   // FaceTTF

#endif
/* EOF */
