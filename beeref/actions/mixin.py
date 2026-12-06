import os.path
from collections import defaultdict
from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING

from PyQt6 import QtGui, QtWidgets

from beeref.config import BeeSettings

from .actions import Action, actions
from .menu_structure import MENU_SEPARATOR, MenuItem, menu_structure

if TYPE_CHECKING:
    # The mixin is only ever combined with a QWidget subclass
    _Widget = QtWidgets.QWidget
else:
    _Widget = object


class ActionsMixin(_Widget):
    settings: BeeSettings
    context_menu: QtWidgets.QMenu
    toplevel_menus: list[QtWidgets.QMenu]
    bee_actiongroups: defaultdict[str, list[QtGui.QAction]]
    _post_create_functions: list[tuple[Callable[[bool], object], bool]]
    _recent_files_submenu: QtWidgets.QMenu

    if TYPE_CHECKING:
        # Provided by the widget using the mixin
        def on_action_open_recent_file(self, filename: str) -> None: ...

    def actiongroup_set_enabled(self, group: str, value: bool):
        for action in self.bee_actiongroups[group]:
            action.setEnabled(value)

    def build_menu_and_actions(self):
        """Creates a new menu or rebuilds the given menu."""
        self.context_menu = QtWidgets.QMenu(self)
        self.toplevel_menus = []
        self.bee_actiongroups = defaultdict(list)
        self._post_create_functions = []
        self._create_actions()
        self._create_menu(self.context_menu, menu_structure)
        for func, arg in self._post_create_functions:
            func(arg)
        del self._post_create_functions

    def update_menu_and_actions(self):
        self._build_recent_files()

    def create_menubar(self):
        menu_bar = QtWidgets.QMenuBar()
        for menu in self.toplevel_menus:
            menu_bar.addMenu(menu)
        return menu_bar

    def _store_checkable_setting(self, key: str, value: bool):
        self.settings.setValue(key, value)

    def _init_action_checkable(self, actiondef, qaction: QtGui.QAction):
        qaction.setCheckable(True)
        callback = getattr(self, actiondef.callback)
        qaction.toggled.connect(callback)
        settings_key = actiondef.settings
        checked = actiondef.checked
        qaction.setChecked(checked)
        if settings_key:
            val = self.settings.value(settings_key, checked, type=bool)
            qaction.setChecked(val)
            self._post_create_functions.append((callback, val))
            qaction.toggled.connect(
                partial(self._store_checkable_setting, settings_key)
            )

    def _create_actions(self):
        for action in actions.values():
            qaction = QtGui.QAction(action.text, self)
            qaction.setAutoRepeat(False)
            shortcuts = action.get_shortcuts()
            if shortcuts:
                qaction.setShortcuts(shortcuts)
            if action.checkable:
                self._init_action_checkable(action, qaction)
            else:
                qaction.triggered.connect(getattr(self, action.callback))
            self.addAction(qaction)
            qaction.setEnabled(action.enabled)
            if action.group:
                self.bee_actiongroups[action.group].append(qaction)
                qaction.setEnabled(False)
            action.qaction = qaction

    def _create_menu(
        self, menu: QtWidgets.QMenu, items: Sequence[MenuItem] | str
    ) -> QtWidgets.QMenu:
        if isinstance(items, str):
            getattr(self, items)(menu)
            return menu
        for item in items:
            if isinstance(item, str):
                menu.addAction(actions[item].qaction)
            if item == MENU_SEPARATOR:
                menu.addSeparator()
            if isinstance(item, dict):
                submenu = menu.addMenu(item["menu"])
                if menu == self.context_menu:
                    self.toplevel_menus.append(submenu)
                self._create_menu(submenu, item["items"])

        return menu

    def _build_recent_files(self, menu: QtWidgets.QMenu | None = None):
        if menu:
            self._recent_files_submenu = menu
        self._clear_recent_files()

        files = self.settings.get_recent_files(existing_only=True)
        items = []

        for i in range(10):
            action_id = f"recent_files_{i}"
            key = 0 if i == 9 else i + 1
            action = Action(
                id=action_id,
                menu_id="_build_recent_files",
                text=f"File {i + 1}",
                shortcuts=[f"Ctrl+{key}"],
            )
            actions[action_id] = action

            if i < len(files):
                filename = files[i]
                qaction = QtGui.QAction(os.path.basename(filename), self)
                qaction.setShortcuts(action.get_shortcuts())
                qaction.triggered.connect(
                    partial(self.on_action_open_recent_file, filename)
                )
                self.addAction(qaction)
                action.qaction = qaction
                self._recent_files_submenu.addAction(qaction)
                items.append(action_id)

    def _clear_recent_files(self):
        for action in self._recent_files_submenu.actions():
            self.removeAction(action)
        self._recent_files_submenu.clear()
        for key in list(actions.keys()):
            if key.startswith("recent_files_"):
                actions[key].qaction = None
