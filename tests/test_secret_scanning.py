import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import api_task_publishing as task_module


class TestSecretScanning(unittest.TestCase):

    def test_normal_text(self):
        self.assertFalse(
            task_module.scan_for_secrets("Welcome to Springer Capital")
        )

    def test_exposed_api_key(self):
        self.assertTrue(
            task_module.scan_for_secrets("api_key=Abcdef123456789")
        )

    def test_bearer_token(self):
        self.assertTrue(
            task_module.scan_for_secrets("Bearer abcdef123456789xyz")
        )

    def test_exposed_password(self):
        self.assertTrue(
            task_module.scan_for_secrets("password=MySecretPassword123")
        )

    def test_uppercase_api_key(self):
        self.assertTrue(
            task_module.scan_for_secrets("API_KEY=Abcdef123456789")
        )

    def test_short_credential_value(self):
        self.assertFalse(
            task_module.scan_for_secrets("api_key=short")
        )


class TestReadDocument(unittest.TestCase):

    def test_read_existing_document(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "sample.txt"
            file_path.write_text("Test document content", encoding="utf-8")

            with patch.object(task_module, "DOCS_DIR", Path(temp_dir)):
                result = task_module.read_document("sample.txt")

            self.assertEqual(result, "Test document content")

    def test_missing_document(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(task_module, "DOCS_DIR", Path(temp_dir)):
                with self.assertRaises(FileNotFoundError):
                    task_module.read_document("missing.txt")


if __name__ == "__main__":
    unittest.main()