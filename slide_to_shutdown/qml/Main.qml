// SPDX-FileCopyrightText: 2026 mpvd
// SPDX-License-Identifier: GPL-3.0-or-later
//
// One window per screen: the first (primary) screen gets the blind with picture, gestures and keyboard,
// every other screen only gets an invisible area that cancels on click.
import QtQuick
import QtQuick.Window
import QtQml
import org.kde.layershell as LayerShell

Instantiator {
    model: Qt.application.screens

    delegate: Window {
        id: win
        required property var modelData
        required property int index
        readonly property bool primary: index === 0

        screen: modelData
        title: "Slide to Shutdown"
        color: "transparent"
        flags: Qt.FramelessWindowHint
        visible: false
        // The layer shell properties have to be set before the window is shown
        Component.onCompleted: {
            // layer-shell-qt 6.6 ignores Window.screen: without this, all windows end up on one screen.
            // Older versions do not have the property and follow Window.screen.
            if (LayerShell.Window.screen !== undefined)
                LayerShell.Window.screen = backend.screenByName(modelData.name)
            visible = true
        }

        LayerShell.Window.scope: "slide-to-shutdown"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                                   | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: primary ? LayerShell.Window.KeyboardInteractivityExclusive
                                                         : LayerShell.Window.KeyboardInteractivityNone

        Connections {
            target: backend
            function onHideAll() { win.visible = false }
        }

        Loader {
            anchors.fill: parent
            focus: true
            sourceComponent: win.primary ? blind : dismissArea
        }
        Component {
            id: blind
            Blind { hostWindow: win }
        }
        Component {
            id: dismissArea
            MouseArea { onClicked: backend.requestCancel() }
        }
    }
}
