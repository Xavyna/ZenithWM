This window manager is not a daily-driver intended for personal use like Hyprland, dwm, MangoWM, or KDE Plasma. Instead, it is a free and open-source (FOSS) hobby project written entirely in Python (`v1.0`) and released into the public domain under the CC0 1.0 Universal license. Even though this is a prototype, I do expect to make it daily-drivable as soon as I can.

In the meantime, as I continue working on it, I will need ongoing help from experts and fellow hobbyists. That is the main reason this project is on GitHub, aside from keeping a backup.

Under CC0 1.0 Universal, you can copy, modify, distribute, and use the code, even for commercial projects, without asking permission or giving credit (though credit is much appreciated). What it does not give you is a warranty or guarantee that it works, liability protection if something breaks, or patent or trademark rights that the author does not own.

# Screenshots
## Division Management Mode
### Horizontal

![Division Management Mode Horizontal](assets/Screenshots/Division%20Management%20Mode%20Horizontal.png)
### Vertical
![Division Management Mode Vertical](assets/Screenshots/Division%20Management%20Mode%20Vertical.png)
## Stacking Management Mode (Floating)
![Stacking Management Mode (Floating)](assets/Screenshots/Stacking%20Management%20Mode(Floating).png)

## Capabilities

`Super` means `Mod4` (the Windows key on most keyboards).

| Actions & Bindings                                                               | Features                                                                      |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Open `rofi` (`Super + 1`)                                                        | Active window border color highlighting                                       |
| Exit ZenithWM (`Super + Delete`)                                                 | Open sound (`blip.wav`) on window map/open                                    |
| Close the current window (`Super + W`)                                           | Close sound (`pop.mp3`) on window close                                       |
| Close all windows (`Super + Shift + W`)                                          | Exit sound (`exit.wav`) on WM exit                                            |
| Toggle fullscreen for the current window in stacking mode (`Super + F`)          | Minimize sound (`minimize.wav`) in stacking mode                              |
| Toggle fullscreen for all windows in stacking mode (`Super + Shift + F`)         | Restore sound (`restore.wav`) in stacking mode                                |
| Toggle pin for the current window in stacking mode (`Super + P`)                 | Fullscreen enter/exit sounds (`fullscreen-enter.wav` / `fullscreen-exit.wav`) |
| Minimize the current window in stacking mode (`Super + Q`)                       | Auto-tile grid & automatic re-layout (Division Management Mode)               |
| Minimize all windows in stacking mode (`Super + Shift + Q`)                      | Horizontal and vertical layout switching (Division Management Mode)           |
| Restore the last minimized window in stacking mode (`Super + R`)                 | Swap two windows (Division Management Mode)                                   |
| Restore all minimized windows in stacking mode (`Super + Shift + R`)             | Custom cursor assets and cursor handling code                                 |
| Focus a window (`Left click` in any mode; raises under pointer in stacking mode) | EWMH window manager name (`ZenithWm`)                                         |
| Move a window in stacking mode (`Super + Left drag`)                             | DBus session setup for X11                                                    |
| Resize a window in stacking mode (`Super + Shift + Left drag`)                   | X11 environment setup (`DISPLAY` and backend settings)                        |

# Is This Window Manager Usable?

To some extent, yes. But it still glitches when certain windows are open. It lacks a few features for now:
 + A reliable, convenient window management mode (like "Center Master").
 + A way to switch between window management modes — likely the easiest feature to add compared to other missing features.
 + A dock for switching between windows.
 + Configuration support — Currently focused on getting core features in place.
 + Proper shortcut support — Messy input code may appear across the codebase.
 + Extension support — I do not plan on adding extension support anytime soon; instead, I will be working on a configuration system for keybindings and custom scripts. 

# Getting Started

 + Install the required dependencies by running `./scripts/install-deps.sh` (if you do not use Arch Linux, you will need to install the dependencies manually).
 + Launch a nested session with `./scripts/run-nested.sh` (only works if `Xephyr` is installed), or start it directly from a TTY with `./scripts/run-direct.sh`.
 + These scripts are still experimental, so feel free to report anything that breaks.

# Requirements

### System Packages
 + A Linux operating system (an Arch-based distribution is recommended)
 + Python 3 or higher
 + `xorg-server`
 + `libxcb`
 + `Xephyr` (optional, though recommended for nested X11 sessions)
 + `librsvg`
 + `xorg-xcursorgen`
 + `xorg-xsetroot`
 + `dbus`
 + `rofi`

### Python Packages
 + `xcffib`
 + `xpybutil`
 + `pygame`

# Developer Notes

## Creating a Window Management Mode

You have to replace where the mode is called in `main` in order to switch it — there is no proper way to change window management mode yet. If you want to create your own management mode, the current code requires a few things:

1. `run(connection)` must be a generator. It must yield once per tick.
2. Your mode must set up its own state inside `run(connection)`.

Read my code to get an idea of how all of this fits together.

## What I Will Be Working On

 + Overhauling the input and sound systems, plus adding extra layout modes.

## Preferences

 + Please keep pull requests understandable and human-reviewed; small AI assists for minor bug fixes and formatting are fine; just avoid large, unreviewed AI generation.
 + Please leave brief comments explaining changes.
 + Keep the project beginner-friendly.
 + Avoid animations, decorations, and visual modifications to windows, as compositors handle those easily.

# What I Would Appreciate Help With

To be clear, I do not expect a large contributor audience, though anyone willing to help is very much welcome. I would appreciate help with:
 + Adding configuration support — One of the main areas where help is most useful.
 + Error handling — Missing packages or bugs can still trigger errors.
 + Changing cursor states — Not fully implemented yet.
 + Optimizations — Performance in Python is a main concern, so help with caching, busy loops, extra function calls, or bloat is welcome.
 + Simplifying code — Even with limited room to keep a window manager simple, I still hope to trim parts down.
 + Cleaning up spaghetti code — As I am a young developer, you will almost certainly find parts of my code hard to follow, with messy function calls, formatting, and temporary workarounds.
 + Documentation — Non-programmers can help me with this too; testing and recording errors, issues, complaints, or recommendations makes a real difference.

# Is It Vibe Coded? (Usage of AI)

Tiny changes were made with the help of AI tools such as Claude, Gemini, and OpenCode, though compared to the amount of human-written code it is much smaller—somewhere between 5–15% (probably on the lower end). AI was used for the following:
 + Fixing small bugs — This stage fixed only minor issues such as missing parameters, invalid variables, and small typos.
 + Formatting the code — This was what AI was mostly used for. Making my code readable was the goal rather than rewriting the code.
 + Smaller additions — Adding smaller features such as a modest amount of error handling, importing required libraries, and organizing files.

Every single contribution—such as starring the repository, testing, and helping with the code—is very much appreciated. Thank you for checking this small project out!