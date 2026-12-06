"""Handling of keyboard shortcuts and mouse controls."""

import logging
import logging.config
import os.path
from collections.abc import Sequence
from functools import cached_property
from typing import ClassVar

from PyQt6 import QtCore, QtGui
from PyQt6.QtCore import Qt

from beeref.config.settings import BeeSettings, settings_events
from beeref.utils import ActionList

logger = logging.getLogger(__name__)


class MouseConfigBase:
    SETTINGS_GROUP: ClassVar[str]
    id: str
    modifiers: Sequence[str]
    inverted: bool

    MODIFIER_MAP = frozendict(
        (
            ("No Modifier", Qt.KeyboardModifier.NoModifier),
            ("Shift", Qt.KeyboardModifier.ShiftModifier),
            ("Ctrl", Qt.KeyboardModifier.ControlModifier),
            ("Alt", Qt.KeyboardModifier.AltModifier),
            ("Meta", Qt.KeyboardModifier.MetaModifier),
            ("Keypad", Qt.KeyboardModifier.KeypadModifier),
        )
    )

    BUTTON_MAP = frozendict(
        (
            ("Not Configured", Qt.MouseButton.NoButton),
            ("Left", Qt.MouseButton.LeftButton),
            ("Middle", Qt.MouseButton.MiddleButton),
        )
    )

    def __eq__(self, other):
        return self.id == other.id

    def __str__(self):
        return self.id

    @cached_property
    def kb_settings(self):
        return KeyboardSettings()

    def get_modifiers(self) -> list[str]:
        return self.kb_settings.get_list(
            self.SETTINGS_GROUP, f"{self.id}_modifiers", self.modifiers
        )

    def set_modifiers(self, value: Sequence[str]):
        logger.debug(
            f'Setting {self.SETTINGS_GROUP} modifiers for "{self.id}" to: {value}'
        )
        self.kb_settings.set_list(
            self.SETTINGS_GROUP, f"{self.id}_modifiers", value, self.modifiers
        )

    def get_inverted(self):
        return self.kb_settings.get_value(
            self.SETTINGS_GROUP, f"{self.id}_inverted", self.inverted
        )

    def set_inverted(self, value):
        logger.debug(
            f'Setting {self.SETTINGS_GROUP} inverted for "{self.id}" to: {value}'
        )
        self.kb_settings.set_value(
            self.SETTINGS_GROUP, f"{self.id}_inverted", value, self.inverted
        )

    @classmethod
    def modifiers_to_qt(cls, modifiers: Sequence[str]) -> Qt.KeyboardModifier:
        combined = cls.MODIFIER_MAP[modifiers[0]]
        for mod in modifiers[1:]:
            combined = combined | cls.MODIFIER_MAP[mod]
        return combined


class MouseWheelConfig(MouseConfigBase):
    SETTINGS_GROUP = "MouseWheel"

    def __init__(self, id, group, text, modifiers: Sequence[str], invertible):
        self.id = id
        self.group = group
        self.text = text
        self.modifiers = modifiers
        self.invertible = invertible
        self.inverted = False

    def controls_changed(self):
        """Whether controls have changed from their defaults."""
        return (
            set(self.get_modifiers()) != set(self.modifiers)
            or self.get_inverted() != self.inverted
        )

    def is_configured(self):
        """Whether controls have been configured for this action."""
        return bool(self.get_modifiers())

    def remove_controls(self):
        self.set_modifiers([])
        self.set_inverted(False)

    def conflicts_with(self, other):
        """Whether controls conflict with `other`.

        For unconfigured controls, always return False."""
        return (
            self.is_configured()
            and other.is_configured()
            and set(self.get_modifiers()) == set(other.get_modifiers())
        )

    def matches_event(self, event):
        if not self.is_configured():
            return False
        modifiers = self.get_modifiers()
        return self.modifiers_to_qt(modifiers) == event.modifiers()


class MouseConfig(MouseConfigBase):
    SETTINGS_GROUP = "Mouse"

    def __init__(
        self, id, group, text, button: str, modifiers: Sequence[str], invertible
    ):
        self.id = id
        self.group = group
        self.text = text
        self.button = button
        self.modifiers = modifiers
        self.invertible = invertible
        self.inverted = False

    def get_button(self) -> str:
        return self.kb_settings.get_value(
            self.SETTINGS_GROUP, f"{self.id}_button", self.button
        )

    def set_button(self, value: str):
        logger.debug(
            f'Setting {self.SETTINGS_GROUP} button for "{self.id}" to: {value}'
        )
        self.kb_settings.set_value(
            self.SETTINGS_GROUP, f"{self.id}_button", value, self.button
        )

    def conflicts_with(self, other):
        """Whether controls conflict with `other`.

        For unconfigured controls, always return False.
        """
        return (
            self.is_configured()
            and other.is_configured()
            and self.get_button() == other.get_button()
            and set(self.get_modifiers()) == set(other.get_modifiers())
        )

    def controls_changed(self):
        """Whether controls have changed from their defaults."""
        return (
            self.get_button() != self.button
            or set(self.get_modifiers()) != set(self.modifiers)
            or self.get_inverted() != self.inverted
        )

    def is_configured(self):
        """Whether controls have been configured for this action."""
        return self.get_button() != "Not Configured"

    def remove_controls(self):
        self.set_button("Not Configured")
        self.set_modifiers([])
        self.set_inverted(False)

    def matches_event(self, event):
        if not self.is_configured():
            return False
        modifiers = self.get_modifiers()
        return (
            self.modifiers_to_qt(modifiers) == event.modifiers()
            and self.BUTTON_MAP[self.get_button()] == event.button()
        )


class KeyboardSettings(QtCore.QSettings):
    MOUSEWHEEL_ACTIONS = ActionList(
        [
            MouseWheelConfig(
                id="zoom1",
                group="zoom",
                text="Zoom",
                modifiers=("No Modifier",),
                invertible=True,
            ),
            MouseWheelConfig(
                id="zoom2",
                group="zoom",
                text="Zoom (alternative)",
                modifiers=(),
                invertible=True,
            ),
            MouseWheelConfig(
                id="pan_horizontal1",
                group="pan_horizontal",
                text="Pan horizontally",
                modifiers=("Shift",),
                invertible=True,
            ),
            MouseWheelConfig(
                id="pan_horizontal2",
                group="pan_horizontal",
                text="Pan horizontally (alternative)",
                modifiers=(),
                invertible=True,
            ),
            MouseWheelConfig(
                id="pan_vertical1",
                group="pan_vertical",
                text="Pan vertically",
                modifiers=("Shift", "Ctrl"),
                invertible=True,
            ),
            MouseWheelConfig(
                id="pan_vertical2",
                group="pan_vertical",
                text="Pan vertically (alternative)",
                modifiers=(),
                invertible=True,
            ),
        ]
    )

    MOUSE_ACTIONS = ActionList(
        [
            MouseConfig(
                id="zoom1",
                group="zoom",
                text="Zoom",
                button="Middle",
                modifiers=("Ctrl",),
                invertible=True,
            ),
            MouseConfig(
                id="zoom2",
                group="zoom",
                text="Zoom (alternative)",
                button="Not Configured",
                modifiers=(),
                invertible=True,
            ),
            MouseConfig(
                id="pan1",
                group="pan",
                text="Pan",
                button="Middle",
                modifiers=("No Modifier",),
                invertible=False,
            ),
            MouseConfig(
                id="pan2",
                group="pan",
                text="Pan (alternative)",
                button="Left",
                modifiers=("Alt",),
                invertible=False,
            ),
            MouseConfig(
                id="movewindow1",
                group="movewindow",
                text="Move Window",
                button="Left",
                modifiers=("Ctrl", "Alt"),
                invertible=False,
            ),
            MouseConfig(
                id="movewindow2",
                group="movewindow (alternative)",
                text="Move Window",
                button="Not Configured",
                modifiers=(),
                invertible=False,
            ),
        ]
    )

    def __init__(self):
        settings_format = QtCore.QSettings.Format.IniFormat
        filename = os.path.join(
            os.path.dirname(BeeSettings().fileName()), "KeyboardSettings.ini"
        )
        super().__init__(filename, settings_format)

    def set_list(
        self,
        group: str,
        key: str,
        values: Sequence[str],
        default: Sequence[str] | None = None,
    ):
        if values == default:
            self.remove(f"{group}/{key}")
        else:
            self.setValue(f"{group}/{key}", ", ".join(values))

    def get_list(
        self, group: str, key: str, default: Sequence[str] | None = None
    ) -> list[str]:
        values = self.value(f"{group}/{key}")
        if values is not None:
            values = list(filter(lambda x: x, values.split(", ")))
            return values

        return list(default or [])  # Always return new instance of default

    def get_value(self, group, key, default=None):
        value = self.value(f"{group}/{key}")
        return default if value is None else value

    def set_value(self, group, key, value, default=None):
        if value == default:
            self.remove(f"{group}/{key}")
        else:
            self.setValue(f"{group}/{key}", value)

    def restore_defaults(self):
        """Restore all the values specified in FILEDS to their default values
        by removing them from the settings file.
        """

        logger.debug("Restoring keyboard and mouse controls to defaults")
        for key in self.allKeys():
            self.remove(key)
        settings_events.restore_keyboard_defaults.emit()

    def mousewheel_action_for_event(
        self, event: QtGui.QWheelEvent
    ) -> tuple[str, bool] | tuple[None, None]:
        for action in self.MOUSEWHEEL_ACTIONS.values():
            if action.matches_event(event):
                return action.group, action.get_inverted()
        return None, None

    def mouse_action_for_event(
        self, event: QtGui.QMouseEvent
    ) -> tuple[str, bool] | tuple[None, None]:
        for action in self.MOUSE_ACTIONS.values():
            if action.matches_event(event):
                return action.group, action.get_inverted()
        return None, None
