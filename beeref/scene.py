import logging
import math
from collections.abc import Iterable, Iterator
from functools import partial
from queue import Queue
from typing import Literal, cast, overload

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt
lazy import rpack

from beeref import commands
from beeref.config import BeeSettings
from beeref.items import (
    BeeErrorItem,
    BeeItem,
    BeeItemMixin,
    BeePixmapItem,
    BeeTextItem,
    ItemRecord,
    PixmapData,
    SavedItem,
    TextData,
    is_saved_item,
    is_user_item,
    item_registry,
    sort_by_filename,
)
from beeref.selection import MultiSelectItem, RubberbandItem, SelectableMixin
lazy from beeref.view import BeeGraphicsView

logger = logging.getLogger(__name__)


class BeeGraphicsScene(QtWidgets.QGraphicsScene):
    cursor_changed = QtCore.pyqtSignal(QtGui.QCursor, arguments=[])
    cursor_cleared = QtCore.pyqtSignal(arguments=[])

    MOVE_MODE = 1
    RUBBERBAND_MODE = 2

    def __init__(self, undo_stack: QtGui.QUndoStack):
        super().__init__()
        self.active_mode = None
        self.undo_stack = undo_stack
        self.max_z = 0
        self.min_z = 0
        self.Z_STEP = 0.001
        self.selectionChanged.connect(self.on_selection_change)
        self.changed.connect(self.on_change)
        self.items_to_add: Queue[tuple[ItemRecord[PixmapData | TextData], bool]] = (
            Queue()
        )
        self.edit_item: BeeTextItem | None = None
        self.crop_item: BeePixmapItem | None = None
        self.settings = BeeSettings()
        self.snap_to_grid = False
        self.move_start_positions: dict[QtWidgets.QGraphicsItem, QtCore.QPointF] = {}
        self.internal_clipboard: list[BeeItem] = []
        self.clear()
        self._clear_ongoing = False

    @property
    def view(self) -> BeeGraphicsView:
        # BeeGraphicsView creates this scene and is the only view showing it
        return cast(BeeGraphicsView, self.views()[0])

    def clear(self):
        self._clear_ongoing = True
        super().clear()
        self.rubberband_item = RubberbandItem()
        self.multi_select_item = MultiSelectItem()
        self._clear_ongoing = False

    def addItem(self, item):
        logger.debug(f"Adding item {item}")
        super().addItem(item)

    def removeItem(self, item):
        logger.debug(f"Removing item {item}")
        super().removeItem(item)

    def cancel_active_modes(self):
        """Cancels ongoing crop modes, rubberband modes etc, if there are
        any.
        """
        self.cancel_crop_mode()
        self.end_rubberband_mode()

    def end_rubberband_mode(self):
        if self.rubberband_item.scene():
            logger.debug("Ending rubberband selection")
            self.removeItem(self.rubberband_item)
        self.active_mode = None

    def cancel_crop_mode(self):
        """Cancels an ongoing crop mode, if there is any."""
        if self.crop_item:
            self.crop_item.exit_crop_mode(confirm=False)

    def copy_selection_to_internal_clipboard(self):
        # Copy now, so that the clipboard survives a new scene and
        # later changes to the items don't change what gets pasted
        self.internal_clipboard = [
            item.create_copy() for item in self.selectedItems(user_only=True)
        ]

    def paste_from_internal_clipboard(self, position: QtCore.QPointF):
        copies = []
        for item in self.internal_clipboard:
            copy = item.create_copy()
            copies.append(copy)
        self.undo_stack.push(commands.InsertItems(self, copies, position))

    def raise_to_top(self):
        self.cancel_active_modes()
        items = self.selectedItems(user_only=True)
        z_values = (i.zValue() for i in items)
        delta = self.max_z + self.Z_STEP - min(z_values)
        logger.debug(f"Raise to top, delta: {delta}")
        for item in items:
            item.setZValue(item.zValue() + delta)

    def lower_to_bottom(self):
        self.cancel_active_modes()
        items = self.selectedItems(user_only=True)
        z_values = (i.zValue() for i in items)
        delta = self.min_z - self.Z_STEP - max(z_values)
        logger.debug(f"Lower to bottom, delta: {delta}")

        for item in items:
            item.setZValue(item.zValue() + delta)

    def normalize_width_or_height(self, mode: Literal["width", "height"]):
        """Scale the selected images to have the same width or height, as
        specified by ``mode``.

        :param mode: "width" or "height".
        """

        self.cancel_active_modes()
        values = []
        items = self.selectedItems(user_only=True)
        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            values.append(getattr(rect, mode)())
        if len(values) < 2:
            return
        avg = sum(values) / len(values)
        logger.debug(f"Calculated average {mode} {avg}")

        scale_factors = []
        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            scale_factors.append(avg / getattr(rect, mode)())
        self.undo_stack.push(commands.NormalizeItems(items, scale_factors))

    def normalize_height(self):
        """Scale selected images to the same height."""
        return self.normalize_width_or_height("height")

    def normalize_width(self):
        """Scale selected images to the same width."""
        return self.normalize_width_or_height("width")

    def normalize_size(self):
        """Scale selected images to the same size.

        Size meaning the area = widh * height.
        """

        self.cancel_active_modes()
        sizes = []
        items = self.selectedItems(user_only=True)
        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            sizes.append(rect.width() * rect.height())

        if len(sizes) < 2:
            return

        avg = sum(sizes) / len(sizes)
        logger.debug(f"Calculated average size {avg}")

        scale_factors = []
        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            scale_factors.append(math.sqrt(avg / rect.width() / rect.height()))
        self.undo_stack.push(commands.NormalizeItems(items, scale_factors))

    def arrange_default(self):
        default = self.settings.valueOrDefault("Items/arrange_default")
        MAPPING = {
            "optimal": self.arrange_optimal,
            "horizontal": self.arrange,
            "vertical": partial(self.arrange, vertical=True),
            "square": self.arrange_square,
        }

        MAPPING[default]()

    def arrange(self, vertical=False):
        """Arrange items in a line (horizontally or vertically)."""

        self.cancel_active_modes()

        items = sort_by_filename(self.selectedItems(user_only=True))
        if len(items) < 2:
            return

        gap = self.settings.valueOrDefault("Items/arrange_gap")
        center = self.get_selection_center()
        positions = []
        rects = [(self.itemsBoundingRect(items=[item]), item) for item in items]

        if vertical:
            rects.sort(key=lambda r: r[0].topLeft().y())
            sum_height = sum(rect.height() for rect, _ in rects)
            y = round(center.y() - sum_height / 2)
            for rect, _ in rects:
                positions.append(
                    QtCore.QPointF(round(center.x() - rect.width() / 2), y)
                )
                y += rect.height() + gap

        else:
            rects.sort(key=lambda r: r[0].topLeft().x())
            sum_width = sum(rect.width() for rect, _ in rects)
            x = round(center.x() - sum_width / 2)
            for rect, _ in rects:
                positions.append(
                    QtCore.QPointF(x, round(center.y() - rect.height() / 2))
                )
                x += rect.width() + gap

        self.undo_stack.push(
            commands.ArrangeItems(self, [item for _, item in rects], positions)
        )

    def arrange_optimal(self):
        self.cancel_active_modes()

        items = self.selectedItems(user_only=True)
        if len(items) < 2:
            return

        gap = self.settings.valueOrDefault("Items/arrange_gap")

        sizes = []
        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            sizes.append((round(rect.width() + gap), round(rect.height() + gap)))

        # The minimal area the items need if they could be packed optimally;
        # we use this as a starting shape for the packing algorithm
        min_area = sum(s[0] * s[1] for s in sizes)
        width = math.ceil(math.sqrt(min_area))

        positions = None
        while not positions:
            try:
                positions = rpack.pack(sizes, max_width=width, max_height=width)
            except rpack.PackingImpossibleError:
                width = math.ceil(width * 1.2)

        # We want the items to center around the selection's center,
        # not (0, 0)
        center = self.get_selection_center()
        bounds = rpack.bbox_size(sizes, positions)
        diff = center - QtCore.QPointF(bounds[0] / 2, bounds[1] / 2)
        positions = [QtCore.QPointF(*pos) + diff for pos in positions]

        self.undo_stack.push(commands.ArrangeItems(self, items, positions))

    def arrange_square(self):
        self.cancel_active_modes()
        max_width = 0
        max_height = 0
        gap = self.settings.valueOrDefault("Items/arrange_gap")
        items = sort_by_filename(self.selectedItems(user_only=True))

        if len(items) < 2:
            return

        for item in items:
            rect = self.itemsBoundingRect(items=[item])
            max_width = max(max_width, rect.width() + gap)
            max_height = max(max_height, rect.height() + gap)

        # We want the items to center around the selection's center,
        # not (0, 0)
        num_rows = math.ceil(math.sqrt(len(items)))
        center = self.get_selection_center()
        diff = center - num_rows / 2 * QtCore.QPointF(max_width, max_height)

        iter_items = iter(items)
        positions = []
        for j in range(num_rows):
            for i in range(num_rows):
                try:
                    item = next(iter_items)
                    rect = self.itemsBoundingRect(items=[item])
                    point = QtCore.QPointF(
                        i * max_width + (max_width - rect.width()) / 2,
                        j * max_height + (max_height - rect.height()) / 2,
                    )
                    positions.append(point + diff)
                except StopIteration:
                    break

        self.undo_stack.push(commands.ArrangeItems(self, items, positions))

    def flip_items(self, vertical=False):
        """Flip selected items."""
        self.cancel_active_modes()
        self.undo_stack.push(
            commands.FlipItems(
                self.selectedItems(user_only=True),
                self.get_selection_center(),
                vertical=vertical,
            )
        )

    def crop_items(self):
        """Crop selected item."""

        if self.crop_item:
            return
        if self.has_single_image_selection():
            item = self.selectedItems(user_only=True)[0]
            if isinstance(item, BeePixmapItem):
                item.enter_crop_mode()

    def sample_color_at(self, position: QtCore.QPointF) -> QtGui.QColor | None:
        item_at_pos = self.itemAt(position, self.view.transform())
        if isinstance(item_at_pos, BeeItemMixin):
            return item_at_pos.sample_color_at(position)

    def select_all_items(self):
        self.cancel_active_modes()
        path = QtGui.QPainterPath()
        path.addRect(self.itemsBoundingRect())
        # This is faster than looping through all items and calling setSelected
        self.setSelectionArea(path)

    def deselect_all_items(self):
        self.cancel_active_modes()
        self.clearSelection()

    def has_selection(self):
        """Checks whether there are currently items selected."""

        return bool(self.selectedItems(user_only=True))

    def has_single_selection(self):
        """Checks whether there's currently exactly one item selected."""

        return len(self.selectedItems(user_only=True)) == 1

    def has_multi_selection(self):
        """Checks whether there are currently more than one items selected."""

        return len(self.selectedItems(user_only=True)) > 1

    def has_single_image_selection(self):
        """Checks whether the current selection is a single image."""

        if self.has_single_selection():
            return self.selectedItems(user_only=True)[0].is_image
        return False

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            # Right-click invokes the context menu on the
            # GraphicsView. We don't need it here.
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self.event_start = event.scenePos()
            item_at_pos = self.itemAt(event.scenePos(), self.view.transform())

            if self.edit_item:
                if item_at_pos != self.edit_item:
                    self.edit_item.exit_edit_mode()
                else:
                    super().mousePressEvent(event)
                    return
            if self.crop_item:
                if item_at_pos != self.crop_item:
                    self.cancel_crop_mode()
                else:
                    super().mousePressEvent(event)
                    return
            if item_at_pos:
                self.active_mode = self.MOVE_MODE
            elif self.items():
                self.active_mode = self.RUBBERBAND_MODE

        super().mousePressEvent(event)
        if self.active_mode == self.MOVE_MODE:
            self.move_start_positions = {
                item: item.pos() for item in self.selectedItems()
            }

    def mouseDoubleClickEvent(self, event):
        self.cancel_active_modes()
        item = self.itemAt(event.scenePos(), self.view.transform())
        if isinstance(item, SelectableMixin):
            if not item.isSelected():
                item.setSelected(True)
            if isinstance(item, BeeTextItem) and item.is_editable:
                item.enter_edit_mode()
                self.mousePressEvent(event)
            else:
                self.view.fit_rect(
                    self.itemsBoundingRect(items=[item]), toggle_item=item
                )
            return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event):
        if self.active_mode == self.RUBBERBAND_MODE:
            if not self.rubberband_item.scene():
                logger.debug("Activating rubberband selection")
                self.addItem(self.rubberband_item)
                self.rubberband_item.bring_to_front()
            self.rubberband_item.fit(self.event_start, event.scenePos())
            self.setSelectionArea(self.rubberband_item.shape())
            self.view.reset_previous_transform()
        super().mouseMoveEvent(event)
        # Holding Ctrl inverts the snapping setting, like in most apps
        ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if self.is_moving_selection() and self.snap_to_grid != ctrl:
            self.snap_selection_to_grid()

    def mouseReleaseEvent(self, event):
        if self.active_mode == self.RUBBERBAND_MODE:
            self.end_rubberband_mode()
        if self.is_moving_selection():
            first = self.selectedItems()[0]
            if (start := self.move_start_positions.get(first)) is not None:
                delta = first.pos() - start
                if not delta.isNull():
                    self.undo_stack.push(
                        commands.MoveItemsBy(
                            self.selectedItems(), delta, ignore_first_redo=True
                        )
                    )
        self.active_mode = None
        self.move_start_positions = {}
        super().mouseReleaseEvent(event)

    def is_moving_selection(self) -> bool:
        """Whether the user is dragging the selected items (as opposed to
        scaling, rotating, cropping, etc.)."""

        if (
            self.active_mode != self.MOVE_MODE
            or not self.has_selection()
            or self.multi_select_item.active_mode is not None
        ):
            return False
        first = self.selectedItems()[0]
        return isinstance(first, SelectableMixin) and first.active_mode is None

    def snap_selection_to_grid(self):
        """Moves the selected items together so that the top left corner of
        their bounding rect lies on the grid."""

        size = self.settings.valueOrDefault("Items/grid_size")
        corner = self.itemsBoundingRect(selection_only=True).topLeft()
        snapped = QtCore.QPointF(
            round(corner.x() / size) * size, round(corner.y() / size) * size
        )
        offset = snapped - corner
        for item in self.selectedItems():
            item.moveBy(offset.x(), offset.y())

    def images_in_reading_order(self) -> list[BeePixmapItem]:
        """Returns all images row by row from top to bottom, each row from
        left to right."""

        # Not sceneBoundingRect, which includes the selection handles
        rects = {
            image: self.itemsBoundingRect(items=[image])
            for image in self.items_by_type(BeePixmapItem)
        }
        rows: list[list[BeePixmapItem]] = []
        for image in sorted(rects, key=lambda image: rects[image].top()):
            # An image belongs to the current row if it starts above the
            # middle of the row's topmost image
            if rows and rects[image].top() < rects[rows[-1][0]].center().y():
                rows[-1].append(image)
            else:
                rows.append([image])
        return [*sorted(row, key=lambda image: rects[image].left()) for row in rows]

    @overload
    def selectedItems(self, user_only: Literal[True]) -> list[BeeItem]: ...
    @overload
    def selectedItems(
        self, user_only: bool = False
    ) -> list[QtWidgets.QGraphicsItem]: ...
    def selectedItems(self, user_only=False):
        """If ``user_only`` is set to ``True``, only return items added
        by the user (i.e. no multi select outlines and other UI items).
        """

        items = super().selectedItems()
        if user_only:
            return list(filter(is_user_item, items))
        return items

    def items_by_type[T: BeeItemMixin](self, cls: type[T]) -> Iterator[T]:
        """Returns all items of the given type."""

        return (item for item in self.items() if isinstance(item, cls))

    def items_for_save(self) -> Iterator[SavedItem]:
        """Returns the items that are to be saved.

        Items to be saved are items that have a save_id attribute.
        """

        return filter(is_saved_item, self.items(order=Qt.SortOrder.AscendingOrder))

    def clear_save_ids(self):
        for item in self.items_for_save():
            item.save_id = None

    def on_view_scale_change(self):
        for item in self.selectedItems():
            if isinstance(item, SelectableMixin):
                item.on_view_scale_change()

    def itemsBoundingRect(
        self,
        selection_only=False,
        items: Iterable[SelectableMixin] | None = None,
    ) -> QtCore.QRectF:
        """Returns the bounding rect of the scene's items; either all of them
        or only selected ones, or the items givin in ``items``.

        Re-implemented to not include the items's selection handles.
        """

        def filter_user_items(ilist):
            return list(filter(is_user_item, ilist))

        if selection_only:
            base = filter_user_items(self.selectedItems())
        elif items:
            base = items
        else:
            base = filter_user_items(self.items())

        if not base:
            return QtCore.QRectF(0, 0, 0, 0)

        x = []
        y = []

        for item in base:
            for corner in item.corners_scene_coords:
                x.append(corner.x())
                y.append(corner.y())

        return QtCore.QRectF(
            QtCore.QPointF(min(x), min(y)), QtCore.QPointF(max(x), max(y))
        )

    def get_selection_center(self) -> QtCore.QPointF:
        rect = self.itemsBoundingRect(selection_only=True)
        return (rect.topLeft() + rect.bottomRight()) / 2

    def on_selection_change(self):
        if self._clear_ongoing:
            # Ignore events while clearing the scene since the
            # multiselect item will get cleared, too
            return
        if self.has_multi_selection():
            self.multi_select_item.fit_selection_area(
                self.itemsBoundingRect(selection_only=True)
            )
        if self.has_multi_selection() and not self.multi_select_item.scene():
            self.addItem(self.multi_select_item)
            self.multi_select_item.bring_to_front()
        if not self.has_multi_selection() and self.multi_select_item.scene():
            self.removeItem(self.multi_select_item)

    def on_change(self, region):
        if self._clear_ongoing:
            # Ignore events while clearing the scene since the
            # multiselect item will get cleared, too
            return
        if (
            self.multi_select_item.scene()
            and self.multi_select_item.active_mode is None
        ):
            self.multi_select_item.fit_selection_area(
                self.itemsBoundingRect(selection_only=True)
            )

    def add_item_later(
        self, itemdata: ItemRecord[PixmapData | TextData], selected=False
    ):
        """Keep an item for adding later via ``add_queued_items``

        :param dict itemdata: Defines the item's data
        :param bool selected: Whether the item is initialised as selected
        """

        self.items_to_add.put((itemdata, selected))

    def add_queued_items(self):
        """Adds items added via ``add_item_later``"""

        while not self.items_to_add.empty():
            data, selected = self.items_to_add.get()
            typ = data.pop("type")
            cls = item_registry.get(typ)
            if cls:
                item = cls.create_from_data(**data)
            else:
                # Just in case we add new item types in future versions
                logger.warning(f"Encountered item of unknown type: {typ}")
                item = BeeErrorItem(f"Item of unknown type: {typ}")
            # Set the values common to all item types:
            item.update_from_data(**data)
            self.addItem(item)
            # Force recalculation of min/max z values:
            item.setZValue(item.zValue())
            if selected:
                item.setSelected(True)
                item.bring_to_front()
