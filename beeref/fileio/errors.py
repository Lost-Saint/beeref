IMG_LOADING_ERROR_MSG = (
    "Unknown format or too big?\nCheck Settings -> Images & Items -> Maximum Image Size"
)


class BeeFileIOError(Exception):
    def __init__(self, msg, filename):
        self.msg = msg
        self.filename = filename
