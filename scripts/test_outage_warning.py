"""Unit tests for scripts/outage_warning.py."""
from datetime import timedelta
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outage_warning as ow


class OutageWarningTests(unittest.TestCase):
    def test_linear_quantile_matches_standard_interpolation(self):
        self.assertAlmostEqual(ow.linear_quantile([10.0, 20.0, 30.0, 40.0], 0.5), 25.0)
        self.assertAlmostEqual(ow.linear_quantile([10.0, 20.0, 30.0, 40.0], 0.75), 32.5)
        with self.assertRaises(ValueError):
            ow.linear_quantile([], 0.5)

    def test_build_table_filters_regions_completeness_and_comparability(self):
        days = [
            (ow.START_DAY + timedelta(i)).isoformat()
            for i in range((ow.END_DAY - ow.START_DAY).days + 1)
        ]
        cities_info = {
            "3547809": {"name": "Santo André/SP", "customers": 52000.0},
            "2304400": {"name": "Fortaleza/CE", "customers": 900000.0},
            "3151800": {"name": "Poços de Caldas/MG", "customers": 70000.0},
            "3304557": {"name": "Rio de Janeiro/RJ", "customers": 2000000.0},
        }
        geowatch_cities = {cid: ["City", -23.0, -46.0, 0] for cid in cities_info}

        daily = []
        forecasts = []
        for idx, d in enumerate(days):
            yr = int(d[:4])
            # Valid South/Southeast city
            daily.append({"city": "3547809", "day": d, "interruptions": "10", "customers": "52000"})
            # Northeast city (must be excluded by region gate)
            daily.append({"city": "2304400", "day": d, "interruptions": "10", "customers": "900000"})
            # Missing 2026 rows (must be excluded by <50% completeness filter)
            if yr != 2026:
                daily.append({"city": "3151800", "day": d, "interruptions": "10", "customers": "70000"})
            # Huge customer jump in 2026 (must be excluded by >1.3x comparability filter)
            daily.append({
                "city": "3304557",
                "day": d,
                "interruptions": "10",
                "customers": "3000000" if yr == 2026 else "2000000",
            })
            if d < ow.LEARN_CUTOFF:
                g1 = 55.0 if idx < 10 else 30.0
                g2 = 58.0 if idx < 10 else 31.0
                for cid in cities_info:
                    forecasts.append({"city": cid, "day": d, "gust1": str(g1), "gust2": str(g2)})

        result = ow.build_table(cities_info, daily, forecasts, geowatch_cities)
        self.assertEqual(result["year"], 2024)
        self.assertEqual(list(result["cities"].keys()), ["3547809"])
        # 2024-01-20..2024-12-31 has 347 days; q = 1 - 10/366 interpolates at index 336.546
        self.assertEqual(result["cities"]["3547809"], [43.7, 45.8])

    def test_bundled_table_matches_cities_and_region_gate(self):
        table = json.loads(ow.OUT_PATH.read_text(encoding="utf-8"))
        cities = json.loads(ow.CITIES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(table["year"], 2024)
        self.assertEqual(len(table["cities"]), 34)
        self.assertIn("3547809", table["cities"])
        self.assertIn("3550308", table["cities"])
        allowed_prefixes = {"31", "32", "33", "35", "41", "42", "43"}
        for cid, pair in table["cities"].items():
            self.assertIn(cid, cities)
            self.assertIn(cid[:2], allowed_prefixes)
            self.assertEqual(len(pair), 2)
            self.assertTrue(all(25.0 <= v <= 85.0 for v in pair))


if __name__ == "__main__":
    unittest.main()
