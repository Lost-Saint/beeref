import logging
import logging.handlers
import os.path
from typing import cast

from PyQt6 import QtCore

TRACE_LEVEL = 5


class BeeLogger(logging.Logger):
    def __init__(self, name, level=logging.NOTSET):
        super().__init__(name, level)
        logging.addLevelName(TRACE_LEVEL, "TRACE")

    def trace(self, msg, *args, **kwargs):
        self.log(TRACE_LEVEL, msg, *args, **kwargs)


logging.setLoggerClass(BeeLogger)


def get_logger(name: str) -> BeeLogger:
    """Get a BeeLogger after installing BeeRef's logger class."""
    return cast(BeeLogger, logging.getLogger(name))


class BeeRotatingFileHandler(logging.handlers.RotatingFileHandler):
    """RotatingFileHandler that creates log directory if necessary."""

    def __init__(self, filename, **kwargs):
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        super().__init__(filename, **kwargs)


qtlogger = logging.getLogger("Qt")


def qt_message_handler(mode, context, message):
    logfuncs = {
        QtCore.QtMsgType.QtDebugMsg: qtlogger.debug,
        QtCore.QtMsgType.QtInfoMsg: qtlogger.info,
        QtCore.QtMsgType.QtWarningMsg: qtlogger.warning,
        QtCore.QtMsgType.QtCriticalMsg: qtlogger.critical,
        QtCore.QtMsgType.QtFatalMsg: qtlogger.fatal,
    }
    if context and (context.file or context.line or context.function):
        message = (
            f"{message}: File {context.file}, line {context.line}, "
            f"in {context.function}"
        )

    logfuncs[mode](message)
