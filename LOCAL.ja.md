# このPCでの開発

ワークフォルダ直下でPowerShellを使う。測定はCOM5を占有するため、シリアルモニターは閉じておく。

## 携帯帯域のPCモニター

monitor-cellular.cmd を起動し http://127.0.0.1:8765/ を開く。既定は COM5。
停止は stop-cellular.cmd を実行し、数秒待つ。ブラウザを閉じても記録は続く。
他の測定や書き込みの前に停止する。

cellular.json で n1/B1 下り 2110–2170 MHz、上り 1920–1980 MHz、
n41/B41 TDD 2496–2690 MHz を15秒ずつ巡回する。手動操作後は Logger に制御を戻すと巡回を再開する。
履歴は既存の lte_b1、lte_b1_ul、lte_b41 に保存。cardputer_check.py の --band は n1、n1_ul、n41 も受け付ける。
n41 は実験用。中心周波数が2651 MHzを超える測定は保守的なPLL範囲外で、同調精度は未確認。
他の帯域は受信未検証。相対電力から通信方式や実際の回線負荷は判定できない。

data/cellular/ に1分集計の history.db、ウォーターフォール、履歴を保存する。
保持は30日、ウォーターフォールは3日経過後に低解像度化する。
履歴画面の静的データは起動時と約10分ごとに更新される。

## 実機測定

~~~powershell
.\.venv\Scripts\python.exe cardputer_check.py --port COM5 --mode cap --seconds 3
.\.venv\Scripts\python.exe cardputer_check.py --port COM5 --mode look --seconds 10 --csv "cardputer-spectrum-$(Get-Date -Format yyyyMMdd-HHmmss).csv"
~~~

画面は使わない。CSVの電力は相対値で、占有率は測定時点の推定値。
書き込み後にダウンロードモードのまま応答がなければ、次のコマンドで再起動できる。

~~~powershell
.\.venv\Scripts\python.exe -m esptool --chip esp32s3 -p COM5 --after watchdog-reset flash-id
~~~

## 再ビルド

VS Codeで Ctrl+Shift+B または次を実行する。書き込みは行わない。

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\build-local.ps1
~~~

ESP-IDFとツールは .sdk 配下、生成物は esp-sdr-source/build-cardputer 配下。
firmware 配下にはZIP同梱版を保持する。

## 元の状態に戻す場合のみ

private-backup は資格情報を含む可能性があるので共有しない。別の安全な場所にも保管する。
COM5が同じ実機であることを確認してから使う。復元すると書き込み後のデータは失われる。

~~~powershell
$image = 'private-backup/before.bin'
if ((Get-Item $image -ErrorAction Stop).Length -eq 8388608 -and
    (Get-FileHash $image).Hash -eq (Get-Content private-backup/before.sha256)) {
    .\.venv\Scripts\python.exe -m esptool --chip esp32s3 -p COM5 -b 921600 --after watchdog-reset write-flash 0 $image
} else { throw 'Backup verification failed' }
~~~
