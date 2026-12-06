import logging
from collections.abc import Callable, Sequence

from PyQt6 import QtCore

from beeref import commands
from beeref.fileio.errors import BeeFileIOError
from beeref.fileio.image import load_image
from beeref.fileio.sql import SQLiteIO, is_bee_file
from beeref.items import BeePixmapItem
lazy from beeref.scene import BeeGraphicsScene

__all__ = [
    "BeeFileIOError",
    "ThreadedIO",
    "is_bee_file",
    "load_bee",
    "load_images",
    "save_bee",
]

logger = logging.getLogger(__name__)


def load_bee(filename: str, scene: BeeGraphicsScene, worker: ThreadedIO | None = None):
    """Load BeeRef native file."""
    logger.info(f"Loading from file {filename}...")
    io = SQLiteIO(filename, scene, readonly=True, worker=worker)
    return io.read()


def save_bee(
    filename: str,
    scene: BeeGraphicsScene,
    create_new=False,
    worker: ThreadedIO | None = None,
):
    """Save BeeRef native file."""
    logger.info(f"Saving to file {filename}...")
    logger.debug(f"Create new: {create_new}")
    io = SQLiteIO(filename, scene, create_new, worker=worker)
    io.write()
    logger.info("End save")


def load_images(
    filenames: Sequence[str | QtCore.QUrl],
    pos: QtCore.QPointF,
    scene: BeeGraphicsScene,
    worker: ThreadedIO,
):
    """Add images to existing scene."""

    errors = []
    items = []
    worker.begin_processing.emit(len(filenames))
    for i, filename in enumerate(filenames):
        logger.info(f"Loading image from file {filename}")
        img, filename = load_image(filename)
        worker.progress.emit(i)
        if img.isNull():
            logger.info(f"Could not load file {filename}")
            errors.append(filename)
            continue

        item = BeePixmapItem(img, filename)
        item.set_pos_center(pos)
        scene.add_item_later({"item": item, "type": "pixmap"}, selected=True)
        items.append(item)
        if worker.canceled:
            break
        # Give main thread time to process items:
        worker.msleep(10)

    scene.undo_stack.push(commands.InsertItems(scene, items, ignore_first_redo=True))
    worker.finished.emit("", errors)


class ThreadedIO(QtCore.QThread):
    """Dedicated thread for loading and saving."""

    progress = QtCore.pyqtSignal(int, arguments=[])
    finished = QtCore.pyqtSignal(str, list, arguments=[])
    begin_processing = QtCore.pyqtSignal(int, arguments=[])
    user_input_required = QtCore.pyqtSignal(str, arguments=[])

    def __init__(self, func: Callable[..., object], *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.kwargs["worker"] = self
        self.canceled = False

    def run(self):
        self.func(*self.args, **self.kwargs)

    def on_canceled(self):
        self.canceled = True
