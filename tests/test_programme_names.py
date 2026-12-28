"""Programme names GCAT files under another series (launch/programs.py, launch-1.86): the series a launch is scored on
(repeats.series_of()) is its first programme with a name of its own."""
import unittest

from launch import programs as P
from launch import repeats


def first(*texts):
    return repeats.series_of({"programmes": P.programmes(*texts)[0]})


class ProgrammeNames(unittest.TestCase):
    def test_uragan_is_glonass(self):
        # GCAT lists the payload as Kosmos-2544 and the series only in the mission field.
        self.assertEqual(first("Uragan-M No. 759", "Kosmos-2544"), "GLONASS")
        self.assertEqual(first("Uragan-M No. 761", "Kosmos-2564"), "GLONASS")
        self.assertEqual(first("Kupol No. 4", "Kosmos-2546"), "Kosmos (Russian military)")

    def test_yinhe_with_a_space_or_a_dash(self):
        for name in ("Yinhe 1", "Yinhe 2-01", "Yinhe-8"):
            self.assertEqual(first(name), "GalaxySpace", name)

    def test_tian_lian_with_a_space(self):
        self.assertEqual(first("Tian Lian 1-05"), "Tianlian")
        self.assertEqual(first("Tian Lian 2-02"), "Tianlian")
        self.assertEqual(first("Tianlian 2-03"), "Tianlian")

    def test_jilin_gaofen_is_jilin(self):
        self.assertEqual(first("Jilin-1 Gaofen 02A"), "Jilin-1")
        self.assertEqual(first("Jilin Gaofen 02E"), "Jilin-1")
        self.assertEqual(first("Gaofen 12-05"), "Gaofen")


if __name__ == "__main__":
    unittest.main()
