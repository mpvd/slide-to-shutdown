// SPDX-FileCopyrightText: 2026 mpvd
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The blind: a screen-high picture hanging from the lower edge of a half-screen panel. At rest its
// upper half sticks out above the screen, so the desktop never shows above it while it is dragged.
//   drag down far enough, Enter, or double click the blind -> shut down
//   drag up far enough, Esc, or click next to the panel    -> cancel
//   let go anywhere in between                             -> it springs back
import QtQuick
import "Spring.js" as Spring

Item {
    id: scene
    objectName: "scene"
    required property var hostWindow
    focus: true

    // State
    property bool started: false          // the drop from the top has begun
    property bool firstFrameShown: false  // the window has presented a first frame
    readonly property bool imageReady: wallpaperImage.status !== Image.Loading  // loaded, or there is none
    property bool finished: false         // shutting down or cancelling is already under way
    property bool armed: false            // Enter and double click only count a moment after the panel appeared

    // Gesture thresholds: where the lower edge of the picture has to be on release,
    // as a fraction of the screen height (rest position = 0.5). Offsets are relative to the rest position.
    readonly property real shutdownOffset: height * backend.config.shutdownThreshold - panel.height
    readonly property real cancelOffset: height * backend.config.cancelThreshold - panel.height  // negative
    readonly property real maxOffset: Math.max(1, height - panel.height)  // everything is covered
    readonly property real minOffset: -panel.height                       // lower edge at the top

    // Spring: the same damped oscillation for the drop from the top and for snapping back
    readonly property real springDamping: backend.config.springDamping
    readonly property real springFrequency: 9.5                          // rad/s, larger = faster
    readonly property real springDuration: Spring.settleDuration(springDamping, springFrequency)  // ms
    // Small displacements: a spring with a linear swing would overshoot by only 6 px from 20 px away and
    // look heavily damped. So it behaves as if it came from a swing of at least springMinDistance and starts
    // at the matching point of that swing, with its momentum. Below springRamp the minimum shrinks
    // proportionally, so that a shaky mouse does not cause a big swing.
    readonly property real springMinDistance: 200                        // px
    readonly property real springRamp: 24                                // px
    property real springProgress: 0                                      // 0 to 1
    property real springAmplitude: 0                                     // px, with sign
    property real springStartTime: 0                                     // seconds into the oscillation
    readonly property bool moving: !started || springAnimation.running

    // Darkening of the desktop: fades in with the panel and out again while it is pulled down
    readonly property real dim: panel.height <= 0 ? 0
        : 0.4 * Math.min(1, Math.max(0, (panel.offset + panel.height) / panel.height))
              * (1 - Math.min(1, Math.max(0, panel.offset / maxOffset)))

    onSpringProgressChanged: {
        if (!springAnimation.running) return
        var seconds = springStartTime + springProgress * (springDuration / 1000 - springStartTime)
        panel.offset = springAmplitude * Spring.value(seconds, springDamping, springFrequency)
    }

    // from: offset to spring back from (-panel.height for the initial drop)
    function startSpring(from) {
        stopSpring()
        var distance = Math.abs(from)
        var amplitude = Math.max(distance, springMinDistance * Math.min(1, distance / springRamp))
        springAmplitude = (from < 0 ? -1 : 1) * amplitude
        springStartTime = amplitude > distance
            ? Spring.timeForValue(distance / amplitude, springDamping, springFrequency) : 0
        springProgress = 0
        panel.offset = from
        springAnimation.start()
    }
    function stopSpring() { springAnimation.stop() }

    // The drop only starts once it can be seen: size known, a first frame shown, picture loaded.
    // Otherwise it runs invisibly (or from 0 to 0) and the blind just "appears" in the middle.
    // force: emergency exit in case one of the conditions never comes true.
    function maybeStart(force) {
        if (started) return
        if (hostWindow.height <= 0 || panel.height <= 0) return
        if (!force && !(firstFrameShown && imageReady)) return
        started = true
        startSpring(-panel.height)
    }
    function accept() {
        if (finished) return
        finished = true
        stopSpring()
        acceptAnimation.start()
    }
    function dismiss() {
        if (finished) return
        finished = true
        stopSpring()
        dismissAnimation.from = panel.offset
        dismissAnimation.start()
    }
    function release() {
        if (finished) return
        if (panel.offset >= shutdownOffset) accept()
        else if (panel.offset <= cancelOffset) dismiss()
        else if (Math.abs(panel.offset) > 0.5) startSpring(panel.offset)
    }

    Component.onCompleted: forceActiveFocus()

    Connections {
        target: backend
        function onCancelRequested() { scene.dismiss() }
    }
    Connections {
        target: scene.hostWindow
        function onHeightChanged() {
            // Only start once the window has the full size of the screen
            var host = scene.hostWindow
            if (host.height >= host.screen.height && host.width >= host.screen.width) scene.maybeStart(false)
        }
        function onFrameSwapped() {
            // First presented frame: wait a moment until the compositor really shows the surface
            if (!scene.firstFrameShown && !firstFrameDelay.running) firstFrameDelay.start()
        }
    }
    Connections { target: panel; function onHeightChanged() { scene.maybeStart(false) } }
    Connections { target: wallpaperImage; function onStatusChanged() { scene.maybeStart(false) } }
    Timer { id: firstFrameDelay; interval: 80; onTriggered: { scene.firstFrameShown = true; scene.maybeStart(false) } }
    Timer { interval: 900; running: true; onTriggered: scene.maybeStart(true) }
    Timer { interval: backend.config.enterDelayMs; running: true; onTriggered: scene.armed = true }
    // A forgotten panel closes itself
    Timer { id: idleTimer; interval: backend.config.idleTimeoutMs; running: true; onTriggered: scene.dismiss() }

    Keys.onPressed: (event) => {
        if (event.key === Qt.Key_Escape) {
            backend.requestCancel()
            event.accepted = true
        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            // Only a fresh key press after a short delay, never an auto repeat: otherwise the Enter
            // used to launch the program would shut down right away
            if (scene.armed && !event.isAutoRepeat) scene.accept()
            event.accepted = true
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: scene.dim
    }

    // A click on the desktop (anywhere outside the panel) cancels
    MouseArea {
        anchors.fill: parent
        onClicked: backend.requestCancel()
    }

    Item {
        id: panel
        objectName: "panel"
        width: scene.width
        height: Math.round(scene.height / 2)
        property real offset: -100000  // off screen until the drop starts
        y: offset

        // The fabric of the blind: as high as the screen, hanging from the lower edge of the panel.
        // Dragging and clicking work on the whole fabric.
        Item {
            id: fabric
            anchors.bottom: parent.bottom
            width: parent.width
            height: scene.height
            clip: true

            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#2d3f55" }
                    GradientStop { position: 1.0; color: "#0e1620" }
                }
            }
            Image {
                id: wallpaperImage
                anchors.fill: parent
                source: backend.wallpaper
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: Math.round(scene.hostWindow.screen.width * scene.hostWindow.screen.devicePixelRatio)
                opacity: status === Image.Ready ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 250 } }
            }
            // Darkening towards the lower edge keeps the text readable
            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: panel.height
                gradient: Gradient {
                    GradientStop { position: 0.4; color: "#00000000" }
                    GradientStop { position: 1.0; color: "#b8000000" }
                }
            }

            MouseArea {
                anchors.fill: parent
                property real startY: 0
                property real startOffset: 0
                property bool dragged: false           // the current press has turned into a drag
                property bool previousWasClick: false  // the press before it was a plain click
                property bool secondClick: false       // the current press completes a double click
                onPressed: (mouse) => {
                    if (scene.finished) return
                    idleTimer.restart()
                    scene.stopSpring()
                    startY = mapToItem(scene, mouse.x, mouse.y).y
                    startOffset = panel.offset
                    dragged = false
                    secondClick = false
                }
                onDoubleClicked: secondClick = previousWasClick
                onPositionChanged: (mouse) => {
                    if (!pressed || scene.finished) return
                    var distance = mapToItem(scene, mouse.x, mouse.y).y - startY
                    if (Math.abs(distance) > Qt.styleHints.startDragDistance) dragged = true
                    panel.offset = Math.min(scene.maxOffset, Math.max(scene.minOffset, startOffset + distance))
                }
                // A double click shuts down like Enter. It is judged on release, so that pressing again quickly
                // in order to drag the blind never counts.
                onReleased: {
                    previousWasClick = !dragged
                    if (secondClick && !dragged && scene.armed) scene.accept()
                    else scene.release()
                }
                onCanceled: if (!scene.finished && Math.abs(panel.offset) > 0.5) scene.startSpring(panel.offset)
            }
        }

        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 36
            width: parent.width - 64
            spacing: 14

            Canvas {
                id: arrow
                width: 48
                height: 24
                anchors.horizontalCenter: parent.horizontalCenter
                transform: Translate { id: arrowShift }
                onPaint: {
                    var context = getContext("2d")
                    context.reset()
                    context.strokeStyle = "white"
                    context.lineWidth = 4
                    context.lineCap = "round"
                    context.lineJoin = "round"
                    context.beginPath()
                    context.moveTo(5, 5)
                    context.lineTo(24, 19)
                    context.lineTo(43, 5)
                    context.stroke()
                }
                SequentialAnimation {
                    running: true
                    loops: Animation.Infinite
                    NumberAnimation { target: arrowShift; property: "y"; from: 0; to: 9; duration: 700; easing.type: Easing.InOutSine }
                    NumberAnimation { target: arrowShift; property: "y"; from: 9; to: 0; duration: 700; easing.type: Easing.InOutSine }
                }
            }
            Text {
                objectName: "dragHint"
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                text: backend.strings.drag_hint
                color: "white"
                font.pixelSize: 34
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                text: backend.strings.key_hint
                color: "#d9ffffff"
                font.pixelSize: 18
            }
        }

        Rectangle {
            visible: backend.testMode
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
            width: badgeText.width + 32
            height: badgeText.height + 14
            radius: 8
            color: "#d9c23b22"
            Text {
                id: badgeText
                anchors.centerIn: parent
                width: Math.min(implicitWidth, panel.width - 64)
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                text: backend.strings.test_badge
                color: "white"
                font.pixelSize: 18
                font.bold: true
            }
        }
    }

    // Only drives springProgress from 0 to 1; the position follows from the spring curve (see above)
    NumberAnimation {
        id: springAnimation
        target: scene
        property: "springProgress"
        from: 0
        to: 1
        // the remaining part of the oscillation, so that the speed is right
        duration: Math.max(200, scene.springDuration - scene.springStartTime * 1000)
        onFinished: panel.offset = 0
    }
    // The blind drops all the way (covering everything), fades out, then the computer shuts down
    SequentialAnimation {
        id: acceptAnimation
        NumberAnimation { target: panel; property: "offset"; to: scene.maxOffset; duration: 300; easing.type: Easing.OutCubic }
        NumberAnimation { target: scene; property: "opacity"; to: 0; duration: 150 }
        ScriptAction { script: backend.shutdown() }
    }
    NumberAnimation {
        id: dismissAnimation
        target: panel
        property: "offset"
        to: -panel.height
        duration: 200
        easing.type: Easing.InCubic
        onFinished: backend.quit()
    }
}
