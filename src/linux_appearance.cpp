// SPDX-License-Identifier: BSD-3-Clause
#include "linux_appearance.h"

#include <SDL3/SDL_events.h>
#include <SDL3/SDL_video.h>
#include <base/event_loop.h>
#include <ui/control_renderer.h>
#include <ui/painter.h>
#include <ui/theme.h>
#include <ui/window_controls.h>

namespace
{
namespace ui = nord::ui;

void paintWindowControl(ui::Painter &painter, const ui::RectF &bounds, const ui::window_controls::State &state,
                        const ui::ColorProvider &)
{
    // Keep the symbol visible at rest, including in an inactive window.
    const double x = bounds.x + bounds.width / 2;
    const double y = bounds.y + bounds.height / 2;
    const ui::RectF plate{x - 11, y - 11, 22, 22};
    const auto black = ui::Color::rgb(0x000000);
    const auto white = ui::Color::rgb(0xffffff);
    const auto ink = state.dark ? white : black;
    const auto rim = state.dark ? white.withAlpha(.16) : black.withAlpha(.08);

    painter.save();
    if (!state.enabled)
        painter.multiplyOpacity(.35);
    else if (!state.active && !state.hovered)
        painter.multiplyOpacity(.7);

    painter.drawShadow(plate, 11, 1.5, black.withAlpha(.08), {0, 1});
    if (state.dark)
        painter.fillRoundedRect(
            plate, 11, ui::LinearGradient::vertical(plate, ui::Color::rgb(0x444448), ui::Color::rgb(0x303034)));
    else
        painter.fillEllipse(plate, white);

    if (state.pressed || state.hovered)
        painter.fillEllipse(plate, ink.withAlpha(state.pressed ? .15 : .055));
    painter.strokeDeviceRoundedRect(painter.snappedRect(plate), 11 * painter.scale(), rim, painter.scale());

    const auto line = [&](double ax, double ay, double bx, double by)
    { painter.drawLine({x + ax, y + ay}, {x + bx, y + by}, ink, painter.scale()); };
    if (state.artwork == "close")
    {
        line(-3, -3, 3, 3);
        line(-3, 3, 3, -3);
    }
    else if (state.artwork == "minimize")
        line(-3.5, 0, 3.5, 0);
    else if (state.artwork == "maximize" || state.artwork == "restore")
    {
        const double edge = state.artwork == "maximize" ? 3.5 : .5;
        const double tip = 4 - edge;
        line(edge, -edge, tip, -edge);
        line(edge, -edge, edge, -tip);
        line(-edge, edge, -tip, edge);
        line(-edge, edge, -edge, tip);
    }
    painter.restore();
}

void applyStoreTheme()
{
    const auto &base = ui::Theme::baseTheme();
    bool dark = base.darkMode;
    if (ui::Application::instance()->platform() == ui::Application::Platform::Sdl3)
    {
        const auto mode = SDL_GetSystemTheme();
        if (mode != SDL_SYSTEM_THEME_UNKNOWN)
            dark = mode == SDL_SYSTEM_THEME_DARK;
    }

    // setCurrent also emits changed(). Stop once our style is in effect.
    if (!base.palette && base.darkMode == dark && base.fontFamily.empty() && base.iconTheme == "Cutefish")
        return;

    // Keep accessibility and sizing preferences while using the desktop's
    // default sans-serif face and the flat controls in every store window.
    auto theme = ui::applyBuiltinTheme(base, ui::BuiltinThemeId::Cutefish, dark);
    theme.fontFamily.clear();
    theme.iconTheme = "Cutefish";
    ui::Theme::setCurrent(theme);
}

bool SDLCALL watchDesktopTheme(void *context, SDL_Event *event)
{
    // SDL may dispatch the watch on another thread.
    if (event->type == SDL_EVENT_SYSTEM_THEME_CHANGED)
        static_cast<nord::base::EventLoop *>(context)->post(applyStoreTheme);
    return true;
}
} // namespace

LinuxAppearance::LinuxAppearance(nord::ui::Application &app)
{
    ui::ControlRenderers controls;
    controls.paintWindowControl = paintWindowControl;
    m_registeredControls = ui::registerControlRenderers(ui::BuiltinThemeId::Cutefish, controls);
    applyStoreTheme();

    // The SDL backend can reload nordos/appearance.conf while the store is open.
    m_themeChanges = ui::Theme::changed().connect(applyStoreTheme);

    if (app.platform() == ui::Application::Platform::Sdl3 && SDL_AddEventWatch(watchDesktopTheme, &app.loop()))
        m_sdlLoop = &app.loop();
}

LinuxAppearance::~LinuxAppearance()
{
    if (m_sdlLoop)
        SDL_RemoveEventWatch(watchDesktopTheme, m_sdlLoop);
    if (m_registeredControls)
        ui::unregisterControlRenderers(ui::BuiltinThemeId::Cutefish);
}
