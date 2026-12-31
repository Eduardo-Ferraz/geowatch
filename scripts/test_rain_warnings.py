import unittest

from rain_warnings import join, rain_gap, rain_test, readers_differ, stop


def reading(start, end, level=2):
    return {"start": start, "end": end, "level": level}


class JoinTwoReadings(unittest.TestCase):
    def test_overlap_takes_the_widest_range(self):
        got = join(reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("2024-01-10 19:00", "2024-01-10 23:00"))
        self.assertEqual(got["range"], ("2024-01-10 18:00", "2024-01-10 23:00"))
        self.assertEqual(got["how"], "both")

    def test_one_hour_apart_still_joins_and_more_does_not(self):
        near = join(reading("2024-01-10 18:00", "2024-01-10 19:00"), reading("2024-01-10 20:00", "2024-01-10 21:00"))
        self.assertEqual(near["range"], ("2024-01-10 18:00", "2024-01-10 21:00"))
        far = join(reading("2024-01-10 18:00", "2024-01-10 19:00"), reading("2024-01-10 20:01", "2024-01-10 21:00"))
        self.assertIsNone(far["range"])
        self.assertEqual(far["how"], "readers differ")

    def test_apart_the_better_source_wins(self):
        got = join(reading("2024-01-10 01:00", "2024-01-10 02:00", 3), reading("2024-01-10 08:00", "2024-01-10 09:00", 1))
        self.assertEqual(got["range"], ("2024-01-10 08:00", "2024-01-10 09:00"))
        self.assertEqual(got["how"], "readers differ")

    def test_twelve_hours_is_the_limit_for_every_row(self):
        whole = join(reading("2024-01-10 00:00", "2024-01-10 06:00"), reading("2024-01-10 05:00", "2024-01-10 12:00"))
        self.assertEqual(whole["range"], ("2024-01-10 00:00", "2024-01-10 12:00"))
        wide = join(reading("2024-01-10 00:00", "2024-01-10 06:00"), reading("2024-01-10 05:00", "2024-01-10 12:01"))
        self.assertIsNone(wide["range"])
        self.assertEqual(wide["how"], "too wide")

    def test_only_the_day_is_not_an_hour(self):
        day = reading("2024-01-10 00:00", "2024-01-11 00:00")
        self.assertEqual(join(day, day)["how"], "no hour")
        no_start = reading("", "2024-01-10 09:00")
        self.assertEqual(join(no_start, no_start)["how"], "no hour")

    def test_one_reader_alone_needs_the_check_of_the_source(self):
        one, none = reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("", "")
        self.assertIsNone(join(one, none)["range"])
        self.assertEqual(join(one, none)["how"], "one reader")
        self.assertIsNone(join(one, none, accepted=False)["range"])
        for pair in ((one, none), (none, one)):
            self.assertEqual(join(*pair, accepted=True)["range"], ("2024-01-10 18:00", "2024-01-10 20:00"))

    def test_the_reading_fails_only_above_one_third(self):
        same = (reading("2024-01-10 18:00", "2024-01-10 20:00"),) * 2
        apart = (reading("2024-01-10 01:00", "2024-01-10 02:00"), reading("2024-01-10 08:00", "2024-01-10 09:00"))
        alone = (reading("2024-01-10 18:00", "2024-01-10 20:00"), reading("", ""))
        self.assertEqual(readers_differ([same, same, apart, alone]), (1, 3, False))
        self.assertEqual(readers_differ([same, apart, alone]), (1, 2, True))


class RainAgainstDocumentedHour(unittest.TestCase):
    def test_gap_is_zero_when_ranges_touch_and_counts_from_the_nearest_ends(self):
        hour = ("2024-01-10 18:00", "2024-01-10 20:00")
        self.assertEqual(rain_gap(hour, ("2024-01-10 12:00", "2024-01-10 18:00")), 0)
        self.assertEqual(rain_gap(hour, ("2024-01-10 08:00", "2024-01-10 11:30")), 6.5)
        self.assertEqual(rain_gap(hour, ("2024-01-11 02:00", "2024-01-11 05:00")), 6)

    def rows(self, gaps, events=None):
        """One row per gap: the hour is 01:00 to 02:00 on the third day, and one hour of rain starts `gap` hours after it."""
        return [{"event": (events or list(range(len(gaps))))[i], "deaths": 100 - i, "range": ("2024-01-10 01:00", "2024-01-10 02:00"),
                 "rain": ("2024-01-10 %02d:00" % (2 + g), "2024-01-10 %02d:00" % (3 + g)), "window": "2024-01-08 00:00"} for i, g in enumerate(gaps)]

    def test_all_four_conditions(self):
        # Rain of 1 hour can start at 96 places. The hour 01:00-02:00 on the third day is hours 49 to 50 of the window.
        # A gap of at most 6 h means a start from 42 to 56, 15 places: a chance of 15/96 in each row.
        good = rain_test(self.rows([0] * 10))
        self.assertAlmostEqual(good["chance"][0], 15 / 96)
        self.assertEqual((good["agree"], good["rows"], good["events_agree"], good["events"]), (10, 10, 10, 10))
        self.assertAlmostEqual(good["luck"], (15 / 96) ** 10)
        self.assertTrue(good["usable"])

    def test_half_is_not_more_than_half(self):
        self.assertFalse(rain_test(self.rows([0] * 5 + [7] * 5))["usable"])
        self.assertTrue(rain_test(self.rows([6] * 6 + [7] * 4))["usable"])

    def test_few_rows_or_few_events_fail(self):
        self.assertFalse(rain_test(self.rows([0] * 9))["usable"])
        self.assertFalse(rain_test(self.rows([0] * 10, [1, 2, 3, 4, 5, 5, 5, 5, 5, 5]))["usable"])

    def test_an_event_counts_once_by_its_row_with_most_deaths(self):
        got = rain_test(self.rows([7, 0, 0, 0, 0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 2, 3, 4, 5, 6]))
        self.assertEqual((got["events_agree"], got["events"]), (5, 6))


class StoppingRule(unittest.TestCase):
    def test_twelve_rows_from_eight_events(self):
        eight = [1, 2, 3, 4, 5, 6, 7, 8]
        self.assertEqual(stop(eight + [8] * 4, False), [])
        self.assertEqual(stop(eight + [8] * 3, False), ["11 rows, fewer than 12"])
        self.assertEqual(stop(eight[:7] + [1] * 5, False), ["7 events, fewer than 8"])
        self.assertEqual(stop(eight + [8] * 4, True), ["the two readers differ in more than one third of the rows"])


if __name__ == "__main__":
    unittest.main()
