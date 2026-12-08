import unittest

from fastapi.testclient import TestClient

from app import app
from burnup_data import build_grid, calc_kpi, filter_rows, get_status, load_rows

class TestDashboard(unittest.TestCase):
    def test_status_colors(self):
        self.assertEqual(get_status(5.0)[0], "ok")
        self.assertEqual(get_status(8.5)[0], "warning")
        self.assertEqual(get_status(10.0)[0], "critical")

    def test_data_and_kpi(self):
        rows = load_rows()
        mk15 = filter_rows(rows, "МК-15")
        self.assertEqual(len(mk15), 49)

        kpi = calc_kpi(mk15)
        self.assertEqual(kpi["total"], 49)
        self.assertEqual(kpi["ok_count"] + kpi["warning_count"] + kpi["reload_count"], 49)

        zmo = filter_rows(rows, "МК-15", zone="ЗМО")
        self.assertEqual(len(zmo), 9)

        grid = build_grid(mk15, zone="ЗМО")
        self.assertEqual(len(grid), 7)
        self.assertEqual(len(grid[0]), 7)

    def test_pages(self):
        client = TestClient(app)

        main_page = client.get("/")
        self.assertEqual(main_page.status_code, 200)
        self.assertIn("БН-800", main_page.text)
        self.assertIn("core-cell", main_page.text)

        card_page = client.get("/tvs/ТВС-25")
        self.assertEqual(card_page.status_code, 200)
        self.assertIn("ТВС-25", card_page.text)

        missing = client.get("/tvs/ТВС-999")
        self.assertEqual(missing.status_code, 404)

if __name__ == "__main__":
    unittest.main()
