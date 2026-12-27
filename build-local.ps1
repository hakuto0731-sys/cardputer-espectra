$ErrorActionPreference = 'Stop'
$env:IDF_TOOLS_PATH = "$PSScriptRoot\.sdk\tools"
$env:Path = "$env:LOCALAPPDATA\Programs\Python\Python312;$env:Path"
. "$PSScriptRoot\.sdk\idf\export.ps1"
if (!$env:IDF_PATH) { throw 'ESP-IDF activation failed' }
& "$PSScriptRoot\build-cardputer.ps1" -Sdr "$PSScriptRoot\esp-sdr-source"
exit $LASTEXITCODE
