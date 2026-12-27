# Run in an ESP-IDF PowerShell/Terminal (ESP-IDF 25fe69f).
param([Parameter(Mandatory=$true)][string]$Sdr)
$ErrorActionPreference = 'Stop'
$Sdr = (Resolve-Path $Sdr).Path
if (!(Test-Path (Join-Path $Sdr 'sdkconfig.defaults.cardputer'))) {
    throw 'Apply cardputer-look.patch first.'
}
$build = Join-Path $Sdr 'build-cardputer'
$defaults = "$Sdr/sdkconfig.defaults.esp32s3;$Sdr/sdkconfig.defaults.cardputer"
idf.py -C $Sdr -B $build -DIDF_TARGET=esp32s3 "-DSDKCONFIG=$build/sdkconfig" "-DSDKCONFIG_DEFAULTS=$defaults" build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
