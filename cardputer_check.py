#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless ESPectra bring-up; run with PYTHONPATH pointing at its repository."""
import argparse
import csv
import sys
import time
from pathlib import Path

from ismviz.analyzer import ANALOG_BANDWIDTH_MHZ, BANDS, Analyzer
from ismviz.espsdr import EspSdr, SdrError
from ismviz.sim import SimPort


def main():
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="USB Serial/JTAG port (COM3, /dev/ttyACM0, ...)")
    src.add_argument("--sim", action="store_true")
    p.add_argument("--mode", choices=("auto", "cap", "look"), default="auto")
    p.add_argument("--seconds", type=float, default=10)
    p.add_argument("--rate", type=int, choices=(40, 80), default=80)
    p.add_argument("--gain", type=int, default=20)
    aliases = {"n1": "lte_b1", "n1_ul": "lte_b1_ul", "n41": "lte_b41"}
    p.add_argument("--band", choices=["2g4", "lte_b1", "lte_b1_ul", "lte_b40", "lte_b41", *aliases], default="2g4")
    p.add_argument("--samples", type=int, default=4096)
    p.add_argument("--csv", type=Path, help="write one summary row per 0.5 MHz cell")
    a = p.parse_args()
    if not 0 < a.seconds <= 120:
        p.error("--seconds must be greater than 0 and at most 120")
    if not 512 <= a.samples <= 16380:
        p.error("--samples must be 512..16380")
    if a.sim:
        sdr = EspSdr(SimPort(paced=True))
        sdr.identify()
    else:
        sdr = EspSdr.connect(a.port)
    try:
        if not a.sim and sdr.chip != "S3SDR":
            raise SdrError(f"expected S3SDR, got {sdr.chip}")
        print(f"INFO: {sdr.chip}, max_samples={sdr.max_samples}")
        print("CAPS:", " ".join(sorted(sdr.caps)))
        if not a.sim:
            print(sdr.command("TRANSPORT?"))
        rate = a.rate * 1_000_000
        if sdr.limits.get("rates") and rate not in sdr.limits["rates"]:
            raise SdrError("sample rate not supported")
        if sdr.limits.get("gain"):
            lo, hi = sdr.limits["gain"][:2]
            if not lo <= a.gain <= hi:
                p.error(f"gain must be {lo}..{hi}")
        sdr.set_bandwidth(ANALOG_BANDWIDTH_MHZ[rate])
        sdr.set_gain(a.gain)
        analyzer = Analyzer(BANDS[aliases.get(a.band, a.band)], rate, window_s=a.seconds + 5, mask_mhz=())
        mode = analyzer.use_mode(sdr, a.mode)
        print(f"Mode: {mode}, centers (MHz): {analyzer.centers}, FFT={analyzer.nfft}, dwell={analyzer.dwell}")
        deadline = time.monotonic() + a.seconds
        start = time.monotonic()
        samples = sweeps = clipped = 0
        while time.monotonic() < deadline or not sweeps:
            for index in range(len(analyzer.centers)):
                n, c = analyzer.acquire(sdr, index, min(a.samples, sdr.max_samples), mode)
                samples += n
                clipped += c
            sweeps += 1
        elapsed = time.monotonic() - start
        stats = analyzer.stats()
        if stats is None:
            raise SdrError("no valid spectrum data")
        print(f"OK: sweeps={sweeps}, looks={stats['looks']}, looks/s={stats['looks']/elapsed:.1f}, analyzed_samples={samples}")
        if mode == "cap":
            print(f"Clipped samples: {clipped}/{samples}")
        for number, center, occ in stats["channels"]:
            if occ is not None:
                label = "CH" if a.band == "2g4" else "Block"
                print(f"{label}{number:02d} {center:7.2f} MHz: {occ*100:6.1f} % estimated busy")
        if a.csv:
            with a.csv.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["frequency_mhz", "avg_relative_db", "max_relative_db", "floor_relative_db", "estimated_busy_percent"])
                w.writerows(zip(analyzer.freqs, stats["avg_db"], stats["max_db"], stats["floor_db"], stats["occupancy"] * 100))
            print("CSV:", a.csv)
        print("Uncalibrated relative power and sampled occupancy; not dBm or exact airtime.")
    finally:
        sdr.close()


if __name__ == "__main__":
    try:
        main()
    except (SdrError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
