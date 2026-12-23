import unittest
from unittest.mock import patch
from lab import detect, explain, report


class PrivacyTests(unittest.TestCase):
    def test_examples(self):
        for label, sample in [
            ("email", "test@example.invalid"),
            ("phone", "+7 (000) 000-00-00"),
            ("passport", "00 00 000000"),
            ("snils", "000-000-000 00"),
            ("secret", "Authorization: Bearer fake"),
            ("secret", "пароль=пример"),
        ]:
            with self.subTest(label=label):
                self.assertIn(label, detect(sample))

    def test_metrics(self):
        self.assertFalse(detect("2026-12-23 HTTP 504, 8091 событий"))

    @patch("lab.urlopen")
    def test_input_blocked(self, send):
        with self.assertRaises(ValueError):
            explain("test@example.invalid")
        send.assert_not_called()

    @patch("lab.urlopen")
    def test_output_blocked(self, send):
        send.return_value.__enter__.return_value.read.return_value = b'{"message":{"content":"token=fake"}}'
        with self.assertRaises(ValueError):
            explain("Событий 2")

    def test_extra_fields_ignored(self):
        text = report({"day": "2026-12-23", "today": 1, "next_seven_days": 1},
                      {"events": 2, "errors": 1, "message": "test@example.invalid"})
        self.assertNotIn("@", text)
