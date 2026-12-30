cmake_minimum_required(VERSION 3.20)
project(cutefish-app-store VERSION 0.14.0 LANGUAGES CXX)

include(GNUInstallDirs)
find_package(CutefishToolkit REQUIRED)

add_executable(cutefish-app-store src/main.cpp)
target_compile_features(cutefish-app-store PRIVATE cxx_std_20)
target_link_libraries(cutefish-app-store PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)
target_compile_options(cutefish-app-store PRIVATE -Wall -Wextra -Wpedantic)
target_compile_definitions(cutefish-app-store PRIVATE APP_STORE_VERSION="${PROJECT_VERSION}" APP_STORE_BRANDING_FILE="${CMAKE_INSTALL_FULL_DATADIR}/cutefish-app-store/branding.json" APP_STORE_BACKEND="${CMAKE_INSTALL_FULL_LIBEXECDIR}/cutefish-app-store/app_store_backend.py")

install(TARGETS cutefish-app-store RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(
    PROGRAMS
        backend/app_store_backend.py
        backend/debian_sources_helper.py
        backend/store_updates.py
        backend/update_indicator.py
    DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/cutefish-app-store)

configure_file(
    data/org.cutefish.AppStore.UpdateMonitor.desktop.in
    org.cutefish.AppStore.UpdateMonitor.desktop @ONLY)

install(
    FILES "${CMAKE_CURRENT_BINARY_DIR}/org.cutefish.AppStore.UpdateMonitor.desktop"
    DESTINATION "${CMAKE_INSTALL_FULL_SYSCONFDIR}/xdg/autostart")
install(
    FILES data/org.cutefish.AppStore.desktop
    DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)
install(
    FILES data/org.cutefish.AppStore.svg
    DESTINATION ${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps)
install(
    FILES data/org.cutefish.AppStore.metainfo.xml
    DESTINATION ${CMAKE_INSTALL_DATADIR}/metainfo)

option(APP_STORE_BUILD_NATIVE_TEST "Build the native headless integration test" OFF)

if(APP_STORE_BUILD_NATIVE_TEST)

    add_executable(cutefish-app-store-permissions-smoke tests/native_permissions.cpp)
    target_compile_features(cutefish-app-store-permissions-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-permissions-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-permissions-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-transaction-smoke tests/native_transaction.cpp)
    target_compile_features(cutefish-app-store-transaction-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-transaction-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-transaction-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-releases-smoke tests/native_releases.cpp)
    target_compile_features(cutefish-app-store-releases-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-releases-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-releases-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-sources-smoke tests/native_sources.cpp)
    target_compile_features(cutefish-app-store-sources-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-sources-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-sources-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-settings-smoke tests/native_settings.cpp)
    target_compile_features(cutefish-app-store-settings-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-settings-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-settings-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-search-smoke tests/native_search.cpp)
    target_compile_features(cutefish-app-store-search-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-search-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-search-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-management-smoke tests/native_management.cpp)
    target_compile_features(cutefish-app-store-management-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-management-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-management-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-icons-smoke tests/native_icons.cpp)
    target_compile_features(cutefish-app-store-icons-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-icons-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-icons-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-home-smoke tests/native_home.cpp)
    target_compile_features(cutefish-app-store-home-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-home-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-home-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-details-smoke tests/native_details.cpp)
    target_compile_features(cutefish-app-store-details-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-details-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-details-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)

    add_executable(cutefish-app-store-native-smoke tests/native_smoke.cpp)
    target_compile_features(cutefish-app-store-native-smoke PRIVATE cxx_std_20)
    target_compile_options(cutefish-app-store-native-smoke PRIVATE -UNDEBUG)
    target_link_libraries(cutefish-app-store-native-smoke PRIVATE Cutefish::Toolkit Cutefish::ToolkitBase)
endif()

install(FILES data/cutefish-app-store-archive-keyring.asc DESTINATION ${CMAKE_INSTALL_DATADIR}/keyrings)
install(FILES data/branding.json DESTINATION ${CMAKE_INSTALL_DATADIR}/cutefish-app-store)

install(FILES backend/debian_releases.py DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/cutefish-app-store)
install(FILES data/org.cutefish.AppStore.policy DESTINATION ${CMAKE_INSTALL_DATADIR}/polkit-1/actions)
