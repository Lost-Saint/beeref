import logging
from importlib.resources import files as rsc_files

from PyQt6 import QtGui, QtWidgets

logger = logging.getLogger(__name__)


class BeeAssets:
    _instance = None
    PATH = rsc_files("beeref.assets")

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls, *args, **kwargs)
            cls._instance.on_new()
        return cls._instance

    def on_new(self):
        logger.debug(f"Assets path: {self.PATH}")

        self.logo = QtGui.QIcon(str(self.PATH.joinpath("logo.png")))
        assert self.logo.isNull() is False
        self.cursor_rotate = self.cursor_from_image("cursor_rotate.png", (20, 20))
        self.cursor_flip_h = self.cursor_from_image("cursor_flip_h.png", (20, 20))
        self.cursor_flip_v = self.cursor_from_image("cursor_flip_v.png", (20, 20))

    def cursor_from_image(self, filename, hotspot):
        app = QtWidgets.QApplication.instance()
        scaling = app.primaryScreen().devicePixelRatio()
        img = QtGui.QImage(str(self.PATH.joinpath(filename)))
        assert img.isNull() is False
        pixmap = QtGui.QPixmap.fromImage(img)
        pixmap.setDevicePixelRatio(scaling)
        return QtGui.QCursor(
            pixmap, int(hotspot[0] / scaling), int(hotspot[1] / scaling)
        )
