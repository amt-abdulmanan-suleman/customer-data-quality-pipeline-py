import unittest

import pandas as pd

from deduplication import deduplicate_customers


class DeduplicationTests(unittest.TestCase):
    def test_preserves_email_and_normalizes_opt_out_for_export(self):
        input_df = pd.DataFrame(
            [
                {
                    "email": "shared@example.com",
                    "first_name": "Crm",
                    "last_name": "User",
                    "phone": None,
                    "region": "US",
                    "registration_date": pd.Timestamp("2024-01-01"),
                    "opt_out": False,
                    "source": "crm",
                    "email_valid": True,
                    "email_raw": "shared@example.com",
                },
                {
                    "email": "shared@example.com",
                    "first_name": "Web",
                    "last_name": "User",
                    "phone": "5551234567",
                    "region": "US",
                    "registration_date": pd.Timestamp("2024-01-02"),
                    "opt_out": 1,
                    "source": "website",
                    "email_valid": True,
                    "email_raw": "shared@example.com",
                },
                {
                    "email": "not-an-email",
                    "first_name": "Invalid",
                    "last_name": "User",
                    "phone": None,
                    "region": "US",
                    "registration_date": pd.Timestamp("2024-01-03"),
                    "opt_out": 0,
                    "source": "website",
                    "email_valid": False,
                    "email_raw": "not-an-email",
                },
            ]
        )

        result = deduplicate_customers(input_df)

        self.assertIn("shared@example.com", set(result["email"]))
        self.assertEqual({"bool"}, set(result["opt_out"].map(lambda value: type(value).__name__)))


if __name__ == "__main__":
    unittest.main()
