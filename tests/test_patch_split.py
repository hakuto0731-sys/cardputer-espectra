# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify the two installation paths using only the bundled source and Git."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "firmware/look-s3/look-s3.patch"
BOARD = ROOT / "firmware/cardputer-only.patch"
COMBINED = ROOT / "cardputer-look.patch"


class PatchSplit(unittest.TestCase):
    def test_installation_paths(self):
        self.assertNotIn(b"cardputer", COMMON.read_bytes().lower())
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(["git", *args], cwd=tmp, check=True)

            git("init", "-q")
            git("config", "core.autocrlf", "false")
            expected = {}
            for line in COMBINED.read_text(encoding="utf-8").splitlines():
                if line.startswith("+++ b/"):
                    name = line[6:]
                    source = ROOT / "esp-sdr-source" / name
                    target = Path(tmp) / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    expected[target] = source.read_bytes().replace(b"\r\n", b"\n")
                    target.write_bytes(expected[target])
            git("apply", "--reverse", COMBINED)
            git("apply", COMMON)
            receiver = Path(tmp) / "main/targets/esp32s3/receiver.c"
            generic = receiver.read_text(encoding="utf-8")
            self.assertIn("LOOK LOOKMAX", generic)
            self.assertIn("CAPS VERSION GPIO", generic)
            self.assertNotIn("ESP_SDR_CARDPUTER", generic)
            git("apply", BOARD)
            config = (Path(tmp) / "sdkconfig.defaults.cardputer").read_text(encoding="utf-8")
            self.assertIn("CONFIG_ESP_SDR_CARDPUTER=y", config)
            self.assertIn("CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y", config)
            self.assertIn("# CONFIG_ESP_SDR_UART_ENABLED is not set", config)
            self.assertIn("#if !CONFIG_ESP_SDR_CARDPUTER", receiver.read_text(encoding="utf-8"))
            for target, content in expected.items():
                self.assertEqual(target.read_bytes(), content, target.name)
