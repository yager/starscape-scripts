# startrail.py : スタートレイル写真比較明合成スクリプト

複数の星景写真を比較明合成（lighten blend）して、スタートレイル（星の軌跡）写真を作成するスクリプトです。

## 特徴

- **16bit深度処理**: ImageMagickを使用して16bit深度で処理し、高画質を維持
- **4つの合成モード**: 透明度を変えながら合成することで、様々な表現が可能
- **標準ライブラリのみ**: Pythonの標準ライブラリのみで動作（外部Pythonライブラリ不要）
- **クロスプラットフォーム**: Windows, macOS, Linuxで動作

## 必要な環境

- Python 3.x（Python 3.4以上を推奨）
- ImageMagick（`magick`コマンドが使用可能であること）

## 依存関係

このスクリプトは**Python標準ライブラリのみ**を使用しており、追加のpipインストールは不要です。

使用している標準ライブラリ：
- `argparse` - コマンドライン引数の解析
- `re` - 正規表現
- `shutil` - ファイル操作ユーティリティ
- `subprocess` - 外部コマンド実行
- `sys` - システム固有のパラメータと関数
- `pathlib` - オブジェクト指向のファイルシステムパス
- `typing` - 型ヒントサポート

**注意**: `pip install` などの追加インストールは一切不要です。Python 3.xがインストールされていれば、そのまま実行できます。

### ImageMagickのインストール

- **Windows**: [公式サイト](https://imagemagick.org/script/download.php#windows)からインストーラーをダウンロード、または `choco install imagemagick` / `scoop install imagemagick`
- **macOS**: `brew install imagemagick`
- **Linux**: `apt-get install imagemagick` または `yum install ImageMagick`

## 使用方法

```bash
python3 startrail.py [-m mode] file1.jpg file2.jpg ...
```

または、このディレクトリ内から実行する場合：

```bash
cd startrail
python3 startrail.py [-m mode] file1.jpg file2.jpg ...
```

### オプション

- `-m, --mode`: 合成モードを指定（デフォルト: `default`）
  - `default`: 全て不透明度100%で合成
  - `comet`: 1% から 100% へ徐々に濃く
  - `reverse`: 100% から 1% へ徐々に薄く
  - `pickaxe`: 1% -> 中央100% -> 1% (山なり)

### 使用例

```bash
# コメット風の軌跡を作成
python3 startrail.py -m comet img1.jpg img2.jpg img3.jpg

# 山なり（ピッケル）の軌跡を作成
python3 startrail.py -m pickaxe *.jpg

# 全ての画像を同じ不透明度で合成
python3 startrail.py img1.jpg img2.jpg img3.jpg
```

### 出力ファイル

入力ファイル名から末尾の「-数字」または「_数字」を除去し、`{ベース名}_startrail_{モード}.tif` の形式で出力されます。

例: `IMG_001.jpg`, `IMG_002.jpg` → `IMG_startrail_comet.tif`

## ライセンス

このスクリプトは [MIT License](LICENSE) の下で公開されています。

Copyright (c) 2026 Yager

