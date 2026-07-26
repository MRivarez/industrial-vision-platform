import unittest
from pathlib import Path

from app.core.config import Settings


class RuntimePortTest(unittest.TestCase):
    def test_direct_backend_start_uses_the_shared_9001_default(self):
        self.assertEqual(Settings().API_PORT, 9001)
        main_source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
        self.assertIn("port=settings.API_PORT", main_source)


if __name__ == "__main__":
    unittest.main()
