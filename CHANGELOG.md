# 0.3.5-dev (unreleased)

## Added

- Snap to grid when moving images (Arrange -> Snap to Grid, G).
  Hold Ctrl while moving to turn snapping on or off temporarily. The
  grid size can be changed in Settings -> Images & Items (#129)
- Switch between images with the Right and Left arrow keys
  (View -> Next Image / Previous Image). Images go row by row, from
  top left to bottom right, and each one is zoomed to fit (#80, #116)
- Show the filename of the selected image (Images -> Show Filename,
  F) (idea by g-rix)

## Changed

- Default keyboard shortcuts now match PureRef where both apps have
  the same action, so switching between them is easy. The previous
  BeeRef shortcut stays as the alternative wherever possible. Notable
  changes: G now toggles Snap to Grid and Grayscale moved to Alt+G,
  Esc deselects (Deselect All was Ctrl+Shift+A, which is now Always On
  Top), Space fits the selection, Ctrl+Space fits the scene, Up/Down
  raise/lower items. Custom shortcuts are kept. See Settings ->
  Keyboard & Mouse for all shortcuts

## Fixed

- Closing the window (title bar, Dock) now asks about unsaved
  changes too, not only File -> Quit (#122, found by g-rix)
- Copying several images and pasting them into a new scene pasted
  only one image (#85). Pasting also no longer brings back items
  copied earlier in the same window after copying in another BeeRef
  window
- Dragging in images from sites that refuse unknown downloaders, such
  as Wikimedia and ArtStation, now works (#142, found by g-rix)
- Quitting with images selected no longer logs an error (found by
  g-rix)

# 0.3.4 - 2026-12-06

## Added

- Added a setting to change the default memory limit for individual
  images. If a big image won't load, increase this limit. This
  setting can be overridden by Qt's default environment variable
  QT_IMAGEIO_MAXALLOC
- Display error messages when images can't be loaded from bee files
- Added option to export all images from scene (File -> Export Images)
- Added a confirmation dialog when attempting to close unsaved files.
  The confirmation dialog can be disalbed in:
  Settings -> Miscellaneous -> Confirm when closing an unsaved file
- Add option to arrange by filename (Arrange -> Square (by filename))
- Added a setting to choose the default arrange method on importing
  images in batch.
  (Settings -> Settings -> Images & Items -> Default Arrange Method).
- Added the ability to open image files from command line. If the
  first command line arg is a bee file, it will be opened and all
  further files will be ignored, as previously. If the first argument
  isn't a bee file, all files will be treated as images and inserted
  as if opened with "Insert -> Images".

## Fixed

- Fixed a case where adding/importing an image would hang when the image
  contained unsupported exif data (#111)
- Fixed a hang when saving an open bee file that had been removed
  since being opened
- Shortcuts now only trigger once when holding down the key
  combination to avoid inconstistend program states and potential
  crashes (by DarkDefender)
- Fixed a crash when pressing the crop shortcut while dragging an image
  (by DarkDefender)
- Canceling a save no longer deletes items from the bee file, and the
  scene stays marked as unsaved
- Fixed a failed attempt to open a bee file still being treated as the
  current file, so that saving would overwrite it with an empty scene
- Placeholders for images that couldn't be loaded can now be selected
  and deleted
- Selecting images no longer changes their grayscale setting or adds
  undo steps
- Cropping can no longer shrink an image to nothing, which made it
  invisible and crashed normalizing and arranging. Images saved with
  such a crop are shown uncropped again
- Fixed BeeRef hanging instead of exiting when an error occurs during
  startup

## Changed

- Arrange Horiszontal/Vertical now also sort by filename instead of
  the previous seemingly random behaviour
- BeeRef now requires Python 3.15 and is built with Qt 6.12
- Unexpected errors no longer close BeeRef (losing unsaved work).
  They are logged and shown as a notification instead

# 0.3.3 - 2024-05-05

## Added

- Moving the window from within BeeRef now changes to a diffent cursor from
  the default arrow cursor.
- Added a color sampler which can copy colors from images to the
  clipboard in hex format (Images -> Sample Color)
- Added notification when attempting to paste from an empty or
  unusable clipboard
- Added panning via scrollwheel:
  - Scroll wheel + Shift + Ctrl: pan vertically
  - Scroll wheel + Shift: pan horizontally
- Make mouse and mouse wheel controls configurable
  (Settings -> Keyboard & Mouse)

## Fixed

- Fixed a crash when pressing the keyboard shortcut for New Scene
  while in the process of doing a rubberband selection.
- The checkmark of the menu entry Images -> Grayscale is now updating
  correctly depending on the selected images.
- Removed black line under marching ants outline of crop mode, which
  would scale with the image and get potentially very thick.
- Fixed a crash when importing images with unsupported exif orientation info
- Fixed threading issue when importing images (causing potential
  hangs/weird behaviour)
- Fixed an intermittent crash when invoking New Scene
- Fixed bee files hanging on to disk space of deleted images (issue #99)
- Fixed Drag @ Drop from pinterest feed (by Randommist)
- Fixed pasted items being inserted behind existing items

# 0.3.2 - 2024-01-21

## Added

- For arranging, a gap between images can now be configured in the
  settings.
- The opacity of images can be changed (Images -> Change Opacity).
- Images can be set to display as grayscale (Images -> Grayscale).
- The scene can now also be exported as SVG
- Keyboard shortcuts can now be edited from within BeeRef (Settings ->
  Keyboard Shortcuts). The KeyboardSettings.ini file will now only
  store values which are changed from the default, since it's no longer
  needed as a reference.
- Settings dialog now displays icons to indicate changes from default
  values

## Fixed

- Scene Export: Fix output image size and margins when scene had been
  scaled or moved.
- Scene Export: Selecting filename without file extension now
  automatically appends the extension from the selected filter instead
  of resulting in a confusing error message.
- The exemption from antialias/smoothing for images displayed at large
  zoom now also works on images that are flipped horizontally

## Changed

- Improved performance of Select All/Deselect All

# 0.3.1 - 2023-12-10

## Added

- Images can now be stored JPG or PNG inside the bee file. By default,
  small images and images with an alpha channel will be stored as PNG,
  the rest as JPG. In the newly created settings dialog, this
  behaviour can be changed to always use PNG (the former behaviour) or
  always JPG. To apply this behaviour to already saved images in
  existing bee files, you can save them as new files.
- Enabled antialiasing/smoothing. Images that are being displayed at a
  large zoom factor are exempt to make sure that icons, pixel sprites
  etc can be viewed correctly.
- A scene can now be exported to a single image (File -> Export Scene...)
- Alternative way to move the BeeRef window without the title bar:
  View -> Move Window (or press "M")

## Changed

- Editing of text items will now be undoable after leaving edit mode
- Empty text items will be deleted after leaving edit mode
- Text edit mode can now be aborted with Escape
- "Save as" will now open pre-select the folder of the currently opened file
- "Save" and "Save as" are now inactive when the scene is empty

## Fixed

- Fixed a bug where the binary data of deleted images would still hang
  around in the bee file.
- The shortcut to move the BeeRef window (Ctrl + Alt + Drag)
  now works on an empty scene
- Crash when copying an item from a bee file, opening a new scene and
  pasting the image into it.

# 0.3.0 - 2023-11-23

## Added

- Image cropping (Go to "Transform -> Crop", or press Shift + C)
- Show list of recent files on welcome screen
- Keyboard shortcuts can now be configured via a settings file.
  Go to "Settings -> Open Settings Folder" and edit KeyboardSettings.ini
- Remember window geometry when closing (by David Andrs)

## Fixed

- Various typos (by luzpaz)
- Ensure that small items always have an area in the middle for
  moving/editing that doesn't trigger transform actions
- Ensure that the first click to select an item doesn't immediately trigger
  transform actions

# 0.2.0 - 2021-09-06

Note that bee files from version 0.2.0 won't open in BeeRef 0.1.x.

## Added

- You can now add plain text notes and paste text from the clipboard
- You can now open bee files from finder on MacOS (by David Andrs)
- Dragging bee files onto an empty scene will now open them
- Adding the first image(s) to a new scene centers the view

## Changed

- Make debug log file less verbose
- The program is now bundled as a single executable file (issue #4)

## Fixed

- Hovering over the scale handles of very narrow items now displays
  correct cursor orientation
- Fix a rare crash while displaying selection handles

# 0.1.1 - 2021-07-18

## Changed

- Flipping an image now happens on mouse press instead of mouse release
- About dialog points to new website beeref.org
- Menus and dialogs now have a dark style to match the optics of the canvas

## Fixed

- Double click to zoom an item and double-clicking again should now always
  correctly go back to the previous position
- The outline of the rubberband selection now stays the same size
  regardless of zoom

# 0.1.0 - 2021-07-10

First release!
