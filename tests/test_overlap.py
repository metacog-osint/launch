"""launch/overlap.py: intersection over union of two closure areas. Offline."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import overlap as O  # noqa: E402

SQ = [[10.0, 0.0], [11.0, 0.0], [11.0, 1.0], [10.0, 1.0], [10.0, 0.0]]
L = [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2], [0, 2], [0, 0]]


class Iou(unittest.TestCase):
    def test_same_and_reversed(self):
        self.assertAlmostEqual(O.iou(SQ, SQ), 1.0, places=6)
        self.assertAlmostEqual(O.iou(SQ, SQ[::-1]), 1.0, places=6)
        self.assertAlmostEqual(O.iou(SQ, SQ[2:4] + SQ[:3]), 1.0, places=6)

    def test_shifted_half(self):
        half = [[x + 0.5, y] for x, y in SQ]
        self.assertAlmostEqual(O.iou(SQ, half), 1 / 3, places=3)

    def test_inside(self):
        small = [[10.25, 0.25], [10.75, 0.25], [10.75, 0.75], [10.25, 0.75]]
        self.assertAlmostEqual(O.iou(SQ, small), 0.25, places=3)

    def test_apart_and_degenerate(self):
        self.assertEqual(O.iou(SQ, [[x + 2, y] for x, y in SQ]), 0.0)
        self.assertEqual(O.iou(SQ, [[10, 0], [11, 0]]), 0.0)
        self.assertEqual(O.iou(SQ, []), 0.0)

    def test_not_convex(self):
        self.assertFalse(O.convex(O._plane(L, L)[0]))
        moved = [[x + 0.5, y] for x, y in L]       # both L-shaped: counted on the lattice
        self.assertAlmostEqual(O.iou(L, moved), 0.5, delta=0.04)   # 2 shared of 4 covered (each L is 3)
        self.assertAlmostEqual(O.iou(L, L), 1.0, places=6)

    def test_over_the_date_line(self):
        a = [[179.5, 0.0], [-179.5, 0.0], [-179.5, 1.0], [179.5, 1.0]]
        self.assertAlmostEqual(O.iou(a, [[x, y] for x, y in a]), 1.0, places=6)
        b = [[180.0, 0.0], [-179.0, 0.0], [-179.0, 1.0], [180.0, 1.0]]
        self.assertAlmostEqual(O.iou(a, b), 1 / 3, places=2)


if __name__ == "__main__":
    unittest.main()
