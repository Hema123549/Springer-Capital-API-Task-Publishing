import unittest

from api_task_publishing import scan_for_secrets


class TestSecretScanning(unittest.TestCase):

    def test_normal_text(self):
        self.assertFalse(
            scan_for_secrets("Welcome to Springer Capital")
        )

    def test_exposed_api_key(self):
        self.assertTrue(
            scan_for_secrets("api_key=Abcdef123456789")
        )

    def test_bearer_token(self):
        self.assertTrue(
            scan_for_secrets("Bearer abcdef123456789xyz")
        )

    def test_exposed_password(self):
        self.assertTrue(
            scan_for_secrets("password=MySecretPassword123")
        )

    def test_uppercase_api_key(self):
        self.assertTrue(
            scan_for_secrets("API_KEY=Abcdef123456789")
        )

    def test_short_credential_value(self):
        self.assertFalse(
            scan_for_secrets("api_key=short")
        )


if __name__ == "__main__":
    unittest.main()