#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Interface test: injects mouse and key events into the real panel. It never shuts anything down.

Usage:  python3 tests/gui_selftest.py all
        python3 tests/gui_selftest.py <scenario> [picture.png]

Best run through tests/run_virtual.sh (invisible virtual compositor). Run directly, the panel appears on
your screen for a few seconds per scenario; please do not click into it while the test is running.
SLIDE_TO_SHUTDOWN_PATH=<folder containing slide_to_shutdown/> tests another copy, e.g. the installed one.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.environ.get("SLIDE_TO_SHUTDOWN_PATH") or str(Path(__file__).resolve().parents[1]))

SCENARIOS = ["panel", "enter", "esc", "short", "long", "click-outside", "click-panel", "autorepeat", "cover",
             "spring", "drop", "edge", "just-short", "just-enough", "up", "up-short", "near", "near-up", "tiny",
             "double-click", "double-click-early", "double-click-after-drag", "double-click-drag", "second-screen"]
EXPECT_SHUTDOWN = {"enter", "long", "cover", "just-enough", "double-click"}
DISTURBED = 3  # exit status: failed while real input reached the panel


def run_all():
    failed = 0
    for name in SCENARIOS:
        for attempt in (1, 2):
            run = subprocess.run([sys.executable, os.path.abspath(__file__), name],
                                 capture_output=True, text=True, timeout=60, check=False)
            output = (run.stdout + run.stderr).strip()
            if run.returncode == DISTURBED and attempt == 1:
                print(f"{name}: disturbed by real input, repeating")
                continue
            print(output or f"{name}: NO OUTPUT (exit status {run.returncode})")
            break
        if run.returncode != 0:
            failed += 1
    print("ALL OK" if failed == 0 else f"{failed} scenario(s) failed")
    return 1 if failed else 0


def run_one(name, picture_target):
    # Safety net: whatever goes wrong, no call can reach the real session bus
    os.environ["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/nonexistent"

    from PyQt6.QtCore import QEvent, QObject, QPointF, Qt, QTimer, QUrl
    from PyQt6.QtGui import QColor, QGuiApplication, QImage, QKeyEvent, QMouseEvent
    from PyQt6.QtQuick import QQuickWindow

    from slide_to_shutdown import app as program
    from slide_to_shutdown import config, i18n
    from slide_to_shutdown.backend import Backend

    class NoPower:
        def run(self):
            raise RuntimeError("the test must never shut down")

    program.use_layer_shell()
    app = QGuiApplication(["gui_selftest"])
    app.setQuitOnLastWindowClosed(False)
    if app.platformName() != "wayland":
        print(f"{name}: FAIL - platform is {app.platformName()}, not wayland")
        return 1
    if name == "second-screen" and len(app.screens()) < 2:
        print(f"{name}: SKIPPED (only one screen)")
        return 0

    workdir = tempfile.TemporaryDirectory()
    wallpaper = os.path.join(workdir.name, "wallpaper.png")
    picture = QImage(1920, 1200, QImage.Format.Format_RGB32)
    picture.fill(QColor(110, 130, 150))
    picture.save(wallpaper)

    record = {"shutdowns": 0, "closed_at": None}
    # test mode AND a power object that refuses: two independent locks
    # "double-click-early" keeps Enter and double click blocked long after the drop
    settings = config.Settings(enter_delay_ms=5000) if name == "double-click-early" else config.Settings()
    backend = Backend(settings, i18n.load("en"), QUrl.fromLocalFile(wallpaper).toString(),
                      True, NoPower(), lambda title, text: None)
    backend.shutdownAccepted.connect(lambda: record.update(shutdowns=record["shutdowns"] + 1))
    app.aboutToQuit.connect(lambda: record.update(closed_at=time.monotonic()))
    engine = program.create_engine(backend)
    if not engine.rootObjects():
        print(f"{name}: FAIL - interface not loaded")
        return 1
    windows = engine.rootObjects()[0].findChildren(QQuickWindow)
    primary = [w for w in windows if w.property("primary")]
    if not primary:
        print(f"{name}: FAIL - no primary window")
        return 1
    win = primary[0]
    scene = win.findChild(QObject, "scene")
    panel = win.findChild(QObject, "panel")
    width = win.screen().size().width()
    height = win.screen().size().height()
    x = round(width * 0.47)

    class Watch(QObject):
        """Collects REAL input (from the window system, not from this test): a real press holds the spring."""
        def __init__(self):
            super().__init__()
            self.real = []

        def eventFilter(self, obj, event):
            if event.spontaneous() and event.type() in (
                    QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
                    QEvent.Type.KeyPress, QEvent.Type.TouchBegin):
                self.real.append(event.type().name)
            return False
    watch = Watch()
    win.installEventFilter(watch)

    def mouse(kind, mx, my, button, buttons, target=None):
        point = QPointF(mx, my)
        QGuiApplication.sendEvent(target or win, QMouseEvent(
            kind, point, point, button, buttons, Qt.KeyboardModifier.NoModifier))

    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton

    def press(my, mx=x, target=None):
        mouse(QEvent.Type.MouseButtonPress, mx, my, left, left, target)

    def move(my):
        mouse(QEvent.Type.MouseMove, x, my, none, left)

    def release(my, mx=x, target=None):
        mouse(QEvent.Type.MouseButtonRelease, mx, my, left, none, target)

    def drag(start, distance):
        press(start)
        move(start + distance / 2)
        move(start + distance)
        release(start + distance)

    def click(my):
        press(my)
        release(my)

    def second_press(my):
        # what Qt delivers for the second press of a double click
        press(my)
        mouse(QEvent.Type.MouseButtonDblClick, x, my, left, left)

    def key(code, text, repeat=False):
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QGuiApplication.sendEvent(win, QKeyEvent(kind, code, Qt.KeyboardModifier.NoModifier, text, repeat, 1))

    def enter(repeat=False):
        key(Qt.Key.Key_Return, "\r", repeat)

    def esc():
        key(Qt.Key.Key_Escape, "\x1b")

    def offset():
        return panel.property("offset")

    checks = []       # (passed, description)
    grabs = []        # pictures requested: [result object, done]
    samples = []      # (time, offset), recorded while the sampler runs
    sampler = QTimer()
    sampler.setTimerType(Qt.TimerType.PreciseTimer)
    sampler.setInterval(4)
    sampler.timeout.connect(lambda: samples.append((time.monotonic(), offset())))
    later_checks = []  # evaluated after the program has ended

    def check(passed, text):
        checks.append((bool(passed), text))

    def at_rest():
        check(abs(offset()) < 1, f"comes to rest in the middle (offset {offset():.2f} px, still moving: {scene.property('moving')})")

    def grab(use):
        result = scene.grabToImage()
        entry = [result, False]
        grabs.append(entry)

        def ready():
            use(result.image())
            entry[1] = True
        result.ready.connect(ready)

    def nothing_happened(label):
        check(record["shutdowns"] == 0, f"{label}: no shutdown")

    plan = []  # (time in ms, step); the steps run strictly one after the other

    if name == "panel":
        def look():
            check(win.width() == width and win.height() == height, f"covers the screen ({win.width()}x{win.height()})")
            check(win.isActive(), "window has the keyboard")
            check(abs(offset()) < 1, f"panel is in place (offset {offset():.0f})")
            check(abs(panel.property("height") - height / 2) <= 1, f"panel is half the screen high ({panel.property('height'):.0f})")
            hint = win.findChild(QObject, "dragHint")
            check(hint is not None and hint.property("text") == i18n.load("en")["drag_hint"], "shows the translated hint")
            if picture_target:
                grab(lambda image: image.save(picture_target))
        plan = [(1500, look), (2200, esc)]
    elif name == "drop":
        # The drop from the top has to be visible: on the first presented frame the blind is still at the top,
        # and enough frames are shown on the way. Frame times (frameSwapped) are compared with the sampled offset.
        began = time.monotonic()
        frames = []
        sampler.start()
        win.frameSwapped.connect(lambda: frames.append(time.monotonic()))

        def evaluate():
            sampler.stop()
            panel_height = panel.property("height")

            def offset_at(t):
                found = None
                for ts, value in samples:
                    if ts > t:
                        break
                    found = value
                return found
            visible = [(f, offset_at(f)) for f in frames]
            visible = [(f, v) for f, v in visible if v is not None and v > -panel_height + 2]
            if not visible:
                check(False, f"no frame with a visible blind ({len(frames)} frames in total)")
                return
            first_time, first_offset = visible[0]
            on_the_way = [v for _, v in visible if v < -2]
            below = max(v for _, v in samples)
            below_time = next(t for t, v in samples if v == below)
            back = -min((v for t, v in samples if t > below_time), default=0)
            check(first_offset <= -0.7 * panel_height,
                  f"first visible frame ({(first_time - began) * 1000:.0f} ms): still at the top (offset {first_offset:.0f} of {-panel_height:.0f})")
            check(len(on_the_way) >= 8, f"drop visible: {len(on_the_way)} frames before reaching the middle (at least 8)")
            check(len(visible) >= 40, f"{len(visible)} frames with a visible blind (at least 40)")
            check(0.26 * panel_height <= below <= 0.34 * panel_height,
                  f"spring: overshoots by {below:.0f} px = {below / panel_height * 100:.0f} % (expected 26 to 34 %)")
            check(back >= 0.05 * panel_height, f"spring: swings back by {back:.0f} px (at least {0.05 * panel_height:.0f})")
            check(abs(offset()) < 1, f"ends in the middle (offset {offset():.2f})")
        plan = [(3000, evaluate), (3100, esc)]
    elif name == "edge":
        # No bright line along the lower edge of the picture
        def look():
            panel_height = int(panel.property("height"))

            def judge(image):
                def brightness(px, py):
                    colour = image.pixelColor(px, py)
                    return max(colour.red(), colour.green(), colour.blue())
                columns = [int(image.width() * f) for f in (0.05, 0.26, 0.5, 0.73, 0.94)]
                lines = [px for px in columns
                         if max(brightness(px, panel_height - 1), brightness(px, panel_height - 2))
                         > brightness(px, panel_height - 8) + 25]
                check(not lines, "lower edge: no bright line" + (f" - found at x = {lines}" if lines else ""))
            grab(judge)
        plan = [(1500, look), (2200, esc)]
    elif name == "enter":
        plan = [(150, enter), (900, lambda: nothing_happened("early Enter (< 0.5 s) is ignored")), (1000, enter)]
    elif name == "autorepeat":
        plan = [(900, lambda: enter(True)), (1200, lambda: nothing_happened("key auto repeat is ignored")), (1300, esc)]
    elif name == "esc":
        plan = [(900, esc)]
    elif name in ("short", "just-short"):
        # The shutdown threshold is a lower edge at 85 %, i.e. a drag of 35 % of the screen height
        distance = height / 12 if name == "short" else height / 3
        plan = [(900, lambda: drag(height * 0.25, distance)),
                (2800, at_rest),
                (2850, lambda: nothing_happened(f"dragged {distance:.0f} px")),
                (2900, esc)]
    elif name in ("long", "just-enough"):
        distance = height * (0.375 if name == "long" else 0.3583)
        plan = [(900, lambda: drag(height * 0.25, distance))]
    elif name in ("near", "near-up", "tiny"):
        # Released near the middle it still has to bounce: minimum swing 200 px, proportionally less below 24 px
        distance, direction = {"near": (60, 1), "near-up": (60, -1), "tiny": (12, 1)}[name]
        effective = max(distance, 200 * min(1, distance / 24))
        expected = 0.2975 * effective

        def pull():
            drag(height * (0.25 if direction > 0 else 0.4167), direction * distance)
            sampler.start()

        def evaluate():
            sampler.stop()
            mirrored = [(t, v * direction) for t, v in samples]  # overshoot is negative for both directions
            first = -min(v for _, v in mirrored)
            first_time = next(t for t, v in mirrored if v == -first)
            second = max((v for t, v in mirrored if t > first_time), default=0)
            check(0.8 * expected <= first <= 1.2 * expected,
                  f"{distance} px displacement: first overshoot {first:.0f} px (expected {expected:.0f})")
            check(second >= 0.05 * effective, f"second swing {second:.0f} px (at least {0.05 * effective:.0f})")
            at_rest()
        plan = [(900, pull), (3300, evaluate), (3350, esc)]
    elif name == "up":
        # Cancel threshold: lower edge at 15 % or higher; here it is at about 14 %
        distance = height * 0.3583
        start = height * 0.4167
        released = {}

        def pull():
            press(start)
            move(start - distance / 2)
            move(start - distance)

        def let_go():
            released["at"] = time.monotonic()
            release(start - distance)
        plan = [(900, pull),
                (1100, lambda: check(abs(offset() + distance) < 3, f"blind follows the drag upwards (offset {offset():.0f}, expected {-distance:.0f})")),
                (1200, let_go)]
        later_checks.append(lambda: check(record["closed_at"] is not None and record["closed_at"] - released.get("at", 0) < 1.3,
                                          "dragging up closes the panel"))
    elif name == "up-short":
        distance = height / 3  # lower edge at 16.7 %: not far enough, springs back
        closed_early = []

        def pull():
            drag(height * 0.4167, -distance)
            sampler.start()

        def evaluate():
            sampler.stop()
            over = max(v for _, v in samples)
            check(0.26 * distance <= over <= 0.34 * distance,
                  f"springs back: overshoot {over:.0f} px = {over / distance * 100:.0f} % (expected 26 to 34 %)")
            at_rest()
            check(record["closed_at"] is None and not closed_early, "not cancelled at 16.7 %")
        plan = [(900, pull), (3300, evaluate), (3350, esc)]
    elif name == "cover":
        # While pulling down the desktop must never show above the picture
        def opaque(label, points):
            def judge(image):
                holes = [p for p in points if image.pixelColor(*p).alpha() < 250]
                check(not holes, f"{label}: {len(points)} points covered" + (f" - HOLES at {holes}" if holes else ""))
            grab(judge)
        start = height * 0.25

        def half():
            check(abs(offset() - height * 0.25) < 2, f"half way: offset {offset():.0f} (expected {height * 0.25:.0f})")
            opaque("half way, upper half of the screen",
                   [(5, 5), (width // 2, 5), (width - 5, 5), (width // 2, height // 8), (width // 2, height // 5)])

        def full():
            check(abs(offset() - panel.property("height")) < 2, f"all the way: offset {offset():.0f} (maximum {panel.property('height'):.0f})")
            opaque("all the way, whole screen",
                   [(5, 5), (width - 5, 5), (5, height - 5), (width - 5, height - 5), (width // 2, height // 2), (width // 2, height - 5)])
        plan = [(900, lambda: (press(start), move(height * 0.375), move(height * 0.5))),
                (1100, half),
                (1500, lambda: (move(height * 0.75), move(height * 0.958))),
                (1700, full),
                (2400, lambda: release(height * 0.958))]
    elif name == "spring":
        # Snapping back after a drag bounces like the initial drop: same spring, other distance
        distance = max(220, round(height * 0.2083))

        def pull():
            drag(height * 0.25, distance)
            sampler.start()

        def evaluate():
            sampler.stop()
            over = -min(v for _, v in samples)
            over_time = next(t for t, v in samples if v == -over)
            second = max((v for t, v in samples if t > over_time), default=0)
            check(0.26 * distance <= over <= 0.34 * distance,
                  f"first overshoot {over:.0f} px = {over / distance * 100:.0f} % (expected 26 to 34 %)")
            check(second >= 0.05 * distance, f"second swing {second:.0f} px (at least {0.05 * distance:.0f})")
            at_rest()
        plan = [(900, pull), (3300, evaluate), (3350, esc)]
    elif name in ("double-click", "double-click-early"):
        def double():
            click(height * 0.25)
            second_press(height * 0.25)
            release(height * 0.25)
        plan = [(900, double)]
        if name == "double-click-early":
            plan += [(1500, lambda: nothing_happened("a double click during the initial delay")), (1600, esc)]
    elif name in ("double-click-after-drag", "double-click-drag"):
        start = height * 0.25
        distance = height / 12
        if name == "double-click-after-drag":
            def act():  # a drag, then quickly pressing again: not a double click
                drag(start, distance)
                second_press(start)
                release(start)
        else:
            def act():  # a click, then pressing again in order to drag: not a double click either
                click(start)
                second_press(start)
                move(start + distance)
                release(start + distance)
        plan = [(900, act),
                (2800, at_rest),
                (2850, lambda: nothing_happened("a double click mixed with a drag")),
                (2900, esc)]
    elif name == "click-outside":
        plan = [(900, lambda: (press(height * 0.8), release(height * 0.8)))]
    elif name == "click-panel":
        plan = [(900, lambda: (press(height * 0.25), release(height * 0.25))),
                (1500, lambda: check(record["closed_at"] is None, "a click on the panel does not cancel")),
                (1550, lambda: nothing_happened("a click on the panel")),
                (1600, esc)]
    elif name == "second-screen":
        others = [w for w in windows if not w.property("primary")]

        def look():
            check(len(others) == len(app.screens()) - 1, f"one extra window per additional screen ({len(others)})")
            check(all(w.findChild(QObject, "scene") is None for w in others), "extra windows carry no blind")
            check(all(w.isVisible() and w.width() == w.screen().size().width() for w in others), "extra windows cover their screens")
            # screen() is where the compositor really put the window, not where it was asked to go
            used = [w.screen().name() for w in windows]
            check(sorted(used) == sorted(s.name() for s in app.screens()), f"every screen has its own window ({', '.join(used)})")
            check(win.screen().name() == app.screens()[0].name(), f"the blind is on the first screen ({win.screen().name()})")

        def click():
            press(100, 100, others[0])
            release(100, 100, others[0])
        plan = [(900, look), (1000, click)]
    else:
        print(f"unknown scenario: {name}")
        return 2

    # Most scenarios start once the initial drop is over; their times count from there, minus 600 ms.
    # "drop" measures the drop itself and for the Enter scenarios the point in time is the test.
    from_start = name in ("drop", "enter", "autorepeat")
    done = []

    def schedule(delay, function):
        # precise timers and one step at a time: coarse Qt timers may otherwise fire in the wrong order
        QTimer.singleShot(max(0, int(delay)), Qt.TimerType.PreciseTimer, function)

    def step(index):
        try:
            plan[index][1]()
        except Exception as error:  # noqa: BLE001 (an unhandled exception would abort the whole process)
            check(False, f"step {index + 1} raised {error!r}")
            app.quit()
            return
        done.append(index)
        if index + 1 < len(plan):
            schedule(plan[index + 1][0] - plan[index][0], lambda: step(index + 1))

    if from_start:
        schedule(plan[0][0], lambda: step(0))
    else:
        waiting = QTimer()
        waiting.setInterval(25)

        def drop_over():
            if scene.property("moving") is False:
                waiting.stop()
                schedule(plan[0][0] - 600, lambda: step(0))
        waiting.timeout.connect(drop_over)
        waiting.start()
    schedule(12000, app.quit)  # emergency brake
    app.exec()

    for late in later_checks:
        late()
    check(len(done) == len(plan), f"all {len(plan)} steps ran ({len(done)})")
    check(all(done_ for _, done_ in grabs), f"all {len(grabs)} pictures were taken")
    expected = 1 if name in EXPECT_SHUTDOWN else 0
    check(record["shutdowns"] == expected, f"shutdown requested {record['shutdowns']}x (expected {expected}x)")
    check(record["closed_at"] is not None, "program closed itself")

    passed = all(ok for ok, _ in checks)
    disturbed = not passed and bool(watch.real)
    head = "OK" if passed else (f"DISTURBED by real input ({', '.join(watch.real)})" if disturbed else "FAIL")
    print(f"{name}: {head}")
    for ok, text in checks:
        print(f"   {'✓' if ok else '✗'} {text}")
    del engine
    return 0 if passed else (DISTURBED if disturbed else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(run_all() if sys.argv[1] == "all" else run_one(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
