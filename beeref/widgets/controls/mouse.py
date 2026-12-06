import logging
from functools import partial
from typing import TypedDict, cast

from PyQt6 import QtCore, QtWidgets

from beeref.config import KeyboardSettings, settings_events
from beeref.config.controls import MouseConfig
from beeref.widgets.controls.common import (
    MouseControlsEditorBase,
    MouseControlsModelBase,
)

logger = logging.getLogger(__name__)


class MouseControlsEditor(MouseControlsEditorBase):
    def __init__(self, parent, index):
        self.init_dialog(
            parent, index, KeyboardSettings.MOUSE_ACTIONS, "Mouse Controls for:"
        )
        self.old_button = self.action.get_button()

        self.dialog_layout.addWidget(QtWidgets.QLabel("Mouse Button:"))
        self.button_input = QtWidgets.QComboBox(parent=parent)
        self.button_input.insertItems(0, self.action.BUTTON_MAP.keys())
        values = list(self.action.BUTTON_MAP.keys())
        self.button_input.setCurrentIndex(values.index(self.old_button))
        self.dialog_layout.addWidget(self.button_input)

        self.init_modifiers_input()
        self.init_button_row()
        self.on_button_changed()
        self.button_input.currentIndexChanged.connect(self.on_button_changed)
        self.show()

    def on_button_changed(self):
        """Disable modifier inputs when no button configured; enable
        otherwise.
        """
        self.ignore_on_changed = True
        if self.get_button() == "Not Configured":
            for checkbox in self.checkboxes.values():
                checkbox.setChecked(False)
                self.set_modifiers_enabled(False)
        else:
            if not self.get_modifiers(cleaned=False):
                self.set_modifiers_no_modifier()
                self.set_modifiers_enabled(True)

        self.ignore_on_changed = False

    def set_modifiers_enabled(self, enabled):
        for checkbox in self.checkboxes.values():
            checkbox.setEnabled(enabled)

    def get_button(self):
        values = list(self.action.BUTTON_MAP.keys())
        return values[self.button_input.currentIndex()]

    def set_button(self, value):
        values = list(self.action.BUTTON_MAP.keys())
        self.button_input.setCurrentIndex(values.index(value))

    def get_modifiers(self, cleaned=True):
        if cleaned and self.get_button() == "Not Configured":
            # In this case the list should already be empty but just
            # to make sure...
            return []
        return super().get_modifiers(cleaned=True)

    def get_temp_action(self):
        return MouseConfig(
            button=self.get_button(),
            modifiers=self.get_modifiers(),
            group=None,
            text=None,
            invertible=None,
            id=None,
        )

    def reset_inputs(self):
        self.set_button(self.old_button)
        self.set_modifiers(self.old_modifiers)


class MouseControlData(TypedDict, closed=True):
    button: str
    modifiers: list[str]


class MouseEditorWidget(QtWidgets.QWidget):
    editor: MouseControlsEditor


class MouseDelegate(QtWidgets.QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        widget = MouseEditorWidget(parent)
        widget.editor = MouseControlsEditor(widget, index)
        widget.editor.saved.connect(
            partial(self.setModelData, widget, index.model(), index)
        )
        return widget

    def setModelData(self, editor, model, index):
        editor = editor.editor
        if editor.result() == QtWidgets.QDialog.DialogCode.Accepted:
            proxy = cast(MouseProxy, model)
            proxy.set_data_with_conflict(
                index,
                {"button": editor.get_button(), "modifiers": editor.get_modifiers()},
                QtCore.Qt.ItemDataRole.EditRole,
                remove_from_other=editor.remove_from_other,
            )


class MouseModel(MouseControlsModelBase):
    """An entry in the keyboard shortcuts table."""

    COLUMNS = (
        MouseControlsModelBase.COL_ACTION,
        MouseControlsModelBase.COL_CHANGED,
        MouseControlsModelBase.COL_BUTTON,
        MouseControlsModelBase.COL_MODIFIERS,
        MouseControlsModelBase.COL_INVERTED,
    )

    def __init__(self):
        super().__init__(KeyboardSettings.MOUSE_ACTIONS)

    def set_data_on_action(self, action, value: object) -> None:
        if isinstance(value, dict):
            button = value.get("button")
            modifiers = value.get("modifiers")
            if (
                isinstance(button, str)
                and isinstance(modifiers, list)
                and all(isinstance(modifier, str) for modifier in modifiers)
            ):
                control_data = cast(MouseControlData, value)
                action.set_button(control_data["button"])
                action.set_modifiers(control_data["modifiers"])


class MouseProxy(QtCore.QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.setSourceModel(MouseModel())
        self.setFilterCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)

    def set_data_with_conflict(self, index, value, role, remove_from_other=None):
        source_model = self.sourceModel()
        if isinstance(source_model, MouseModel):
            return source_model.set_data_with_conflict(
                self.mapToSource(index),
                value,
                role,
                remove_from_other=remove_from_other,
            )
        return False


class MouseView(QtWidgets.QTableView):
    proxy: MouseProxy

    def __init__(self, parent):
        super().__init__(parent)
        self.setMinimumSize(QtCore.QSize(400, 200))
        self.setItemDelegate(MouseDelegate())
        self.setShowGrid(False)
        self.proxy = MouseProxy()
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
