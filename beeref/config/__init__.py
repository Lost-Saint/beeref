"""Handling of command line args and Qt settings."""

import logging
import logging.config
import os.path

from PyQt6 import QtCore

from beeref import constants
from beeref.config.controls import KeyboardSettings  # noqa F401
from beeref.config.settings import (  # noqa F401
    BeeSettings,
    CommandlineArgs,
    settings_events,
)
from beeref.logging import qt_message_handler

logger = logging.getLogger(__name__)


def logfile_name():
    return os.path.join(
        os.path.dirname(BeeSettings().fileName()), f"{constants.APPNAME}.log"
    )


logging_conf = {
    "version": 1,
    "formatters": {
        "verbose": {
            "format": ("{asctime} {name} {process:d} {thread:d} {message}"),
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
            "level": CommandlineArgs().loglevel,
        },
        "file": {
            "class": "beeref.logging.BeeRotatingFileHandler",
            "formatter": "verbose",
            "filename": logfile_name(),
            "maxBytes": 1024 * 1000,  # 1MB
            "backupCount": 1,
            "level": "DEBUG",
            "delay": True,
        },
    },
    "loggers": {
        "beeref": {
            "handlers": ["console", "file"],
            "level": "TRACE",
            "propagate": False,
        },
        "Qt": {
            "handlers": ["console", "file"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
    "root": {
        "handlers": ["console", "file"],
        "level": "DEBUG",
    },
}

logging.config.dictConfig(logging_conf)

# Redirect Qt logging to Python logger:
QtCore.qInstallMessageHandler(qt_message_handler)
