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

#include "graphics/sp/sp_mesh_buffer.hpp"
#include "graphics/sp/sp_texture.hpp"
#include "graphics/central_settings.hpp"
#include "graphics/graphics_restrictions.hpp"
#include "graphics/material.hpp"
#include "graphics/sp/sp_shader.hpp"
#include "graphics/sp/sp_shader_manager.hpp"
#include "graphics/sp/sp_texture_manager.hpp"
#include "race/race_manager.hpp"
#include "mini_glm.hpp"
#include "utils/string_utils.hpp"

#include <set>

namespace SP
{
// ----------------------------------------------------------------------------
SPMeshBuffer::~SPMeshBuffer()
{
}   // ~SPMeshBuffer

// ----------------------------------------------------------------------------
void SPMeshBuffer::initDrawMaterial()
{
}   // initDrawMaterial

// ----------------------------------------------------------------------------
bool SPMeshBuffer::initTexture()
{
    return true;
}   // initTexture

// ----------------------------------------------------------------------------
void SPMeshBuffer::uploadGLMesh()
{
    if (m_uploaded_gl)
    {
        return;
    }
    m_uploaded_gl = true;
}   // uploadGLMesh

// ----------------------------------------------------------------------------
void SPMeshBuffer::recreateVAO(unsigned i)
{
}   // uploadGLMesh

// ----------------------------------------------------------------------------
void SPMeshBuffer::uploadInstanceData()
{
    m_uploaded_instance = true;
}   // uploadInstanceData

// ----------------------------------------------------------------------------
void SPMeshBuffer::enableTextureMatrix(unsigned mat_id)
{
}   // enableTextureMatrix

// ----------------------------------------------------------------------------
void SPMeshBuffer::reloadTextureCompare()
{
    assert(!m_textures.empty());
    m_tex_cmp.clear();
    for (unsigned i = 0; i < m_stk_material.size(); i++)
    {
        const std::string name =
            m_textures[i][0]->getPath() + m_textures[i][1]->getPath();
        m_tex_cmp[name] = i;
    }
}   // reloadTextureCompare

// ----------------------------------------------------------------------------
void SPMeshBuffer::setSTKMaterial(Material* m)
{
    m_stk_material[0] = std::make_tuple(0u, getIndexCount(), m);
    const std::string shader_name =
        std::get<2>(m_stk_material[0])->getShaderName();
    const std::string skinned_shader_name =
        std::get<2>(m_stk_material[0])->getShaderName() + "_skinned";

    m_shaders[0] = SPShaderManager::get()->getSPShader(shader_name);
    if (!m_shaders[0])
    {
        Log::warn("SPMeshBuffer", "%s shader is missing, fallback to solid",
            shader_name.c_str());
        m_shaders[0] = SPShaderManager::get()->getSPShader("solid");
    }

    m_shaders[1] = SPShaderManager::get()->getSPShader(skinned_shader_name);
    if (!m_shaders[1])
        m_shaders[1] = SPShaderManager::get()->getSPShader("solid_skinned");
}   // setSTKMaterial

}
