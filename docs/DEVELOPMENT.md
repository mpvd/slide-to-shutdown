# Technical notes

## Layout

| Path | Content |
|---|---|
| `slide_to_shutdown/app.py` | start-up, single instance, language and picture selection |
| `slide_to_shutdown/backend.py` | the object QML sees as `backend` |
| `slide_to_shutdown/config.py`, `i18n.py`, `wallpaper.py`, `cli.py` | plain Python, no Qt |
| `slide_to_shutdown/power.py` | shutdown through `org.kde.Shutdown` or an own command |
| `slide_to_shutdown/qml/` | `Main.qml` (one window per screen), `Blind.qml` (panel and gestures), `Spring.js` |
| `slide_to_shutdown/desktop.py` | generates the translated `.desktop` file |
| `tests/` | `test_*.py` without a screen, `gui_selftest.py` against the real interface |

## The panel

- It is a layer shell surface (`org.kde.layershell`): above all windows and the task bar, with exclusive
  keyboard. `QT_WAYLAND_SHELL_INTEGRATION=layer-shell` must be set **before** `QGuiApplication` is created,
  and the layer shell properties must be set before a window is shown (hence `visible: false`).
- layer-shell-qt 6.6 **ignores `Window.screen`**: every surface then ends up on the same output, and clicks on the
  other screens go to the desktop. The screen has to be set on `LayerShell.Window.screen` as well. Comparing
  window sizes does not reveal this; check `QWindow.screen()` after the window is shown, or `WAYLAND_DEBUG=1`.
- The panel is half the screen high; the "fabric" inside it is screen high and anchored at its lower edge.
- The drop from the top may only start once the window has its size, has presented a frame and the picture is
  loaded. Otherwise the animation runs invisibly. A timer starts it after 0.9 s in any case.

- `MouseArea.doubleClicked` fires on the second **press**. Shutting down there would also hit someone who clicks
  and then quickly presses again to drag, so the double click is only judged on release, and only if neither
  press turned into a drag.

## The spring

Both the drop and snapping back follow `value()` in `Spring.js`. The first overshoot is
`exp(-pi * d / sqrt(1 - d^2))` of the distance (d = damping): 0.36 gives 30 %, then 9 %, 3 %. Because that
shrinks linearly with the distance, releases near the middle start inside the swing of a larger oscillation
(`springMinDistance`, `springRamp` in `Blind.qml`).

## Task bar

`writeConfig("launchers", …)` of the Plasma scripting interface must be given a **list**. A comma separated
string produces the same configuration file, but the running panel reads it as one single entry and all pinned
applications disappear until the shell is restarted. Reading the value back does not reveal this.

Plasma only highlights **coloured** application icons on hover, which is why the icon is not monochrome.

## Interface test

`tests/gui_selftest.py` sends mouse and key events to the real interface. Shutting down is blocked twice
(test mode, and a power object that raises), and the session bus address is invalidated.

`tests/run_virtual.sh` runs it in `kwin_wayland --virtual` at several screen sizes and with two screens.
Run directly in your session it is visible, and real clicks into the panel disturb it (reported as
"DISTURBED"); a blanked or locked screen stops the animations.

Qt uses *coarse* timers for single shots of 2 s and more, which may be off by 5 %. Test steps that were only
50 ms apart could therefore run in the wrong order. The steps are chained with precise timers, and every
scenario checks that all of its steps ran.
