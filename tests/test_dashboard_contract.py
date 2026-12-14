import unittest

from dashboard_ui import VIEWS


class DashboardContractTests(unittest.TestCase):
    def test_dashboard_exposes_working_ingest_verification_and_document_views(self):
        names = dict(VIEWS)
        self.assertEqual(set(names), {"overview", "ingest", "verify", "documents"})
        self.assertEqual(names["ingest"], "Nieuwe ingest")
        self.assertEqual(names["verify"], "Kopie controleren")
        self.assertEqual(names["documents"], "Documenten")
        self.assertEqual(len(VIEWS), len(names))


if __name__ == "__main__":
    unittest.main()
