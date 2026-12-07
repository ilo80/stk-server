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

#ifndef HEADER_SP_DYNAMIC_DRAW_CALL_HPP
#define HEADER_SP_DYNAMIC_DRAW_CALL_HPP

#include "graphics/sp/sp_mesh_buffer.hpp"

#include <IMeshBuffer.h>
#include <ISceneNode.h>

#include <array>
#include <cassert>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

using namespace irr;

class Material;

namespace SP
{
class SPShader;

class SPDynamicDrawCall : public SPMeshBuffer
{
private:
    core::matrix4 m_trans;

    scene::ISceneNode* m_parent = NULL;

    core::vector2df m_texture_trans;

    scene::E_PRIMITIVE_TYPE m_primitive_type;

    unsigned m_gl_vbo_size = 4;

    int m_update_offset = 0;

    bool m_visible = true;

    bool m_update_trans = false;

    bool m_removing = false;

    // ------------------------------------------------------------------------
    bool initTextureDyDc();

public:
    SPDynamicDrawCall(scene::E_PRIMITIVE_TYPE pt,
                      std::shared_ptr<SPShader> shader, Material* m);
    // ------------------------------------------------------------------------
    ~SPDynamicDrawCall() {}
    // ------------------------------------------------------------------------
    virtual void draw(DrawCallType dct = DCT_NORMAL,
                      int material_id = -1) const
    {
    }
    // ------------------------------------------------------------------------
    virtual void uploadInstanceData()
    {
    }
    // ------------------------------------------------------------------------
    virtual void uploadGLMesh() {}
    // ------------------------------------------------------------------------
    virtual void enableTextureMatrix(unsigned mat_id) {}
    // ------------------------------------------------------------------------
    std::vector<video::S3DVertexSkinnedMesh>& getVerticesVector()
                                                         { return m_vertices; }
    // ------------------------------------------------------------------------
    core::vector2df& getTextureTrans()
    {
        m_update_trans = true;
        return m_texture_trans;
    }
    // ------------------------------------------------------------------------
    void setUpdateOffset(int offset)
    {
        // Avoid skipping of vertex buffer update if this function is called
        // more than once per frame
        if (m_update_offset != -1 && offset > m_update_offset)
            return;
        m_update_offset = offset;
    }
    // ------------------------------------------------------------------------
    bool isVisible() const                                { return m_visible; }
    // ------------------------------------------------------------------------
    void setVisible(bool val)                              { m_visible = val; }
    // ------------------------------------------------------------------------
    core::matrix4 getAbsoluteTransformation() const
    {
        core::matrix4 trans = m_trans;
        if (m_parent != NULL)
        {
            trans = m_parent->getAbsoluteTransformation() * trans;
        }
        return trans;
    }
    // ------------------------------------------------------------------------
    void removeFromSP()                                  { m_removing = true; }
    // ------------------------------------------------------------------------
    bool isRemoving() const                              { return m_removing; }
    // ------------------------------------------------------------------------
    bool notReadyFromDrawing() const          { return m_vertices.size() < 3; }
    // ------------------------------------------------------------------------
    void setTransformation(const core::matrix4& mat)
    {
        m_trans = mat;
        m_update_trans = true;
    }
    // ------------------------------------------------------------------------
    void setPosition(const core::vector3df pos)
    {
        m_trans.setTranslation(pos);
        m_update_trans = true;
    }
    // ------------------------------------------------------------------------
    void setRotationRadians(const core::vector3df rot)
    {
        m_trans.setRotationRadians(rot);
        m_update_trans = true;
    }
    // ------------------------------------------------------------------------
    void setRotationDegrees(const core::vector3df rot)
    {
        m_trans.setRotationDegrees(rot);
        m_update_trans = true;
    }
    // ------------------------------------------------------------------------
    void setScale(const core::vector3df scale)
    {
        m_trans.setScale(scale);
        m_update_trans = true;
    }
    // ------------------------------------------------------------------------
    void setParent(scene::ISceneNode* parent)            { m_parent = parent; }

};

}

#endif
