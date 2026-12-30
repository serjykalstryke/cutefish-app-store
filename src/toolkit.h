// SPDX-License-Identifier: BSD-3-Clause
#pragma once

#include <ui/application.h>
#include <ui/event.h>

#ifdef APP_STORE_USE_NORD_TOOLKIT
#if !defined(NORD_TOOLKIT_HAS_SDL3) || !defined(NORD_TOOLKIT_PORTABLE_ONLY)
#error "Use the portable Linux SDL3 build of Nord Toolkit."
#endif
namespace store_toolkit = nord;
inline constexpr auto storeDesktopPlatform = nord::ui::Application::Platform::Sdl3;
#else
namespace store_toolkit = cutefish;
inline constexpr auto storeDesktopPlatform = cutefish::ui::Application::Platform::Wayland;
#endif
