#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-side C command/framing test; no RF or Xtensa emulation."""
import io
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from ismviz.espsdr import EspSdr, SdrError

HERE = Path(__file__).resolve().parent
SDR = Path(os.environ.get("ESP_SDR_ROOT", HERE.parent / "esp-sdr-source")).resolve()


class SerialStub:
    def __init__(self, data):
        self.buf = io.BytesIO(data)

    def write(self, data):
        return len(data)

    def readline(self):
        return self.buf.readline()

    @property
    def in_waiting(self):
        return len(self.buf.getbuffer()) - self.buf.tell()

    def read(self, n):
        return self.buf.read(n)


class TestLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = Path(cls.tmp.name) / ("harness.exe" if os.name == "nt" else "harness")
        target = SDR / "main/targets/esp32s3"
        cc = os.environ.get("CC") or shutil.which("cc") or "gcc"
        subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror",
                        "-I", str(HERE / "stubs"), "-I", str(target),
                        "-I", str(SDR / "main/common"), str(HERE / "look_harness.c"),
                        str(target / "s3_look.c"), "-o", str(cls.exe)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_command(self, cmd, *args):
        return subprocess.check_output([str(self.exe), cmd, *args])

    def decode(self, raw, n, half, dwell):
        sdr = EspSdr(SerialStub(raw))
        sdr.caps = {"LOOK", "LOOKMAX"}
        power = sdr.looks(100, n, 80_000_000, half, dwell)
        return sdr, power

    def test_look_and_max(self):
        for n, half, dwell in [(256, 70, 1), (256, 70, 4), (512, 255, 4)]:
            with self.subTest(n=n, half=half, dwell=dwell):
                raw = self.run_command(f"LOOK 100 0 {n} {half} {dwell}")
                sdr, power = self.decode(raw, n, half, dwell)
                self.assertGreater(len(power), 8)
                self.assertEqual(sdr.last_look["looks"], len(power))
                self.assertEqual(sdr.last_look["snapshots"], len(power))
                expected_codes = np.array([40 + (j % 7)*2 + (dwell-1)*2
                                           for j in range(2*half+1)])
                # Same lowest-relative quantization as the firmware.
                floor = min(c for j,c in enumerate(expected_codes) if abs(j-half)>1)
                expected_codes = floor + np.clip((expected_codes-floor+1)//2,0,63)*2
                exp = 10 ** ((expected_codes[::-1]/2 - 84.3)/10)
                np.testing.assert_allclose(power[:, n//2-half:n//2+half+1],
                                           np.broadcast_to(exp, (len(power), len(exp))), rtol=1e-6)
                self.assertTrue(np.all(power[:, :n//2-half] == 0))

    def test_reject_invalid(self):
        for arg in ("LOOK 10 2 256 50", "LOOK 10 0 128 50",
                    "LOOK 10 0 256 128", "LOOK 10 0 256 0",
                    "LOOK 10 0 256 50 64", "LOOK 10 0 256 50 -2",
                    "LOOK 10 0 256 50 1 junk"):
            self.assertEqual(self.run_command(arg), b"ERR look_args\n")

    def test_four_argument_look_and_rate_codes(self):
        for code, hz in [(0, 80_000_000), (1, 40_000_000), (6, 16_000_000)]:
            with self.subTest(rate=hz):
                raw = self.run_command(f"LOOK 100 {code} 256 70")
                self.assertTrue(raw.startswith(f"LOOK 256 {hz} 70 2442\n".encode()))
                self.assertEqual(raw, self.run_command(f"LOOK 100 {code} 256 70 1"))

    def test_stop_flushes_partial(self):
        raw = self.run_command("LOOK 0 0 256 70 4","0","stop")
        sdr,power = self.decode(raw,256,70,4)
        self.assertEqual(len(power),1)
        self.assertEqual(sdr.last_look["snapshots"],1)

    def test_capture_error_is_stream_status(self):
        raw = self.run_command("LOOK 100 0 256 70 4","1")
        self.assertIn(b"LOOKEND 1 ",raw)
        self.assertNotIn(b"ERR capture_timeout",raw)
        with self.assertRaises(SdrError):
            self.decode(raw,256,70,4)


if __name__ == "__main__":
    unittest.main()
