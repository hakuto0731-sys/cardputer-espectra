#!/usr/bin/env bash
set -euo pipefail
sdr="$(cd "${1:?Usage: build-cardputer.sh /path/to/esp-sdr}" && pwd)"
test -f "$sdr/sdkconfig.defaults.cardputer" || { echo "Apply cardputer-look.patch first" >&2; exit 1; }
idf.py -C "$sdr" -B "$sdr/build-cardputer" -DIDF_TARGET=esp32s3 \
  "-DSDKCONFIG=$sdr/build-cardputer/sdkconfig" \
  "-DSDKCONFIG_DEFAULTS=$sdr/sdkconfig.defaults.esp32s3;$sdr/sdkconfig.defaults.cardputer" build
