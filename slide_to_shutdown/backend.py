# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""The object the QML interface talks to (available there as "backend")."""

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlEngine


class Backend(QObject):
    cancelRequested = pyqtSignal()
    hideAll = pyqtSignal()
    shutdownAccepted = pyqtSignal()  # the user confirmed (also emitted in test mode)

    def __init__(self, settings, strings, wallpaper_url, test_mode, power, notify):
        super().__init__()
        self._settings = settings
        self._strings = dict(strings)
        self._wallpaper_url = wallpaper_url
        self._test_mode = test_mode
        self._power = power
        self._notify = notify

    @pyqtProperty(bool, constant=True)
    def testMode(self):
        return self._test_mode

    @pyqtProperty(str, constant=True)
    def wallpaper(self):
        return self._wallpaper_url

    @pyqtProperty("QVariantMap", constant=True)
    def strings(self):
        return self._strings

    @pyqtProperty("QVariantMap", constant=True)
    def config(self):
        return {
            "shutdownThreshold": self._settings.shutdown_threshold,
            "cancelThreshold": self._settings.cancel_threshold,
            "idleTimeoutMs": self._settings.idle_timeout * 1000,
            "enterDelayMs": self._settings.enter_delay_ms,
            "springDamping": self._settings.spring_damping,
        }

    @pyqtSlot(str, result=QObject)
    def screenByName(self, name):
        for screen in QGuiApplication.screens():
            if screen.name() == name:
                # Screens belong to Qt: QML must never garbage collect an object it got from a slot
                QQmlEngine.setObjectOwnership(screen, QQmlEngine.ObjectOwnership.CppOwnership)
                return screen
        return None

    @pyqtSlot()
    def requestCancel(self):
        self.cancelRequested.emit()

    @pyqtSlot()
    def quit(self):
        QGuiApplication.quit()

    @pyqtSlot()
    def shutdown(self):
        # Remove the panels first so that they do not cover a "save changes?" dialog
        self.hideAll.emit()
        QGuiApplication.processEvents()
        self.shutdownAccepted.emit()
        if self._test_mode:
            self._notify(self._strings["test_notification_title"], self._strings["test_notification_text"])
        else:
            error = self._power.run()
            if error:
                self._notify(self._strings["error_shutdown_title"], error)
        QGuiApplication.quit()
