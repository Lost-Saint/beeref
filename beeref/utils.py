import re
from collections import OrderedDict
from collections.abc import Mapping

from PyQt6 import QtCore, QtGui, QtWidgets

from beeref.constants import Color


def clipboard() -> QtGui.QClipboard:
    clipboard = QtWidgets.QApplication.clipboard()
    if clipboard is None:
        raise RuntimeError("Clipboard is unavailable without a QApplication")
    return clipboard


def create_palette_from_dict(conf: Mapping[str, Color]) -> QtGui.QPalette:
    """Create a palette from a config dictionary. Keys are a string of
    'ColourGroup:ColorRole' and values are a (r, g, b) tuple. E.g:
    {
        'Active:WindowText': (80, 100, 0),
        ...
    }

    Colors from the Active group will automatically be applied to the
    Inactive group as well. Unknown color groups will be ignored.
    """

    palette = QtGui.QPalette()
    for key, value in conf.items():
        group, role = key.split(":")
        if hasattr(QtGui.QPalette.ColorGroup, group):
            palette.setColor(
                getattr(QtGui.QPalette.ColorGroup, group),
                getattr(QtGui.QPalette.ColorRole, role),
                QtGui.QColor(*value),
            )
            if group == "Active":
                # Also set the Inactive colour group.
                palette.setColor(
                    QtGui.QPalette.ColorGroup.Inactive,
                    getattr(QtGui.QPalette.ColorRole, role),
                    QtGui.QColor(*value),
                )

    return palette


def get_rect_from_points(
    point1: QtCore.QPointF, point2: QtCore.QPointF
) -> QtCore.QRectF:
    """Constructs a QRectF from the given QPointF. The points can be *any*
    two opposing corners of the rectangle."""

    topleft = QtCore.QPointF(min(point1.x(), point2.x()), min(point1.y(), point2.y()))
    bottomright = QtCore.QPointF(
        max(point1.x(), point2.x()), max(point1.y(), point2.y())
    )
    return QtCore.QRectF(topleft, bottomright)


def round_to(number: float, base: float) -> float:
    """Rounds to the given base.

    E.g. with ``base=5`` round to the nearest number divisible by 5.
    """

    return base * round(number / base)


def get_file_extension_from_format(formatstr: str) -> str:
    """Extracts the first file extension from a Qt file dialog format,
    e.g. 'JPEG (*.jpg *.jpeg)' yields 'jpg'.
    """

    match = re.match(r".* \((.*)\)", formatstr)
    if match is None:
        raise ValueError("Invalid file dialog format")
    extensions = match.groups()[0]
    ext = extensions.split()[0]
    return ext.removeprefix("*.")


def qcolor_to_hex(color: QtGui.QColor) -> str:
    """Returns the QColor as a hex represenation string:
    #RRGGBBAA if the color has transparencey, otherwise #RRGGBB.
    """

    if color.alpha() == 255:
        return color.name()

    # The name method can only do HexRgb and HexArgb, not HexRgba, so
    # we have to do this ourselves:
    rgb = color.name()
    alpha = hex(color.alpha()).removeprefix("0x")
    return f"{rgb}{alpha}"


class ActionList(OrderedDict):
    def __init__(self, actions):
        super().__init__()
        for action in actions:
            self[action.id] = action

    def __getitem__(self, key):
        if isinstance(key, int):
            key = list(self.keys())[key]
        return super().__getitem__(key)
