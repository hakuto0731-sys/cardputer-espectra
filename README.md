# ESPectra for M5Stack Cardputer-Adv

This is an experimental Cardputer-Adv build of ESPectra for PC-side spectrum
monitoring. The firmware runs on the ESP32-S3 and sends CAP/LOOK data over USB
Serial/JTAG. See [the Japanese guide](README.ja.md) and `LOCAL.ja.md` for the
tested workflow.

This project is 100% vibe-coded. The author, hakuto0731, directs the goals and
checks the hardware, while Codex generated most implementation, tests and
documentation. Code quality, safety and measurement accuracy are not guaranteed.

Do not flash a generic ESP32-S3 build on a Cardputer. Use the Cardputer-specific
defaults and patch in `esp-sdr-source`, and make a verified full-flash backup
before writing. No prebuilt firmware, private backup, or measurement logs are
included in this repository.

Licensed under GPL-3.0-or-later. This is a Cardputer-specific companion to the
generic ESP32-S3 work in the upstream fork.
