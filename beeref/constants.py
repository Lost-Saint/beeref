APPNAME = "BeeRef"
APPNAME_FULL = f"{APPNAME} Reference Image Viewer"
VERSION = "0.3.5-dev"
WEBSITE = "https://github.com/rbreu/beeref"
COPYRIGHT = "Copyright © 2021-2024 Rebecca Breu"

CHANGED_SYMBOL = "✎"

type Color = tuple[int, int, int] | tuple[int, int, int, int]

COLORS: frozendict[str, Color] = frozendict(
    {
        # Qt:
        "Active:Base": (60, 60, 60),
        "Active:AlternateBase": (70, 70, 70),
        "Active:Window": (40, 40, 40),
        "Active:Button": (40, 40, 40),
        "Active:Text": (200, 200, 200),
        "Active:HighlightedText": (255, 255, 255),
        "Active:WindowText": (200, 200, 200),
        "Active:ButtonText": (200, 200, 200),
        "Active:Highlight": (83, 167, 165),
        "Active:Link": (90, 181, 179),
        "Disabled:Base": (40, 40, 40),
        "Disabled:Window": (40, 40, 40, 50),
        "Disabled:WindowText": (120, 120, 120),
        "Disabled:Light": (0, 0, 0, 0),
        "Disabled:Text": (140, 140, 140),
        # BeeRef specific:
        "Scene:Selection": (116, 234, 231),
        "Scene:Canvas": (60, 60, 60),
        "Scene:Text": (200, 200, 200),
    }
)
