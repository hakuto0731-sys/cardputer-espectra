# Cardputer-Adv 導入手順

[English](INSTALL.md) · [README](README.ja.md)

対象は M5Stack Cardputer-Adv（ESP32-S3FN8、8MB）です。通常版Cardputerは未検証です。
この手順はファームウェアを書き換えます。失敗に備えて必ず全フラッシュを保存します。

## 1. PCを準備

PowerShellでリポジトリのルートを開きます。Python 3.12、Git、ESP-IDF 6.2系が必要です。

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt "esptool>=5"
```

ESP-IDFは公式手順で導入し、25fe69f946311abdaf9ad56591f25fedbc20ac98を使います。
ESP-IDFのPowerShellで `idf.py --version` が動くことを確認してください。

## 2. Cardputerを確認してバックアップ

外付け機器を外し、データ通信対応USBケーブルで接続します。

```powershell
& $py -m serial.tools.list_ports -v
$port = Read-Host "CardputerのCOMポート（例 COM5）"
& $py -m esptool --chip esp32s3 -p $port flash-id
& $py -m esptool --chip esp32s3 -p $port get-security-info
```

ESP32-S3、8MB、Secure Boot Disabled、Flash Encryption Disabledを確認します。
不明なら書き込みを中止してください。

```powershell
$backup = Join-Path $HOME ("cardputer-before-{0}.bin" -f (Get-Date -Format yyyyMMdd-HHmmss))
& $py -m esptool --chip esp32s3 -p $port --after no-reset read-flash 0 ALL $backup
& $py -m esptool --chip esp32s3 -p $port verify-flash 0 $backup
Get-Item $backup | Select-Object FullName,Length
```

8MBならサイズは8388608バイトです。バックアップは公開しないでください。

## 3. ビルド

ESP-IDFのPowerShellで、リポジトリルートから実行します。

```powershell
& .\build-cardputer.ps1 -Sdr (Resolve-Path .\esp-sdr-source).Path
```

成功すると `esp-sdr-source\build-cardputer` に生成物ができます。
この手順はビルドだけで、まだ書き込みません。

## 4. 書き込み

対象ポートとバックアップを再確認してから実行します。

```powershell
idf.py -C .\esp-sdr-source -B .\esp-sdr-source\build-cardputer -p $port flash
```

書き込み後にCOM番号が変わったら `$port` を更新します。LCDは制御しません。

## 5. 動作確認

シリアルモニターを閉じてから、通常のPowerShellで実行します。

```powershell
& $py cardputer_check.py --port $port --mode cap --seconds 3
& $py cardputer_check.py --port $port --mode look --seconds 10 --csv cardputer-spectrum.csv
```

`INFO: S3SDR`、`LOOK`、`LOOKMAX`、`TRANSPORT USB`、`OK`を確認します。
連続監視は、動作確認を行ったPowerShellとは別のPowerShellで起動します。

```powershell
cd D:\dev\m5_cardputer\cardputer-espectra
.\monitor-cellular.cmd $port
```

このウィンドウは起動したままにします。さらに別のPowerShellでブラウザを開きます。

```powershell
Start-Process "http://127.0.0.1:8765/"
```

手動でブラウザを開く場合は、`http://127.0.0.1:8765/` に移動します。
書き込み後にCOM番号が変わった場合は、次で確認して `$port` を設定し直します。

```powershell
& $py -m serial.tools.list_ports -v
$port = "COM6"
.\monitor-cellular.cmd $port
```

停止は別のPowerShellで `.\stop-cellular.cmd` を実行します。
記録はCardputerではなくPC側の `data/cellular/` に保存されます。

## 6. 復元

同じCardputerのMACと容量を確認してから、保存したバックアップを指定します。

```powershell
& $py -m esptool --chip esp32s3 -p $port write-flash 0 $backup
```

## 注意

電力は未校正の相対値で、LTEと5G NRの識別や実際の回線混雑率は測定しません。
このプロジェクトは100％バイブコーディングで、作者は実装の大部分を理解していません。
