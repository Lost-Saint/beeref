from collections.abc import Sequence

from PyQt6 import QtCore, QtGui, QtWidgets

lazy from beeref.items import BeeItem, BeePixmapItem, BeeTextItem
lazy from beeref.scene import BeeGraphicsScene
lazy from beeref.selection import BaseItemMixin


class InsertItems(QtGui.QUndoCommand):
    def __init__(
        self,
        scene: BeeGraphicsScene,
        items: Sequence[BeeItem],
        position: QtCore.QPointF | None = None,
        ignore_first_redo=False,
    ):
        super().__init__("Insert items")
        self.scene = scene
        self.items = items
        self.position = position
        self.ignore_first_redo = ignore_first_redo

    def redo(self):
        if self.ignore_first_redo:
            self.ignore_first_redo = False
            return

        self.scene.deselect_all_items()
        if self.position is not None:
            self.old_positions = []
            rect = self.scene.itemsBoundingRect(items=self.items)
            for item in self.items:
                self.old_positions.append(item.pos())
                item.setPos(item.pos() + self.position - rect.center())
        for item in self.items:
            self.scene.addItem(item)
            item.setSelected(True)
            item.bring_to_front()

    def undo(self):
        self.scene.deselect_all_items()
        for item in self.items:
            self.scene.removeItem(item)
        if self.position is not None:
            for item, pos in zip(self.items, self.old_positions, strict=True):
                item.setPos(pos)


class DeleteItems(QtGui.QUndoCommand):
    def __init__(self, scene: BeeGraphicsScene, items: Sequence[BeeItem]):
        super().__init__("Delete items")
        self.scene = scene
        self.items = items

    def redo(self):
        for item in self.items:
            self.scene.removeItem(item)

    def undo(self):
        self.scene.deselect_all_items()
        for item in self.items:
            item.setSelected(True)
            self.scene.addItem(item)


class MoveItemsBy(QtGui.QUndoCommand):
    def __init__(
        self,
        items: Sequence[QtWidgets.QGraphicsItem],
        delta: QtCore.QPointF,
        ignore_first_redo=False,
    ):
        super().__init__("Move items")
        self.items = items
        self.delta = delta
        self.ignore_first_redo = ignore_first_redo

    def redo(self):
        if self.ignore_first_redo:
            self.ignore_first_redo = False
            return
        for item in self.items:
            item.moveBy(self.delta.x(), self.delta.y())

    def undo(self):
        for item in self.items:
            item.moveBy(-self.delta.x(), -self.delta.y())


class ScaleItemsBy(QtGui.QUndoCommand):
    """Scale items by a given factor around the given anchor."""

    def __init__(
        self,
        items: Sequence[BaseItemMixin],
        factor: float,
        anchor: QtCore.QPointF,
        ignore_first_redo=False,
    ):
        super().__init__("Scale items")
        self.ignore_first_redo = ignore_first_redo
        self.items = items
        self.factor = factor
        self.anchor = anchor

    def redo(self):
        if self.ignore_first_redo:
            self.ignore_first_redo = False
            return
        for item in self.items:
            item.setScale(item.scale() * self.factor, item.mapFromScene(self.anchor))

    def undo(self):
        for item in self.items:
            item.setScale(item.scale() / self.factor, item.mapFromScene(self.anchor))


class RotateItemsBy(QtGui.QUndoCommand):
    """Rotate items by a given delta around the given anchor."""

    def __init__(
        self,
        items: Sequence[BaseItemMixin],
        delta: float,
        anchor: QtCore.QPointF,
        ignore_first_redo=False,
    ):
        super().__init__("Rotate items")
        self.ignore_first_redo = ignore_first_redo
        self.items = items
        self.delta = delta
        self.anchor = anchor

    def redo(self):
        if self.ignore_first_redo:
            self.ignore_first_redo = False
            return
        for item in self.items:
            item.setRotation(
                item.rotation() + self.delta * item.flip(),
                item.mapFromScene(self.anchor),
            )

    def undo(self):
        for item in self.items:
            item.setRotation(
                item.rotation() - self.delta * item.flip(),
                item.mapFromScene(self.anchor),
            )


class NormalizeItems(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem], scale_factors: Sequence[float]):
        super().__init__("Normalize items")
        self.items = items
        self.scale_factors = scale_factors

    def redo(self):
        self.old_scale_factors = []
        for item, factor in zip(self.items, self.scale_factors, strict=True):
            self.old_scale_factors.append(item.scale())
            item.setScale(item.scale() * factor, item.center)

    def undo(self):
        for item, factor in zip(self.items, self.old_scale_factors, strict=True):
            item.setScale(factor, item.center)


class FlipItems(QtGui.QUndoCommand):
    def __init__(
        self, items: Sequence[BaseItemMixin], anchor: QtCore.QPointF, vertical: bool
    ):
        super().__init__("Flip items")
        self.items = items
        self.anchor = anchor
        self.vertical = vertical

    def redo(self):
        for item in self.items:
            item.do_flip(self.vertical, item.mapFromScene(self.anchor))

    def undo(self):
        self.redo()


class ResetScale(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem]):
        super().__init__("Reset Scale")
        self.items = items

    def redo(self):
        self.old_scale_factors = []
        for item in self.items:
            self.old_scale_factors.append(item.scale())
            item.setScale(1, anchor=item.center)

    def undo(self):
        for item, scale_factor in zip(self.items, self.old_scale_factors, strict=True):
            item.setScale(scale_factor, anchor=item.center)


class ResetRotation(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem]):
        super().__init__("Reset Rotation")
        self.items = items

    def redo(self):
        self.old_rotations = []
        for item in self.items:
            self.old_rotations.append(item.rotation())
            item.setRotation(0, anchor=item.center)

    def undo(self):
        for item, rotation in zip(self.items, self.old_rotations, strict=True):
            item.setRotation(rotation, anchor=item.center)


class ResetFlip(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem]):
        super().__init__("Reset Flip")
        self.items = items

    def redo(self):
        self.old_flips = []
        for item in self.items:
            self.old_flips.append(item.flip())
            if item.flip() == -1:
                item.do_flip(anchor=item.center)

    def undo(self):
        for item, flip in zip(self.items, self.old_flips, strict=True):
            if flip == -1:
                item.do_flip(anchor=item.center)


class ResetCrop(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem]):
        super().__init__("Reset Crop")
        self.items = [item for item in items if isinstance(item, BeePixmapItem)]

    def redo(self):
        self.old_crops = []
        for item in self.items:
            self.old_crops.append(item.crop)
            item.reset_crop()

    def undo(self):
        for item, crop in zip(self.items, self.old_crops, strict=True):
            item.crop = crop


class ResetTransforms(QtGui.QUndoCommand):
    def __init__(self, items: Sequence[BeeItem]):
        super().__init__("Reset All Transformations")
        self.items = items

    def redo(self):
        self.old_values = []
        for item in self.items:
            values = {
                "scale": item.scale(),
                "rotation": item.rotation(),
                "flip": item.flip(),
            }
            if isinstance(item, BeePixmapItem):
                values["crop"] = item.crop
                item.reset_crop()
            self.old_values.append(values)

            item.setScale(1, anchor=item.center)
            item.setRotation(0, anchor=item.center)
            if item.flip() == -1:
                item.do_flip(anchor=item.center)

    def undo(self):
        for item, old in zip(self.items, self.old_values, strict=True):
            item.setScale(old["scale"], anchor=item.center)
            item.setRotation(old["rotation"], anchor=item.center)
            if old["flip"] == -1:
                item.do_flip(anchor=item.center)
            if isinstance(item, BeePixmapItem):
                item.crop = old["crop"]


class ArrangeItems(QtGui.QUndoCommand):
    def __init__(
        self,
        scene: BeeGraphicsScene,
        items: Sequence[BeeItem],
        positions: Sequence[QtCore.QPointF],
    ):
        super().__init__("Arrange items")
        self.scene = scene
        self.items = items
        self.positions = positions

    def redo(self):
        self.old_positions = []
        for item, pos in zip(self.items, self.positions, strict=True):
            self.old_positions.append(item.pos())
            orig_topleft = item.mapToScene(QtCore.QPointF(0, 0))
            rect_topleft = self.scene.itemsBoundingRect(items=[item]).topLeft()
            item.setPos(pos + orig_topleft - rect_topleft)

    def undo(self):
        for item, pos in zip(self.items, self.old_positions, strict=True):
            item.setPos(pos)


class CropItem(QtGui.QUndoCommand):
    def __init__(self, item: BeePixmapItem, crop: QtCore.QRectF):
        super().__init__("Crop item")
        self.item = item
        self.crop = crop

    def redo(self):
        self.old_crop = self.item.crop
        self.item.crop = self.crop

    def undo(self):
        self.item.crop = self.old_crop


class ChangeText(QtGui.QUndoCommand):
    def __init__(self, item: BeeTextItem, new_text: str, old_text: str):
        super().__init__("Change text")
        self.item = item
        self.new_text = new_text
        self.old_text = old_text

    def redo(self):
        self.item.setPlainText(self.new_text)

    def undo(self):
        self.item.setPlainText(self.old_text)


class ChangeOpacity(QtGui.QUndoCommand):
    """Change opacity on images."""

    def __init__(
        self, items: Sequence[BeeItem], opacity: float, ignore_first_redo=False
    ):
        super().__init__("Change Opacity")
        self.ignore_first_redo = ignore_first_redo
        self.items = [item for item in items if isinstance(item, BeePixmapItem)]
        self.opacity = opacity
        self.old_opacities = [item.opacity() for item in self.items]

    def redo(self):
        if self.ignore_first_redo:
            self.ignore_first_redo = False
            return

        for item in self.items:
            item.setOpacity(self.opacity)

    def undo(self):
        for item, opacity in zip(self.items, self.old_opacities, strict=True):
            item.setOpacity(opacity)


class ToggleGrayscale(QtGui.QUndoCommand):
    """Toggle grayscale mode on images."""

    def __init__(self, items: Sequence[BeeItem], grayscale: bool):
        super().__init__("Toggle Grayscale")
        self.items = [item for item in items if isinstance(item, BeePixmapItem)]
        self.grayscale = grayscale
        self.old_grayscales = [item.grayscale for item in self.items]

    def redo(self):
        for item in self.items:
            item.grayscale = self.grayscale

    def undo(self):
        for item, grayscale in zip(self.items, self.old_grayscales, strict=True):
            item.grayscale = grayscale
