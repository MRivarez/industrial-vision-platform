import os

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError


class ImageFileError(ValueError):
    pass


def _to_uint8(array):
    if array.dtype == np.uint8:
        return array
    if np.issubdtype(array.dtype, np.integer):
        max_value = np.iinfo(array.dtype).max
        return np.round(array.astype(np.float32) * 255.0 / max_value).clip(0, 255).astype(np.uint8)
    if array.max(initial=0) <= 1.0:
        return np.round(array.astype(np.float32) * 255.0).clip(0, 255).astype(np.uint8)
    return np.round(array).clip(0, 255).astype(np.uint8)


def _load_with_cv2(file_path):
    data = np.fromfile(file_path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
    if image is None:
        return None

    image = _to_uint8(image)
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    if image.ndim == 3 and image.shape[2] == 1:
        return cv2.cvtColor(image[:, :, 0], cv2.COLOR_GRAY2RGB)
    if image.ndim == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    if image.ndim == 3 and image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
    return None


def load_image_rgb(file_path):
    if not os.path.exists(file_path):
        raise ImageFileError("图像文件不存在")
    if os.path.getsize(file_path) == 0:
        raise ImageFileError("图像文件为空，可能上传未完成")

    rgb = _load_with_cv2(file_path)
    if rgb is not None:
        return Image.fromarray(rgb, mode="RGB")

    try:
        return Image.open(file_path).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageFileError("图像文件无法识别或已损坏") from exc


def validate_image_file(file_path):
    load_image_rgb(file_path)
