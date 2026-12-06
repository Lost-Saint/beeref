import logging
from functools import partial
from typing import cast

from PyQt6 import QtCore, QtWidgets

from beeref.config import KeyboardSettings, settings_events
from beeref.config.controls import MouseWheelConfig
from beeref.widgets.controls.common import (
    MouseControlsEditorBase,
    MouseControlsModelBase,
)

logger = logging.getLogger(__name__)


class MouseWheelModifiersEditor(MouseControlsEditorBase):
    def __init__(self, parent, index):
        self.init_dialog(
            parent,
            index,
            KeyboardSettings.MOUSEWHEEL_ACTIONS,
            "MouseWheel Controls for:",
        )
        self.init_modifiers_input()
        self.init_button_row()
        self.show()

    def get_temp_action(self):
        return MouseWheelConfig(
            modifiers=self.get_modifiers(),
            group=None,
            text=None,
            invertible=None,
            id=None,
        )

    def reset_inputs(self):
        self.set_modifiers(self.old_modifiers)


class MouseWheelEditorWidget(QtWidgets.QWidget):
    editor: MouseWheelModifiersEditor


class MouseWheelDelegate(QtWidgets.QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        widget = MouseWheelEditorWidget(parent)
        widget.editor = MouseWheelModifiersEditor(widget, index)
        widget.editor.saved.connect(
            partial(self.setModelData, widget, index.model(), index)
        )
        return widget

    def setModelData(self, editor, model, index):
        editor = editor.editor
        if editor.result() == QtWidgets.QDialog.DialogCode.Accepted:
            proxy = cast(MouseWheelProxy, model)
            proxy.set_data_with_conflict(
                index,
                editor.get_modifiers(),
                QtCore.Qt.ItemDataRole.EditRole,
                remove_from_other=editor.remove_from_other,
            )


class MouseWheelModel(MouseControlsModelBase):
    """An entry in the keyboard shortcuts table."""

    COLUMNS = (
        MouseControlsModelBase.COL_ACTION,
        MouseControlsModelBase.COL_CHANGED,
        MouseControlsModelBase.COL_MODIFIERS,
        MouseControlsModelBase.COL_INVERTED,
    )

    def __init__(self):
        super().__init__(KeyboardSettings.MOUSEWHEEL_ACTIONS)

    def set_data_on_action(self, action, value: object) -> None:
        if isinstance(value, list) and all(
            isinstance(modifier, str) for modifier in value
        ):
            action.set_modifiers(value)


class MouseWheelProxy(QtCore.QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.setSourceModel(MouseWheelModel())
        self.setFilterCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)

    def set_data_with_conflict(self, index, value, role, remove_from_other=None):
        source_model = self.sourceModel()
        if isinstance(source_model, MouseWheelModel):
            return source_model.set_data_with_conflict(
                self.mapToSource(index),
                value,
                role,
                remove_from_other=remove_from_other,
            )
        return False


class MouseWheelView(QtWidgets.QTableView):
    proxy: MouseWheelProxy

    def __init__(self, parent):
        super().__init__(parent)
        self.setMinimumSize(QtCore.QSize(400, 200))
        self.setItemDelegate(MouseWheelDelegate())
        self.setShowGrid(False)
        self.proxy = MouseWheelProxy()
        self.setModel(self.proxy)
        if header := self.horizontalHeader():
            header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(
                1, QtWidgets.QHeaderView.ResizeMode.ResizeToContents
            )
        self.setSelectionMode(QtWidgets.QHeaderView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        settings_events.restore_defaults.connect(self.on_restore_defaults)

    def on_restore_defaults(self):
        if viewport := self.viewport():
            viewport.update()
