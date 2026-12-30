// SPDX-License-Identifier: BSD-3-Clause
#pragma once

#include <base/signal.h>
#include <ui/application.h>

// Scope desktop appearance handling to the Linux store. NordOS applications
// using the same toolkit keep their own theme and control renderers.
class LinuxAppearance
{
  public:
    explicit LinuxAppearance(nord::ui::Application &app);
    ~LinuxAppearance();
    LinuxAppearance(const LinuxAppearance &) = delete;
    LinuxAppearance &operator=(const LinuxAppearance &) = delete;

  private:
    nord::base::Subscription m_themeChanges;
    nord::base::EventLoop *m_sdlLoop = nullptr;
    bool m_registeredControls = false;
};
