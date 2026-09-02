# Modify this file to change the last-modified date when you add/remove a file.
# This will then trigger a new cmake run automatically. 
file(GLOB_RECURSE STK_HEADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.hpp")
file(GLOB_RECURSE STK_SOURCES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.cpp")
file(GLOB_RECURSE STK_SHADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "data/shaders/*")
file(GLOB_RECURSE STK_RESOURCES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "${PROJECT_BINARY_DIR}/tmp/*.rc")

# These translation units are entirely disabled by SERVER_ONLY (or by options
# that SERVER_ONLY forces off). Keeping them in the target wastes compilation
# time and obscures the actual dedicated-server dependency graph.
if(SERVER_ONLY)
    set(STK_SERVER_DISABLED_SOURCES
        src/addons/addons_manager.cpp
        src/addons/news_manager.cpp
        src/audio/music_ogg.cpp
        src/audio/sfx_openal.cpp
        src/font/font_drawer.cpp
        src/graphics/2dutils.cpp
        src/graphics/central_settings.cpp
        src/graphics/cpu_particle_manager.cpp
        src/graphics/draw_calls.cpp
        src/graphics/fixed_pipeline_renderer.cpp
        src/graphics/frame_buffer_layer.cpp
        src/graphics/glwrap.cpp
        src/graphics/lighting_passes.cpp
        src/graphics/particle_emitter.cpp
        src/graphics/post_processing.cpp
        src/graphics/render_target.cpp
        src/graphics/rtts.cpp
        src/graphics/shader.cpp
        src/graphics/shader_based_renderer.cpp
        src/graphics/shader_files_manager.cpp
        src/graphics/shaders.cpp
        src/graphics/shadow_matrices.cpp
        src/graphics/shared_gpu_objects.cpp
        src/graphics/show_curve.cpp
        src/graphics/skybox.cpp
        src/graphics/sp/sp_base.cpp
        src/graphics/sp/sp_texture_manager.cpp
        src/graphics/spherical_harmonics.cpp
        src/graphics/stk_particle.cpp
        src/graphics/stk_text_billboard.cpp
        src/graphics/text_billboard_drawer.cpp
        src/graphics/texture_shader.cpp
        src/input/sdl_controller.cpp
        src/input/wiimote.cpp
        src/input/wiimote_manager.cpp
        src/states_screens/dialogs/add_device_dialog.cpp
        src/states_screens/dialogs/addons_pack.cpp
        src/states_screens/dialogs/press_a_key_dialog.cpp
        src/states_screens/options/options_common.cpp
        src/states_screens/options/options_screen_audio.cpp
        src/states_screens/options/options_screen_device.cpp
        src/states_screens/options/options_screen_display.cpp
        src/states_screens/options/options_screen_general.cpp
        src/states_screens/options/options_screen_input.cpp
        src/states_screens/options/options_screen_language.cpp
        src/states_screens/options/options_screen_ui.cpp
        src/states_screens/options/options_screen_video.cpp
        src/states_screens/options/user_screen.cpp
        src/states_screens/race_result_gui.cpp
        src/tips/tips_manager.cpp
    )
    list(REMOVE_ITEM STK_SOURCES ${STK_SERVER_DISABLED_SOURCES})
endif()
