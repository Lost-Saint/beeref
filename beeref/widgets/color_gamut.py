import logging
import math

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

logger = logging.getLogger(__name__)


class GamutPainterThread(QtCore.QThread):
    """Dedicated thread for drawing the gamut image."""

    finished = QtCore.pyqtSignal(QtGui.QImage, arguments=[])
    radius = 250

    def __init__(self, gamut_widget: GamutWidget, item):
        super().__init__()
        self.item = item
        self.gamut_widget = gamut_widget

    def run(self):
        logger.debug("Start drawing gamut image...")
        self.image = QtGui.QImage(
            QtCore.QSize(2 * self.radius, 2 * self.radius),
            QtGui.QImage.Format.Format_ARGB32,
        )
        self.image.fill(QtGui.QColor(0, 0, 0, 0))

        painter = QtGui.QPainter(self.image)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setBrush(QtGui.QBrush(QtGui.QColor(0, 0, 0)))
        painter.setPen(Qt.PenStyle.NoPen)
        center = QtCore.QPoint(self.radius, self.radius)
        painter.drawEllipse(center, self.radius, self.radius)
        logger.debug(f"Threshold: {self.gamut_widget.threshold}")

        for (hue, saturation), count in self.item.color_gamut.items():
            if count < self.gamut_widget.threshold:
                continue
            hypotenuse = saturation / 255 * self.radius
            angle = math.radians(-90 - hue)
            x = int(math.sin(angle) * hypotenuse) + center.x()
            y = int(math.cos(angle) * hypotenuse) + center.y()
            color = QtGui.QColor()
            color.setHsv(hue, saturation, 255)
            painter.setBrush(QtGui.QBrush(color))
            painter.drawEllipse(QtCore.QPoint(x, y), 3, 3)

        logger.debug("Finished drawing gamut image.")
        self.finished.emit(self.image)


class GamutWidget(QtWidgets.QWidget):
    def __init__(self, parent: GamutDialog, item):
        super().__init__(parent)
        self.dialog = parent
        self.item = item
        self.image = None
        self.worker = GamutPainterThread(self, item)
        self.worker.finished.connect(self.on_gamut_finished)
        self.worker.start()

    @property
    def threshold(self):
        return self.dialog.threshold_input.value()

    def on_gamut_finished(self, image):
        logger.debug("Gamut image update received")
        self.image = image
        self.update()

    def minimumSizeHint(self):
        return QtCore.QSize(200, 200)

    def update_values(self):
        self.worker.start()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform)
        if self.image:
            size = min(self.size().width(), self.size().height())
            x = max((self.size().width() - size) / 2, 0)
            y = max((self.size().height() - size) / 2, 0)
            painter.drawImage(QtCore.QRectF(x, y, size, size), self.image)
        else:
            painter.drawText(10, 20, "Counting pixels...")


class GamutDialog(QtWidgets.QDialog):
    def __init__(self, parent, item):
        super().__init__(parent)
        self.item = item
        self.setWindowTitle("Color Gamut")

        # The input controls on the right
        controls_layout = QtWidgets.QVBoxLayout()

        label = QtWidgets.QLabel("Threshold:", self)
        controls_layout.addWidget(label)
        self.threshold_input = QtWidgets.QSlider(self)
        self.threshold_input.setRange(0, 500)
        self.threshold_input.setValue(20)
        self.threshold_input.setTracking(False)
        self.threshold_input.valueChanged.connect(self.on_value_changed)
        controls_layout.addWidget(
            self.threshold_input, alignment=Qt.AlignmentFlag.AlignHCenter
        )

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Close
        )
        buttons.rejected.connect(self.reject)

        controls_layout.addWidget(buttons)

        # The gamut display
        layout = QtWidgets.QHBoxLayout()
        self.setLayout(layout)
        self.gamut_widget = GamutWidget(self, item)
        layout.addWidget(self.gamut_widget, stretch=1)

        layout.addLayout(controls_layout, stretch=0)
        self.show()

    def on_value_changed(self, value):
        self.gamut_widget.update_values()
