# Modify this file to change the last-modified date when you add/remove a file.
# This will then trigger a new cmake run automatically. 
file(GLOB_RECURSE STK_HEADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.hpp")
file(GLOB_RECURSE STK_SOURCES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.cpp")
file(GLOB_RECURSE STK_SHADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "data/shaders/*")
file(GLOB_RECURSE STK_RESOURCES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "${PROJECT_BINARY_DIR}/tmp/*.rc")

if(SERVER_ONLY)
    # The dedicated runtime keeps the state coordinator used by networking,
    # but it does not build menu, dialog, race-overlay, or referee rendering
    # implementations.
    list(FILTER STK_SOURCES EXCLUDE REGEX "^src/states_screens/.+\\.cpp$")
    list(FILTER STK_SOURCES EXCLUDE REGEX "^src/guiengine/.+\\.cpp$")
    list(FILTER STK_SOURCES EXCLUDE REGEX "^src/input/.+\\.cpp$")
    list(REMOVE_ITEM STK_SOURCES
        src/modes/demo_world.cpp
        src/modes/profile_world.cpp
        src/modes/cutscene_world.cpp
        src/modes/overworld.cpp
        src/modes/tutorial_utils.cpp
        src/modes/tutorial_world.cpp)
    list(APPEND STK_SOURCES
        src/guiengine/server_abstract_state_manager.cpp
        src/guiengine/server_engine.cpp
        src/guiengine/server_message_queue.cpp
        src/states_screens/state_manager.cpp)
endif()
