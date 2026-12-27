# Cardputer-Adv installation

See [the Japanese guide](INSTALL.ja.md). This is an experimental Cardputer-Adv
build for the ESP32-S3FN8 with 8 MB flash. Back up the complete flash before
flashing, use the Cardputer-specific defaults, and keep the backup private.

The repository contains source and build scripts, not a prebuilt firmware image.
Build with ESP-IDF 25fe69f946311abdaf9ad56591f25fedbc20ac98, then run
`idf.py -C esp-sdr-source -B esp-sdr-source/build-cardputer -p COMx flash`.
Verify `S3SDR`, `LOOK`, `LOOKMAX`, `TRANSPORT USB`, and `OK` with
`cardputer_check.py`. Logs are written to the PC, not to the Cardputer.
