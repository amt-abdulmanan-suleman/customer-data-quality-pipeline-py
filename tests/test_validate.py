import unittest

import pandas as pd

from validate import DataQualityValidator


class DataQualityValidatorTests(unittest.TestCase):
    def test_report_log_messages_are_ascii_safe(self):
        validator = DataQualityValidator(pd.DataFrame({"email": ["valid@example.com"]}))
        validator._record("SAMPLE", "sample check", failed=0, total=1)

        with self.assertLogs("validate", level="INFO") as captured:
            validator.generate_report()

        self.assertTrue(
            all(ord(char) < 128 for message in captured.output for char in message)
        )


if __name__ == "__main__":
    unittest.main()
