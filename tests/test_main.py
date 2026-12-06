from unittest.mock import MagicMock, patch

from PyQt6 import QtCore, QtGui

from beeref.__main__ import (
    BeeRefMainWindow,
    ErrorNotifier,
    handle_uncaught_exception,
    main,
)
from beeref.assets import BeeAssets
from beeref.view import BeeGraphicsView


@patch("PyQt6.QtWidgets.QWidget.show")
def test_beeref_mainwindow_init(show_mock, qapp):
    window = BeeRefMainWindow(qapp)
    assert window.windowTitle() == "BeeRef"
    assert BeeAssets().logo == BeeAssets().logo
    assert window.windowIcon()
    assert window.contentsMargins() == QtCore.QMargins(0, 0, 0, 0)
    assert isinstance(window.view, BeeGraphicsView)
    show_mock.assert_called()


@patch("beeref.view.BeeGraphicsView.open_from_file")
def test_beerefapplication_fileopenevent(open_mock, qapp, main_window):
    event = MagicMock()
    event.type.return_value = QtCore.QEvent.Type.FileOpen
    event.file.return_value = "test.bee"
    assert qapp.event(event) is True
    open_mock.assert_called_once_with("test.bee")


@patch(
    "beeref.view.BeeGraphicsView.get_confirmation_unsaved_changes", return_value=False
)
def test_close_when_unsaved_changes_not_confirmed(confirm_mock, main_window):
    event = QtGui.QCloseEvent()
    main_window.closeEvent(event)
    confirm_mock.assert_called_once()
    assert event.isAccepted() is False


@patch(
    "beeref.view.BeeGraphicsView.get_confirmation_unsaved_changes", return_value=True
)
def test_close_when_unsaved_changes_confirmed(confirm_mock, main_window):
    event = QtGui.QCloseEvent()
    main_window.closeEvent(event)
    confirm_mock.assert_called_once()
    assert event.isAccepted() is True
    assert main_window.view.settings.value("MainWindow/geometry")


@patch("beeref.__main__.BeeRefApplication")
@patch("beeref.__main__.CommandlineArgs")
@patch("beeref.config.BeeSettings.on_startup")
def test_main(startup_mock, args_mock, app_mock, qapp):
    app_mock.return_value = qapp
    args_mock.return_value.filename = None
    args_mock.return_value.loglevel = "WARN"
    args_mock.return_value.debug_raise_error = ""

    with patch.object(qapp, "exec") as exec_mock:
        main()
        exec_mock.assert_called_once_with()

    args_mock.assert_called_once_with(with_check=True)
    startup_mock.assert_called()


@patch("beeref.widgets.BeeNotification")
@patch("PyQt6.QtWidgets.QApplication.quit")
def test_handle_uncaught_exception_notifies_and_keeps_running(
    quit_mock, notification_mock, main_window
):
    with patch("beeref.__main__.error_notifier", ErrorNotifier(main_window)):
        handle_uncaught_exception(ZeroDivisionError, ZeroDivisionError("oops"), None)
        handle_uncaught_exception(ValueError, ValueError("again"), None)
    quit_mock.assert_not_called()
    notification_mock.assert_called_once()
    view, msg = notification_mock.call_args.args
    assert view is main_window.view
    assert "ZeroDivisionError: oops" in msg


@patch("PyQt6.QtWidgets.QApplication.quit")
def test_handle_uncaught_exception_quits_on_keyboard_interrupt(quit_mock, main_window):
    with patch("beeref.__main__.error_notifier", ErrorNotifier(main_window)):
        handle_uncaught_exception(KeyboardInterrupt, KeyboardInterrupt(), None)
    quit_mock.assert_called_once_with()


@patch("PyQt6.QtWidgets.QApplication.quit")
def test_handle_uncaught_exception_quits_before_main_window_exists(quit_mock, qapp):
    with patch("beeref.__main__.error_notifier", None):
        handle_uncaught_exception(ValueError, ValueError("early"), None)
    quit_mock.assert_called_once_with()
