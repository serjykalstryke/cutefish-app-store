// SPDX-License-Identifier: BSD-3-Clause
#define main cutefish_app_store_program_main
#include "../src/main.cpp"
#undef main
#include "preferences_fixture.h"
#include <SDL3/SDL_video.h>
#include <cassert>
#include <ui/window_controls.h>

static void checkControl(const char *name, bool dark, int scale)
{
    ui::window_controls::State state;
    state.artwork = name;
    state.active = true;
    state.dark = dark;
    const auto pixels = ui::window_controls::render(state, scale);
    assert(!pixels.isNull());

    // An idle button needs a visible symbol on a neutral plate. A solid
    // coloured dot or a symbol that only appears on hover fails this check.
    int lightest = 0;
    int darkest = 255;
    for (int y = 6 * scale; y < 16 * scale; ++y)
    {
        for (int x = 6 * scale; x < 16 * scale; ++x)
        {
            const auto pixel = pixels.pixel(x, y);
            const int red = (pixel >> 16) & 255;
            const int green = (pixel >> 8) & 255;
            const int blue = pixel & 255;
            assert(std::abs(red - green) <= 6 && std::abs(red - blue) <= 6);
            lightest = std::max(lightest, red);
            darkest = std::min(darkest, red);
        }
    }
    assert(lightest - darkest >= 80);
}

static void checkTheme(bool fallbackDark)
{
    const auto &theme = ui::Theme::current();
    assert(!theme.palette && ui::builtinThemeId(theme) == ui::BuiltinThemeId::Cutefish);
    assert(theme.fontFamily.empty());
    const auto desktop = SDL_GetSystemTheme();
    const bool dark = desktop == SDL_SYSTEM_THEME_UNKNOWN ? fallbackDark : desktop == SDL_SYSTEM_THEME_DARK;
    assert(theme.darkMode == dark);
}

int main(int argc, char **argv)
{
    isolatePreferences("native_appearance");
    const auto folder = std::filesystem::absolute("work/appearance-fixture");
    std::filesystem::create_directories(folder);
    setenv("XDG_CONFIG_HOME", folder.c_str(), 1);
    const bool windowed = argc > 1 && std::string(argv[1]) == "--windowed";
    if (!windowed)
        setenv("SDL_VIDEODRIVER", "offscreen", 1);

    // The screenshot driver skips the desktop's Nord appearance loader.
    ui::Application app(argc, argv, storeDesktopPlatform);
    assert(app.platform() == ui::Application::Platform::Sdl3);
    AppStore store(app, true);
    checkTheme(false);
    if (windowed)
        store.show();
    else
        store.window().resize({1200, 850});

    for (bool dark : {true, false})
    {
        auto incoming = ui::makeBuiltinTheme(ui::BuiltinThemeId::Tundra, dark);
        incoming.reduceMotion = true;
        ui::Theme::setCurrent(incoming);
        checkTheme(dark);
        assert(ui::Theme::current().reduceMotion);
        for (const auto *name : {"close", "minimize", "maximize", "restore"})
            for (int scale : {1, 2})
                checkControl(name, dark, scale);
    }

    base::Timer timer(&app.loop());
    timer.onTimeout = [&]
    {
        checkTheme(false);
        assert(store.window().grab().savePng((folder / "desktop.png").string()));
        std::cout << "SDL desktop appearance, theme reload and neutral window controls passed.\n";
        app.quit();
    };
    timer.start(std::chrono::milliseconds(200));
    return app.run();
}
