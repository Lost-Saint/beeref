#!/usr/bin/env python3

import logging
import os
import platform
import signal
import sys

from PyQt6 import QtCore, QtWidgets

from beeref import constants, widgets
from beeref.assets import BeeAssets
from beeref.config import BeeSettings, CommandlineArgs, logfile_name
from beeref.utils import create_palette_from_dict
from beeref.view import BeeGraphicsView

logger = logging.getLogger(__name__)


class BeeRefApplication(QtWidgets.QApplication):
    def event(self, event):
        if event.type() == QtCore.QEvent.Type.FileOpen:
            for widget in self.topLevelWidgets():
                if isinstance(widget, BeeRefMainWindow):
                    widget.view.open_from_file(event.file())
                    return True
            return False
        else:
            return super().event(event)


class BeeRefMainWindow(QtWidgets.QMainWindow):
    def __init__(self, app):
        super().__init__()
        app.setOrganizationName(constants.APPNAME)
        app.setApplicationName(constants.APPNAME)
        self.setWindowIcon(BeeAssets().logo)
        self.view = BeeGraphicsView(app, self)
        default_window_size = QtCore.QSize(500, 300)
        geom = self.view.settings.value("MainWindow/geometry")
        if geom is None:
            self.resize(default_window_size)
        else:
            if not self.restoreGeometry(geom):
                self.resize(default_window_size)
        self.setCentralWidget(self.view)
        self.show()

    def closeEvent(self, event):
        if not self.view.get_confirmation_unsaved_changes(
            "There are unsaved changes. Are you sure you want to quit?"
        ):
            event.ignore()
            return
        logger.info("User quit. Exiting...")
        geom = self.saveGeometry()
        self.view.settings.setValue("MainWindow/geometry", geom)
        event.accept()

    def __del__(self):
        del self.view


def safe_timer(timeout, func, *args, **kwargs):
    """Create a timer that is safe against garbage collection and
    overlapping calls.
    See: http://ralsina.me/weblog/posts/BB974.html
    """

    def timer_event():
        try:
            func(*args, **kwargs)
        finally:
            QtCore.QTimer.singleShot(timeout, timer_event)

    QtCore.QTimer.singleShot(timeout, timer_event)


def handle_sigint(signum, frame):
    logger.info("Received interrupt. Exiting...")
    QtWidgets.QApplication.quit()


class ErrorNotifier(QtCore.QObject):
    """Tells the user about unexpected errors without closing BeeRef, so
    unsaved work isn't lost.

    Errors can come from worker threads, so they are passed on via a signal
    to this object, which lives in the main thread.
    """

    error_raised = QtCore.pyqtSignal(str, arguments=[])
    MIN_INTERVAL_MS = 3000  # Don't stack notifications for repeating errors

    def __init__(self, window: BeeRefMainWindow):
        super().__init__(window)
        self.window = window
        self.last_shown = QtCore.QElapsedTimer()
        self.error_raised.connect(self.on_error_raised)

    def on_error_raised(self, msg: str):
        if self.last_shown.isValid() and (
            self.last_shown.elapsed() < self.MIN_INTERVAL_MS
        ):
            return
        self.last_shown.start()
        widgets.BeeNotification(self.window.view, msg)


error_notifier: ErrorNotifier | None = None


def handle_uncaught_exception(exc_type, exc, traceback):
    if issubclass(exc_type, KeyboardInterrupt) or error_notifier is None:
        logger.critical("Unhandled exception", exc_info=(exc_type, exc, traceback))
        QtWidgets.QApplication.quit()
        return
    logger.error("Unhandled exception", exc_info=(exc_type, exc, traceback))
    error_notifier.error_raised.emit(
        f"Something went wrong: {exc_type.__name__}: {exc}\n"
        "BeeRef is still running. Details are in the log file."
    )


sys.excepthook = handle_uncaught_exception


def main():
    logger.info(f"Starting {constants.APPNAME} version {constants.VERSION}")
    logger.debug("System: %s", " ".join(platform.uname()))
    logger.debug("Python: %s", platform.python_version())
    logger.debug("LD_LIBRARY_PATH: %s", os.environ.get("LD_LIBRARY_PATH"))
    settings = BeeSettings()
    logger.info(f"Using settings: {settings.fileName()}")
    logger.info(f"Logging to: {logfile_name()}")
    settings.on_startup()
    args = CommandlineArgs(with_check=True)  # Force checking
    assert not args.debug_raise_error, args.debug_raise_error

    os.environ["QT_DEBUG_PLUGINS"] = "1"
    global error_notifier
    try:
        app = BeeRefApplication(sys.argv)
        palette = create_palette_from_dict(constants.COLORS)
        app.setPalette(palette)
        bee = BeeRefMainWindow(app)
        error_notifier = ErrorNotifier(bee)

        signal.signal(signal.SIGINT, handle_sigint)
        # Repeatedly run python-noop to give the interpreter time to
        # handle signals
        safe_timer(50, lambda: None)

        app.exec()
        # Deleting the scene deselects its items, which would call
        # into the view while it's being torn down
        bee.view.scene.blockSignals(True)
        error_notifier = None
        del bee
        del app
        logger.debug("BeeRef closed")
    finally:
        error_notifier = None
        # Qt must not call back into Python while the interpreter shuts
        # down, or exiting hangs (e.g. after an error during startup)
        QtCore.qInstallMessageHandler(None)


if __name__ == "__main__":
    main()  # pragma: no cover
