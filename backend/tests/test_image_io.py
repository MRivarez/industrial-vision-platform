import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from app.engine.image_io import ImageFileError, load_image_rgb, validate_image_file


class ImageIOTest(unittest.TestCase):
    def test_validate_image_file_rejects_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            image_path = Path(tmp_dir) / "empty.BMP"
            image_path.write_bytes(b"")

            with self.assertRaisesRegex(ImageFileError, "图像文件为空"):
                validate_image_file(str(image_path))

    def test_load_image_rgb_converts_16bit_grayscale_to_rgb(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            image_path = Path(tmp_dir) / "gray16.png"
            source = np.array([[0, 32768], [65535, 16384]], dtype=np.uint16)
            Image.fromarray(source).save(image_path)

            image = load_image_rgb(str(image_path))

            self.assertEqual(image.mode, "RGB")
            self.assertEqual(image.size, (2, 2))
            pixels = np.array(image)
            self.assertEqual(pixels.shape, (2, 2, 3))
            self.assertEqual(pixels[0, 0].tolist(), [0, 0, 0])
            self.assertEqual(pixels[0, 1].tolist(), [128, 128, 128])
            self.assertEqual(pixels[1, 0].tolist(), [255, 255, 255])


if __name__ == "__main__":
    unittest.main()
