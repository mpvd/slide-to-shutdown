# Slide to Shutdown

A "slide down to shut down" panel for **KDE Plasma 6 on Wayland**, inspired by Windows `SlideToShutDown.exe`.

![The panel covers the upper half of the screen](docs/screenshot.png)

One click on the task bar icon drops a blind with your lock screen picture over the upper half of the screen.
It swings in like a spring. Pull it down (or press <kbd>Enter</kbd>, or double-click it) to shut down; push it up
(or press <kbd>Esc</kbd>) to cancel. The rest of the desktop stays visible, slightly dimmed.

## Requirements

- KDE Plasma 6 in a Wayland session. Developed and tested on Kubuntu 26.04 (Plasma 6.6, Qt 6.10, Python 3.14).
- Python 3.10 or newer, PyQt6 and the QML module of KDE's layer-shell-qt, **from your distribution**:

  ```sh
  # Debian, Ubuntu, Kubuntu
  sudo apt install python3-pyqt6.qtquick qml6-module-org-kde-layershell libnotify-bin
  ```

  Do not install PyQt6 with pip: that brings its own Qt, which is unlikely to load the system's layer shell module.
- Other distributions and other Wayland compositors with layer shell support are untested.
  **GNOME and X11 are not supported.**

## Install

```sh
git clone https://github.com/mpvd/slide-to-shutdown.git
cd slide-to-shutdown
./install.sh --pin     # without --pin the task bar is left alone
```

Everything goes into your home directory; no root rights are needed. To update, pull and run `./install.sh` again.
To remove it, run `./uninstall.sh`.

**Try it first without shutting down:** `slide-to-shutdown --test`, or right-click the icon and choose
"Test mode".

## Usage

| Action | Result |
|---|---|
| Drag the blind down until its lower edge is below 85 % of the screen height, release | it drops completely and the computer shuts down |
| <kbd>Enter</kbd> (also on the number pad) | same as dragging down |
| Double-click the blind (left button, or double-tap on a touch screen) | same as dragging down |
| Drag the blind up until its lower edge is above 15 % of the screen height, release | cancel |
| <kbd>Esc</kbd>, or click next to the panel (desktop, task bar, other screens) | cancel |
| Release anywhere in between, or click the blind once | it springs back |

- Shutting down means a regular KDE logout followed by power off, **without a countdown or confirmation**.
- <kbd>Enter</kbd> and double-click are ignored for half a second after the panel appears, and <kbd>Enter</kbd>
  never counts as key repeat, so the key or click you start the program with does not shut down right away.
- A double-click only counts if neither of its two clicks was a drag.
- Only one instance runs at a time. A forgotten panel closes itself after 60 seconds.

### Command line

```
slide-to-shutdown [--test] [--lang CODE] [--config FILE] [--list-languages] [--version] [--help]
```

Unknown or mistyped arguments are an error, so a typo in `--test` cannot start the real thing.

## Languages

The language follows your system setting; `--lang` or the configuration file override it.

| Code | Language | Code | Language |
|---|---|---|---|
| `en` | English | `hi` | हिन्दी (Beta) |
| `de` | Deutsch | `ja` | 日本語 (Beta) |
| `fr` | Français | `ko` | 한국어 (Beta) |
| `it` | Italiano | `nl` | Nederlands (Beta) |
| `pl` | Polski | `pt` | Português (Beta) |
| `ru` | Русский | `tr` | Türkçe (Beta) |
| `ar` | العربية (Beta) | `uk` | Українська (Beta) |
| `cs` | Čeština (Beta) | `zh_CN` | 简体中文 (Beta) |
| `es` | Español (Beta) | | |

**Beta** means that no speaker of the language has reviewed the translation yet. Corrections and new languages
are very welcome; a language is a single file, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Configuration

Optional. Copy [`data/config.example.ini`](data/config.example.ini) to
`~/.config/slide-to-shutdown/config.ini` and change what you like:

| Setting | Default | Meaning |
|---|---|---|
| `language` | `auto` | interface language |
| `wallpaper` | `auto` | `auto` = lock screen wallpaper, `none` = built-in gradient, or a path |
| `shutdown_threshold` | `0.85` | how far down the lower edge has to be to shut down |
| `cancel_threshold` | `0.15` | how far up it has to be to cancel |
| `idle_timeout` | `60` | seconds until a forgotten panel closes |
| `enter_delay_ms` | `500` | how long <kbd>Enter</kbd> and double-click are ignored at the start |
| `spring_damping` | `0.36` | smaller values bounce more |
| `shutdown_command` | empty | own command instead of the KDE shutdown, e.g. `systemctl poweroff` |

If you never chose a lock screen wallpaper, you will see the built-in gradient; set `wallpaper` to a picture.

## Known limitations

- **Unsaved changes:** shutting down is a regular KDE logout. In a test with an unsaved file, KDE asked to save
  it. Other applications may behave differently, so better save your work first.
- Multiple screens: the blind appears on the first screen Qt reports (the primary one in the tested setup), a
  click on another screen cancels. Tested with two external monitors; more screens, mixed scaling and a changed
  primary screen have not been tried.

## Development

```sh
python3 -m unittest discover -s tests   # logic, translations, launcher; no screen needed
tests/run_virtual.sh                    # the real interface in an invisible virtual KWin; never shuts down
```

Technical background and pitfalls: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## License

[GPL-3.0-or-later](LICENSE). © 2026 mpvd

This is an independent project. It is not affiliated with or endorsed by Microsoft; Windows is a trademark of
the Microsoft group of companies.
