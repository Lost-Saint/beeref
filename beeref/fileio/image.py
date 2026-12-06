import logging
import os.path
import tempfile
lazy from urllib import parse, request
lazy from urllib.error import URLError

from PyQt6 import QtCore, QtGui
lazy import exif
lazy from lxml import etree
lazy from plum.exceptions import UnpackError

from beeref import constants

logger = logging.getLogger(__name__)


def exif_rotated_image(path: str | None = None) -> QtGui.QImage:
    """Returns a QImage that is transformed according to the source's
    orientation EXIF data.
    """

    if path is None:
        return QtGui.QImage()

    img = QtGui.QImage(path)
    if img.isNull():
        return img

    with open(path, "rb") as f:
        try:
            exifimg = exif.Image(f)
        except UnpackError, NotImplementedError:
            logger.exception(f"Exif parser failed on image: {path}")
            return img

    try:
        if "orientation" in exifimg.list_all():
            orientation = exifimg.orientation
        else:
            return img
    except NotImplementedError, ValueError:
        logger.exception(f"Exif failed reading orientation of image: {path}")
        return img

    transform = QtGui.QTransform()

    if orientation == exif.Orientation.TOP_RIGHT:
        return img.mirrored(horizontal=True, vertical=False)
    if orientation == exif.Orientation.BOTTOM_RIGHT:
        transform.rotate(180)
        return img.transformed(transform)
    if orientation == exif.Orientation.BOTTOM_LEFT:
        return img.mirrored(horizontal=False, vertical=True)
    if orientation == exif.Orientation.LEFT_TOP:
        transform.rotate(90)
        return img.transformed(transform).mirrored(horizontal=True, vertical=False)
    if orientation == exif.Orientation.RIGHT_TOP:
        transform.rotate(90)
        return img.transformed(transform)
    if orientation == exif.Orientation.RIGHT_BOTTOM:
        transform.rotate(270)
        return img.transformed(transform).mirrored(horizontal=True, vertical=False)
    if orientation == exif.Orientation.LEFT_BOTTOM:
        transform.rotate(270)
        return img.transformed(transform)

    return img


def urlopen(url: str):
    # Some sites (e.g. Wikimedia, ArtStation) refuse Python's default
    # user agent
    headers = {"User-Agent": f"{constants.APPNAME}/{constants.VERSION}"}
    return request.urlopen(request.Request(url, headers=headers))


def load_image(path: str | QtCore.QUrl) -> tuple[QtGui.QImage, str]:
    if isinstance(path, str):
        path = os.path.normpath(path)
        return (exif_rotated_image(path), path)
    if path.isLocalFile():
        path = os.path.normpath(path.toLocalFile())
        return (exif_rotated_image(path), path)

    url = bytes(path.toEncoded()).decode()
    domain = ".".join(parse.urlparse(url).netloc.split(".")[-2:])
    img = exif_rotated_image()
    if domain == "pinterest.com":
        try:
            page_data = urlopen(url).read()
            img_element = etree.HTML(page_data).find(".//img")
            if img_element is not None and (src := img_element.get("src")):
                url = src
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Pinterest image download failed: {e}")
    try:
        imgdata = urlopen(url).read()
    except URLError as e:
        logger.debug(f"Downloading image failed: {e.reason}")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            fname = os.path.join(tmp, "img")
            with open(fname, "wb") as f:
                f.write(imgdata)
                logger.debug(f"Temporarily saved in: {fname}")
            img = exif_rotated_image(fname)
    return (img, url)
