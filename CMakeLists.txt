cmake_minimum_required(VERSION 3.20)
project(cutefish-app-store VERSION 0.15.0 LANGUAGES CXX)

include(GNUInstallDirs)
option(APP_STORE_USE_NORD_TOOLKIT "Build AppTorv with the portable Nord Toolkit" OFF)

# Select one toolkit for the application and every native test.
add_library(app-store-toolkit INTERFACE)
set(store_data "${CMAKE_CURRENT_SOURCE_DIR}/data")
if(APP_STORE_USE_NORD_TOOLKIT)
    find_package(NordToolkit CONFIG REQUIRED)
    find_package(SDL3 CONFIG REQUIRED)
    add_library(app-store-linux-appearance STATIC src/linux_appearance.cpp)
    target_compile_features(app-store-linux-appearance PRIVATE cxx_std_20)
    target_link_libraries(app-store-linux-appearance PRIVATE SDL3::SDL3 PUBLIC Nord::Toolkit Nord::ToolkitBase)
    target_link_libraries(app-store-toolkit INTERFACE app-store-linux-appearance)
    target_compile_definitions(app-store-toolkit INTERFACE APP_STORE_USE_NORD_TOOLKIT=1)

    # Keep the installed filenames and application ID so desktop shortcuts,
    # existing profiles and the update source continue to work.
    set(store_data "${CMAKE_CURRENT_BINARY_DIR}/apptorv")
    foreach(asset IN ITEMS branding.json org.cutefish.AppStore.desktop
            org.cutefish.AppStore.UpdateMonitor.desktop.in org.cutefish.AppStore.metainfo.xml
            org.cutefish.AppStore.policy)
        set(source "${CMAKE_CURRENT_SOURCE_DIR}/data/${asset}")
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${source}")
        file(READ "${source}" content)
        if(asset STREQUAL "branding.json")
            string(JSON content SET "${content}" display_name "\"AppTorv\"")
            string(JSON content SET "${content}" sidebar_name "\"AppTorv\"")
            string(JSON content SET "${content}" distribution_label "\"Linux\"")
            # A preview outside the system icon theme needs the source artwork.
            string(JSON preview SET "${content}" icon "\"${CMAKE_CURRENT_SOURCE_DIR}/data/org.cutefish.AppStore.svg\"")
            file(CONFIGURE OUTPUT "${store_data}/preview.json" CONTENT "@preview@" @ONLY)
        elseif(asset STREQUAL "org.cutefish.AppStore.metainfo.xml")
            string(REPLACE "<name>App Store</name>" "<name>AppTorv</name>" content "${content}")
            string(REPLACE "for the current Cutefish desktop on Debian 13" "for Linux" content "${content}")
        else()
            string(REPLACE "App Store" "AppTorv" content "${content}")
        endif()
        file(CONFIGURE OUTPUT "${store_data}/${asset}" CONTENT "@content@" @ONLY)
    endforeach()
else()
    find_package(CutefishToolkit REQUIRED)
    target_link_libraries(app-store-toolkit INTERFACE Cutefish::Toolkit Cutefish::ToolkitBase)
endif()

add_executable(cutefish-app-store src/main.cpp)
target_compile_features(cutefish-app-store PRIVATE cxx_std_20)
target_link_libraries(cutefish-app-store PRIVATE app-store-toolkit)
target_compile_options(cutefish-app-store PRIVATE -Wall -Wextra -Wpedantic)
target_compile_definitions(cutefish-app-store PRIVATE APP_STORE_VERSION="${PROJECT_VERSION}" APP_STORE_BRANDING_FILE="${CMAKE_INSTALL_FULL_DATADIR}/cutefish-app-store/branding.json" APP_STORE_BACKEND="${CMAKE_INSTALL_FULL_LIBEXECDIR}/cutefish-app-store/app_store_backend.py")

if(APP_STORE_USE_NORD_TOOLKIT)
    # Only this executable searches the private runtime. Never register the SDK
    # with the system linker or install its headers, tools or Gallery.
    set(store_runtime "${CMAKE_INSTALL_LIBDIR}/cutefish-app-store")
    file(RELATIVE_PATH runtime_from_bin "${CMAKE_INSTALL_FULL_BINDIR}"
         "${CMAKE_INSTALL_FULL_LIBDIR}/cutefish-app-store")
    set_target_properties(cutefish-app-store PROPERTIES INSTALL_RPATH "$ORIGIN/${runtime_from_bin}")
    foreach(library IN ITEMS Nord::Toolkit Nord::ToolkitBase)
        install(FILES "$<TARGET_FILE:${library}>" DESTINATION "${store_runtime}"
                RENAME "$<TARGET_SONAME_FILE_NAME:${library}>")
    endforeach()
    get_filename_component(nord_prefix "${NordToolkit_DIR}/../../.." ABSOLUTE)
    install(DIRECTORY "${nord_prefix}/share/licenses/nord-toolkit"
            DESTINATION "${CMAKE_INSTALL_DATADIR}/doc/cutefish-app-store")
endif()

install(TARGETS cutefish-app-store RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(
    PROGRAMS
        backend/app_store_backend.py
        backend/debian_sources_helper.py
        backend/store_updates.py
        backend/update_indicator.py
    DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/cutefish-app-store)

configure_file(
    "${store_data}/org.cutefish.AppStore.UpdateMonitor.desktop.in"
    org.cutefish.AppStore.UpdateMonitor.desktop @ONLY)

install(
    FILES "${CMAKE_CURRENT_BINARY_DIR}/org.cutefish.AppStore.UpdateMonitor.desktop"
    DESTINATION "${CMAKE_INSTALL_FULL_SYSCONFDIR}/xdg/autostart")
install(
    FILES "${store_data}/org.cutefish.AppStore.desktop"
    DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)
install(
    FILES data/org.cutefish.AppStore.svg
    DESTINATION ${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps)
install(
    FILES "${store_data}/org.cutefish.AppStore.metainfo.xml"
    DESTINATION ${CMAKE_INSTALL_DATADIR}/metainfo)

option(APP_STORE_BUILD_NATIVE_TEST "Build the native headless integration test" OFF)

if(APP_STORE_BUILD_NATIVE_TEST)

    if(APP_STORE_USE_NORD_TOOLKIT)
        add_executable(cutefish-app-store-appearance-smoke tests/native_appearance.cpp)
        target_compile_features(cutefish-app-store-appearance-smoke PRIVATE cxx_std_20)
        target_compile_options(cutefish-app-store-appearance-smoke PRIVATE -UNDEBUG)
        target_link_libraries(cutefish-app-store-appearance-smoke PRIVATE app-store-toolkit SDL3::SDL3)
    endif()

    add_executable(cutefish-app-store-permissions-smoke tests/native_permissions.cpp)
    target_compile_features(cutefish-app-store-permissions-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-permissions-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-permissions-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-transaction-smoke tests/native_transaction.cpp)
    target_compile_features(cutefish-app-store-transaction-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-transaction-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-transaction-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-releases-smoke tests/native_releases.cpp)
    target_compile_features(cutefish-app-store-releases-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-releases-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-releases-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-sources-smoke tests/native_sources.cpp)
    target_compile_features(cutefish-app-store-sources-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-sources-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-sources-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-settings-smoke tests/native_settings.cpp)
    target_compile_features(cutefish-app-store-settings-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-settings-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-settings-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-search-smoke tests/native_search.cpp)
    target_compile_features(cutefish-app-store-search-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-search-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-search-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-management-smoke tests/native_management.cpp)
    target_compile_features(cutefish-app-store-management-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-management-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-management-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-icons-smoke tests/native_icons.cpp)
    target_compile_features(cutefish-app-store-icons-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-icons-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-icons-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-home-smoke tests/native_home.cpp)
    target_compile_features(cutefish-app-store-home-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-home-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-home-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-details-smoke tests/native_details.cpp)
    target_compile_features(cutefish-app-store-details-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-details-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-details-smoke PRIVATE app-store-toolkit)

    add_executable(cutefish-app-store-native-smoke tests/native_smoke.cpp)
    target_compile_features(cutefish-app-store-native-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-native-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-native-smoke PRIVATE app-store-toolkit)
endif()

install(FILES data/cutefish-app-store-archive-keyring.asc DESTINATION ${CMAKE_INSTALL_DATADIR}/keyrings)
install(FILES "${store_data}/branding.json" DESTINATION ${CMAKE_INSTALL_DATADIR}/cutefish-app-store)

install(FILES backend/debian_releases.py DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/cutefish-app-store)
install(FILES "${store_data}/org.cutefish.AppStore.policy" DESTINATION ${CMAKE_INSTALL_DATADIR}/polkit-1/actions)
