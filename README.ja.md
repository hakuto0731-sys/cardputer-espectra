# ESPectra Cardputer-Adv 移植試作（PC表示）

> [!WARNING]
> **この移植版は100％バイブコーディングで開発しています。**
>
> 作者の hakuto0731 は、作りたいものをAIに伝え、実機での動作確認を担当しています。
> 実装・解析・デバッグ・テスト・ドキュメント作成は生成AI（Codex）に任せており、作者自身は実装のほとんどを理解していません。
>
> - コードの品質・安全性・測定精度は保証できません。
> - 技術的な質問には、回答できない可能性が非常に高いです。
> - 不具合報告をいただいても、まずはAIに相談するところから始まります。
> - コードレビューや改善のPull Requestは大歓迎です。
>
> 書き込み前に基板の仕様と復元手段を確認し、自己責任でお楽しみください。
>
> この説明は、この移植版で追加・変更した部分に限ります。ESPectraやESP-SDRの原作者について述べたものではありません。

**初めての方へ**　[Cardputer導入手順](INSTALL.ja.md)。
Cardputer-Advでは外付け機器を外し、同ガイドの手順1〜3を済ませてから、このページの最短手順の2へ戻ってください。
手元の開発環境を使う場合は [このPCの操作メモ](LOCAL.ja.md) を参照してください。
書き込み後のモニター起動は [導入手順の動作確認](INSTALL.ja.md) に記載しています。

対象: M5Stack Cardputer-Adv (ESP32-S3FN8 / 8 MB Flash)。通常の Cardputer も同系統の SoC だが未検証。

本体のRF回路からスペクトルを取得し、USB Serial/JTAGでPCに渡す。
ESPectra既存のPython側で周波数別電力・電波占有率を推定する。
2.4 GHzと実験的な携帯帯域の測定手順は [LOCAL.ja.md](LOCAL.ja.md) を参照。
LCD、キーボード、SD、Wi-Fi/BLE通信、本体単独での集計は今回対象外。

## S3共通版とCardputer版

[汎用S3パッチ](firmware/look-s3/README.ja.md) はESP-SDR既定のGPIO初期化とUARTを維持する。
Cardputerでは下記の一括版か、次の順で両方のパッチを適用し、
必ず sdkconfig.defaults.cardputer を含めてビルドする。両方式の併用は不要。

1. [S3共通LOOK](firmware/look-s3/look-s3.patch)
2. [CardputerのGPIO保護と8MB設定](firmware/cardputer-only.patch)

同梱の esp-sdr-source は両方を適用済み。従来の一括版 cardputer-look.patch と同じ内容になる。
firmware 直下のバイナリと BUILD-VERIFICATION.txt は分割前の同梱版のもの。

## 最短手順 (ビルド済みファームウェアを使用)

こちらでESP32-S3向けのビルド・リンク・イメージ検査まで成功した。
同梱版はCardputer-AdvでCAPとLOOKの動作を確認済み。分割後のビルドは実機未検証。

1. 下記「2. Cardputerのバックアップ」を実施し、照合に成功したことを確認する。
2. 導入ガイドの最初のPowerShellで、対象が8MBのCardputer-Advであることを再確認し、プロジェクト直下から実行する。既存の内容が上書きされる。

```powershell
& $py -m esptool --chip esp32s3 -p $port -b 460800 --after watchdog-reset write-flash --flash-mode dio --flash-size 8MB --flash-freq 80m 0x0 firmware/bootloader/bootloader.bin 0x8000 firmware/partition_table/partition-table.bin 0x10000 firmware/esp_sdr.bin
```

3. 下記「4. 画面なしでテスト」を実施。まずCAP、その後LOOKモード。
4. 問題があればバックアップから復元。

ビルド済みバイナリで試す場合、ESP-IDFのセットアップ・ソースのビルドは不要。

## ファイル

- firmware/: ビルド済みESP32-S3用のbootloader、partition-table、アプリ、設定、SHA-256一覧
- esp-sdr-source/: パッチ適用済みのESP-SDR全ソースとesp-dspサブモジュール (ESP-IDFは別途導入)
- cardputer-look.patch: ESP-SDRへのS3専用LOOK / LOOKMAX追加差分 + Cardputer用設定
- build-cardputer.ps1 / .sh: ビルド用補助スクリプト
- ismviz/、requirements.txt: ESPectra本家のPC側コードに停止機能と表示変更を追加
- cardputer_check.py: ESPectraの既存Analyzerを使う画面なしの確認ツール
- tests/: PC上でCの実際のフレーム出力を既存Pythonデコーダへ通すテスト
- LICENSE: GPL-3.0のライセンス本文

パッチはESPectraのファームウェア用既存look.patchのS3移植に当たる。
初代ESP32向けのlook.patchは今回のS3ビルドには適用しない。

## 1. WindowsのESP-IDF環境を準備する

ESP-SDRは非公開RFキャプチャ機能を使うため、Arduino Coreの通常のWiFi APIでは代替できない。
ESP-SDR公式のS3とESPectraが共通して指定するESP-IDFのコミットを利用する。

Windows PowerShellの例。各パスは実際の環境に合わせる。
先にESP-IDFのWindows用の依存ツールを準備する。
https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/get-started/

このZIPを C:\esp\cardputer-espectra-v0.1 に展開する。

```powershell
cd C:\esp
git clone https://github.com/espressif/esp-idf.git
cd esp-idf
git checkout 25fe69f946311abdaf9ad56591f25fedbc20ac98
git submodule update --init --recursive
.\install.ps1 esp32s3
.\export.ps1
cd C:\esp
git clone https://github.com/ESPARGOS/esp-sdr.git
cd esp-sdr
git checkout 3ab3b65bb62f2d9427ee33c2c3b627427e729294
git submodule update --init --recursive
git apply --check C:\esp\cardputer-espectra-v0.1\cardputer-look.patch
git apply C:\esp\cardputer-espectra-v0.1\cardputer-look.patch
& C:\esp\cardputer-espectra-v0.1\build-cardputer.ps1 -Sdr C:\esp\esp-sdr
```

同梱のesp-sdr-sourceを使用する場合、ESP-SDR取得・パッチ適用は省略できる。そのディレクトリを-Sdrに指定する。

ESP-IDFのexportを実施済みなら、最後のビルドは以下でもよい。

```powershell
idf.py -B build-cardputer -DIDF_TARGET=esp32s3 "-DSDKCONFIG=$PWD/build-cardputer/sdkconfig" "-DSDKCONFIG_DEFAULTS=$PWD/sdkconfig.defaults.esp32s3;$PWD/sdkconfig.defaults.cardputer" build
```

- 生成物は esp-sdr/build-cardputer 以下。
- 設定を変更して再ビルドする場合は、新規ビルドディレクトリを使う。
- SDKConfigのESP32-S3、8 MB、USB Serial/JTAG、ESP_SDR_CARDPUTER、UART無効を確認する。
- ESP-SDR既定のRF用SRAM予約・FreeRTOS片コア設定とウォッチドッグ設定は維持する。

Linux/WSLではESP-IDFのinstall.sh esp32s3とexport.shを実行してから、
同じコミットを取得しgit apply。最後に
bash /path/to/cardputer-espectra-v0.1/build-cardputer.sh /path/to/esp-sdr
を実行する。WSLからのUSB書込みには別途USBパススルーが必要となることがあるため、
Windowsからの書込みを推奨。

## 2. Cardputerのバックアップ (重要)

既存ファームウェアが上書きされる。測定用以外の周辺機器はEXT/Groveから外す。
データ用USBケーブルでPCに接続し、デバイスマネージャーでCOM番号を確認。
書き込みモードが必要なら電源をOFFにし、G0ボタンを押しながらUSBを接続、
給電後にG0を離す。復旧のために事前に全フラッシュを保存する。

[導入ガイドの手順1〜3](firmware/look-s3/INSTALL.ja.md) でバックアップと照合を行う。
通常PowerShellでは同ガイドの $py と $port を使う。別のESP-IDF用ウィンドウではCOM3を自分のポートに読み替える。
ESP-IDF用のPowerShellでは環境を切り替えない。

8MB機種ならバックアップファイルが8388608バイトであることを確認する。
バックアップには資格情報等が含まれる可能性があるので公開しない。
eFuseや暗号化設定は変更しない。暗号化・セキュアブートが有効な特殊構成では
生フラッシュバックアップだけでは確実な復旧を保証できないため作業を止める。

## 3. 書込み

ビルドに用いたESP-IDF PowerShellを使用して、esp-sdrディレクトリから実行。

```powershell
idf.py -B build-cardputer -p COM3 flash
```

再起動後にCOM番号が変わることがある。モニターは開かない。
USB Serial/JTAGを使用するためUART変換器や外付けRF回路は不要。
LCDは制御しないため画面表示は保証しない。画面が出ない場合もCOMで判定する。

## 4. 画面なしでテスト

導入ガイドの最初のPowerShellで、プロジェクト直下から実行する。
再起動後にCOM番号が変わった場合は $port を設定し直す。

```powershell
& $py cardputer_check.py --port $port --mode cap --seconds 3
& $py cardputer_check.py --port $port --mode look --seconds 10 --csv cardputer-spectrum.csv
```

capは通常のESP-SDRのCAP16を使いPC上でFFTする。
lookは今回のファームウェア内FFTを使用する。まずcap、次にlookを試す。

確認点:

1. INFOがS3SDR、LOOKとLOOKMAXがCAPSに含まれる。
2. TRANSPORT USBと表示される。
3. CAP、LOOKともにOK (有効な測定データあり)。
4. Wi-Fiの既知のチャンネルで通信してCSVや占有率が変化するかを比較。
   PC自身の送信波が極端に大きく出ることがあるため、試験時以外は離す。
5. 既知の周波数の信号でピークの周波数方向を確認する。
   S3のraw IQの周波数方向と感度の実機確認が必要。

CSVは0.5 MHzセルごとの平均・最大・推定フロア・推定占有率。
未校正レベルでありdBmではない。受信スナップショットの統計であり、
連続受信して求めた厳密なairtimeではない。携帯帯域の実験結果は [PHASE2.ja.md](PHASE2.ja.md) を参照。

エラー時はINFO / CAPS / LIMITS?の応答とエラーメッセージを共有すると
原因特定しやすい。COM使用中のArduino Serial Monitor / Tera Termなどは閉じる。

動作確認後に元のブラウザ版でも使える候補:

```powershell
& $py -m ismviz --port $port --band 2g4 --mode look --rr-dwell 0 --no-waterfall
```

PC側ブラウザで http://127.0.0.1:8765 を開く (元の履歴DBも作成される)。

## 5. 元に戻す

[導入ガイドの復元手順](firmware/look-s3/INSTALL.ja.md) で同じ実機とバックアップを照合してから復元する。

## 構成と制約

ESP-SDRのS3版には一般のESP32と異なる連続取得用ring_captureがある。
既存FFTワーク領域を再利用し、CAPと同じ生IQ10取得処理にLOOKを追加した。
LOOKMAXは1回の取得を複数FFTに分けて周波数ごとの最大値を選ぶ。
転送はまず単純なブロッキング方式・最大8レコードごとのLKB1フレームとし、
元実装の非同期転送最適化は入れていない。受信速度は未測定。
カード上の周辺機器に接続されたGPIOを包括的に操作しないため、
汎用GPIOコマンドおよび起動時のピン再設定を停止した。

将来の本体単独型はFFT結果を外へ送る手前で分析し、
Python Analyzer相当の集計をCへ段階移植する。
LCDやSDのドライバはRFバンク・ヒープ・タスク・動作時間への影響を確認しながら追加する。

## 検証状態

- ESP-IDF 25fe69f / Xtensa GCC 16.1.0でESP32-S3向けビルド・リンク成功。
- esp_sdr.bin: 651440 bytes。1 MiBアプリ領域の約62.1%。
- esptool image-infoでESP32-S3 / 8MB / DIO / 80MHz / checksum・hash validを確認。
- SRAMリンカーガード通過。_bss_end=0x3fcae2a0 (上限0x3fcb0000)。
- 同梱版で実機起動・受信を確認。動的メモリ使用量は未確認。

- ESPectra本家Python unit tests 67件: PASS
- 実際のLOOKパッカーCコードをPC上でコンパイルし、既存Pythonデコーダで読む
  プロトコルテスト4件: PASS（FFTとRF取得はモック）
- 画面なし確認ツールをESPectraのシミュレーターで起動・CSV出力: PASS
- 受信実験は [PHASE2.ja.md](PHASE2.ja.md) を参照。絶対電力と周波数の校正は未実施。

プロトコルテスト再現（C11対応のgcc/ccが必要）:

```sh
ESP_SDR_ROOT="$PWD/esp-sdr-source" PYTHONPATH="$PWD" python tests/test_protocol.py
```

この試作はESPectra (GPL-3.0-or-later) とESP-SDR (GPL-3.0-or-later) から派生する。
差分パッチはGPL-3.0-or-laterで提供する。
- https://github.com/kototoibashi/espectra/tree/8b64eec1e043fd059a684d1cbe9994c7e38f636e
- https://github.com/ESPARGOS/esp-sdr/tree/3ab3b65bb62f2d9427ee33c2c3b627427e729294
