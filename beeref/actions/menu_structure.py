from typing import Literal, TypedDict

MENU_SEPARATOR: Literal[0] = 0


class Menu(TypedDict, closed=True):
    menu: str
    # Action IDs, separators and submenus, or the name of a method that
    # fills the menu dynamically (e.g. recent files)
    items: list[MenuItem] | str


type MenuItem = str | Literal[0] | Menu


menu_structure: list[Menu] = [
    {
        "menu": "&File",
        "items": [
            "new_scene",
            "open",
            {
                "menu": "Open &Recent",
                "items": "_build_recent_files",
            },
            MENU_SEPARATOR,
            "save",
            "save_as",
            "export_scene",
            "export_images",
            MENU_SEPARATOR,
            "quit",
        ],
    },
    {
        "menu": "&Edit",
        "items": [
            "undo",
            "redo",
            MENU_SEPARATOR,
            "select_all",
            "deselect_all",
            MENU_SEPARATOR,
            "cut",
            "copy",
            "paste",
            "delete",
            MENU_SEPARATOR,
            "raise_to_top",
            "lower_to_bottom",
        ],
    },
    {
        "menu": "&View",
        "items": [
            "fit_scene",
            "fit_selection",
            "next_image",
            "previous_image",
            MENU_SEPARATOR,
            "fullscreen",
            "always_on_top",
            "show_scrollbars",
            "show_menubar",
            "show_titlebar",
            MENU_SEPARATOR,
            "move_window",
        ],
    },
    {
        "menu": "&Insert",
        "items": [
            "insert_images",
            "insert_text",
        ],
    },
    {
        "menu": "&Transform",
        "items": [
            "crop",
            "flip_horizontally",
            "flip_vertically",
            MENU_SEPARATOR,
            "reset_scale",
            "reset_rotation",
            "reset_flip",
            "reset_crop",
            "reset_transforms",
        ],
    },
    {
        "menu": "&Normalize",
        "items": [
            "normalize_height",
            "normalize_width",
            "normalize_size",
        ],
    },
    {
        "menu": "&Arrange",
        "items": [
            "arrange_optimal",
            "arrange_horizontal",
            "arrange_vertical",
            "arrange_square",
            MENU_SEPARATOR,
            "snap_to_grid",
        ],
    },
    {
        "menu": "&Images",
        "items": [
            "change_opacity",
            "grayscale",
            MENU_SEPARATOR,
            "show_filename",
            "show_color_gamut",
            "sample_color",
        ],
    },
    {
        "menu": "&Settings",
        "items": [
            "settings",
            "keyboard_settings",
            "open_settings_dir",
        ],
    },
    {
        "menu": "&Help",
        "items": [
            "help",
            "about",
            "debuglog",
        ],
    },
]
