//
//  SuperTuxKart - a fun racing game with go-kart
//  Copyright (C) 2006-2015 SuperTuxKart-Team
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

#include "tracks/track_manager.hpp"

#include "config/stk_config.hpp"
#include "graphics/irr_driver.hpp"
#include "io/file_manager.hpp"
#include "tracks/track.hpp"

#include <algorithm>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <stdio.h>

#include <IFileSystem.h>
#include <ITexture.h>
#include <IVideoDriver.h>

TrackManager* track_manager = 0;
std::vector<std::string>  TrackManager::m_track_search_path;

/** Constructor (currently empty). The real work happens in loadTrackList.
 */
TrackManager::TrackManager()
{
    m_current_favorite_status = NULL;
}   // TrackManager

//-----------------------------------------------------------------------------
/** Delete all tracks.
 */
TrackManager::~TrackManager()
{
    for(Tracks::iterator i = m_tracks.begin(); i != m_tracks.end(); ++i)
        delete *i;
}   // ~TrackManager

//-----------------------------------------------------------------------------
void TrackManager::removeTrackSearchDirs()
{
    m_track_search_path.clear();
}   // removeTrackSearchDirs

//-----------------------------------------------------------------------------
/** Adds a directory from which tracks are loaded. The track manager checks if
 *  either this directory itself contains a track, and if any subdirectory
 *  contains a track.
 *  \param dir The directory to add.
 */
void TrackManager::addTrackSearchDir(const std::string &dir)
{
    m_track_search_path.push_back(dir);
}   // addTrackDir

//-----------------------------------------------------------------------------
/** Get TrackData by the track identifier.
 *  \param ident Identifier = basename of the directory the track is in.
 *  \return      The corresponding track object, or NULL if not found
 */
Track* TrackManager::getTrack(const std::string& ident) const
{
    for(Tracks::const_iterator i = m_tracks.begin(); i != m_tracks.end(); ++i)
    {
        if ((*i)->getIdent() == ident)
            return *i;
    }

    return NULL;

}   // getTrack

//-----------------------------------------------------------------------------

//-----------------------------------------------------------------------------
/** Returns a list with all track identifiert.
 */
std::vector<std::string> TrackManager::getAllTrackIdentifiers()
{
    std::vector<std::string> all;
    for(Tracks::const_iterator i = m_tracks.begin(); i != m_tracks.end(); ++i)
    {
        all.push_back((*i)->getIdent());
    }
    return all;
}   // getAllTrackNames

//-----------------------------------------------------------------------------
/** Loads all tracks from the track directory (data/track).
 */
void TrackManager::loadTrackList()
{
    m_all_track_dirs.clear();

    m_track_group_names.clear();
    m_track_groups.clear();
    m_arena_group_names.clear();
    m_soccer_arena_group_names.clear();
    m_arena_groups.clear();
    m_soccer_arena_groups.clear();

    m_track_groups_no_custom.clear();
    m_arena_groups_no_custom.clear();
    m_soccer_arena_groups_no_custom.clear();

    m_track_avail.clear();
    // This function is called when install a new addons, delete previous
    // tracks
    for (Track* track : m_tracks)
        delete track;
    m_tracks.clear();

    for(unsigned int i=0; i<m_track_search_path.size(); i++)
    {
        const std::string &dir = m_track_search_path[i];

        // First test if the directory itself contains a track:
        // ----------------------------------------------------
        if(loadTrack(dir)) continue;  // track found, no more tests

        // Then see if a subdir of this dir contains tracks
        // ------------------------------------------------
        std::set<std::string> dirs;
        file_manager->listFiles(dirs, dir);
        for(std::set<std::string>::iterator subdir = dirs.begin();
            subdir != dirs.end(); subdir++)
        {
            if(*subdir=="." || *subdir=="..") continue;
            loadTrack(dir+*subdir+"/");
        }   // for dir in dirs
    }   // for i <m_track_search_path.size()
    updateScreenshotCache();
    onDemandLoadTrackScreenshots();
}  // loadTrackList

// ----------------------------------------------------------------------------
/** Tries to load a track from a single directory. Returns true if a track was
 *  successfully loaded.
 *  \param dirname Name of the directory to load the track from.
 */
bool TrackManager::loadTrack(const std::string& dirname)
{
    std::string config_file = dirname+"track.xml";
    if(!file_manager->fileExists(config_file))
        return false;

    Track *track;

    try
    {
        track = new Track(config_file);
    }
    catch (std::exception& e)
    {
        Log::error("TrackManager", "Cannot load track <%s> : %s\n",
                dirname.c_str(), e.what());
        return false;
    }

    if (track->getVersion()<stk_config->m_min_track_version ||
        track->getVersion()>stk_config->m_max_track_version)
    {
        Log::warn("TrackManager", "Track '%s' is not supported "
                        "by this binary, ignored. (Track is version %i, this "
                        "executable supports from %i to %i).",
                  track->getIdent().c_str(), track->getVersion(),
                  stk_config->m_min_track_version,
                  stk_config->m_max_track_version);
        delete track;
        return false;
    }
    m_all_track_dirs.push_back(dirname);
    m_tracks.push_back(track);
    m_track_avail.push_back(true);
    updateAllGroups(track);
    return true;
}   // loadTrack

// ----------------------------------------------------------------------------

// ----------------------------------------------------------------------------
/** \brief Updates the groups after a track was read in.
  * \param track Pointer to the new track, whose groups are now analysed.
  */
void TrackManager::updateAllGroups(const Track* track)
{
    if (track->isInternal()) return;

    // Allow a map to be both in battle arena and soccer arena groups
    if(track->isArena())
        updateGroups(BATTLE_ARENA, track);
    if(track->isSoccer())
        updateGroups(SOCCER_ARENA, track);
    // Currently, racing tracks are handled as the default if a track is not
    // a battle or soccer arena.
    if (!track->isArena() && !track->isSoccer())
        updateGroups(RACING_TRACK, track);

}   // updateAllGroups

void TrackManager::updateGroups(TrackGroupType type, const Track* track)
{
    std::string ident = track->getIdent();
    std::vector<std::string> new_groups = track->getGroups();

    Group2Indices &group_2_indices = (type == BATTLE_ARENA) ? m_arena_groups :
                                     (type == SOCCER_ARENA) ? m_soccer_arena_groups :
                                                              m_track_groups;
    
    Group2Indices &group_2_indices_no_custom = (type == BATTLE_ARENA) ? m_arena_groups_no_custom :
                                               (type == SOCCER_ARENA) ? m_soccer_arena_groups_no_custom :
                                                                        m_track_groups_no_custom;

    std::vector<std::string> &group_names = (type == BATTLE_ARENA) ? m_arena_group_names :
                                            (type == SOCCER_ARENA) ? m_soccer_arena_group_names :
                                                                     m_track_group_names;

    const unsigned int groups_amount = (unsigned int)new_groups.size();
    for(unsigned int i=0; i<groups_amount; i++)
    {
        bool group_exists = group_2_indices.find(new_groups[i])
                                                      != group_2_indices.end();
        if(!group_exists)
            group_names.push_back(new_groups[i]);
        group_2_indices[new_groups[i]].push_back((int)m_tracks.size()-1);
        group_2_indices_no_custom[new_groups[i]].push_back((int)m_tracks.size()-1);
    }

    if (m_current_favorite_status)
    {
        for (auto it = m_current_favorite_status->getAllFavorites().begin();
                it != m_current_favorite_status->getAllFavorites().end(); it++)
        { // User-defined groups
            if (it->second.find(ident) != it->second.end())
            {
                bool group_exists = group_2_indices.find(ident)
                                                        != group_2_indices.end();
                if(!group_exists)
                    group_names.push_back(ident);
                group_2_indices[ident].push_back((int)m_tracks.size()-1);
            }
        }
    }
}   // updateGroups

// ----------------------------------------------------------------------------

// ----------------------------------------------------------------------------
void TrackManager::onDemandLoadTrackScreenshots()
{
    if (irr_driver->getVideoDriver()->getDriverType() != video::EDT_VULKAN)
        return;
    for (unsigned i = 0; i < m_tracks.size(); i++)
    {
        if (m_tracks[i]->isInternal())
            continue;
        irr::video::ITexture* screenshot = irr_driver->getTexture(
            m_tracks[i]->getScreenshotFile());
        if (screenshot && screenshot->useOnDemandLoad())
            screenshot->getTextureHandler();
    }
}   // onDemandLoadTrackScreenshots

// ----------------------------------------------------------------------------
void TrackManager::updateScreenshotCache()
{
    for (unsigned i = 0; i < m_tracks.size(); i++)
    {
        // Populate the texture cache with track screenshots
        // (internal tracks like end cutscene don't have screenshots)
        Track* t = m_tracks[i];
        if (t->isInternal() || t->getScreenshotFile().empty())
            continue;
        std::string full_path = file_manager->getFileSystem()
            ->getAbsolutePath(t->getScreenshotFile().c_str()).c_str();
        if (!file_manager->fileExists(full_path))
            continue;
        irr_driver->getTexture(t->getScreenshotFile());
    }
}   // updateScreenshotCache
