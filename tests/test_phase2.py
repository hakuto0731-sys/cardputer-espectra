import unittest

import numpy as np

from phase2 import N, STEP, PROFILES, compare, spectrum


class TuningTest(unittest.TestCase):
    def test_sweep_grids(self):
        for name, start, end, fine_start, fine_end in (
            ("lower", 1800, 2200, 1836, 1843),
            ("upper", 2600, 2700, 2640, 2660),
        ):
            points = PROFILES[name]
            self.assertEqual(points, tuple(sorted(set(points))))
            self.assertEqual((points[0], points[-1]), (start, end))
            self.assertTrue(set(range(fine_start, fine_end + 1)) <= set(points))

    def test_shifted_and_fixed(self):
        rng = np.random.default_rng(42)
        shape = rng.normal(size=N)
        self.assertEqual(compare(shape, np.roll(shape, -STEP))[0], 1)
        self.assertEqual(compare(shape, shape)[1], 1)
        self.assertEqual(compare(shape, np.zeros(N)), (None, None))

    def test_negative_offset(self):
        tone = np.exp(-2j * np.pi * 24 * np.arange(N * 4) / N)
        self.assertEqual(spectrum(tone).argmax(), N - 24)
