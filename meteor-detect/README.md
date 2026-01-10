# meteor-detect.py : 動画・画像から流れ星を検出するスクリプト

指定された動画ファイルから流星を自動検出するスクリプトです。差分画像と比較明合成を使用して流星の軌跡を検出し、検出結果を画像と動画で保存します。

元のスクリプト: https://github.com/kin-hasegawa/meteor-detect/blob/main/atomcam.py

[kin-hasegawa](https://github.com/kin-hasegawa) 氏の atomcam.py をベースにATOMCAM専用の処理や、YouTubeを読み込む機能などをそぎ落とし、ローカルにある動画を解析するだけの機能に絞り、出力する画像・動画のファイル名などを作者の好みにカスタマイズしています。

## 特徴

- **差分画像による検出**: 連続フレーム間の差分を計算し、流星の移動を検出
- **比較明合成**: 複数の差分画像を比較明合成して、流星の軌跡を強調
- **HoughLinesPによる線検出**: エッジ検出とHough変換を使用して線状のパターンを検出
- **進行状況表示**: 処理の進行状況をリアルタイムで表示
- **マスク機能**: 時刻表示部分などをマスクして誤検出を防止

## 必要な環境

- Python 3.x（Python 3.6以上を推奨）
- OpenCV (opencv-python)
- NumPy
- imutils

## 依存関係のインストール

```bash
pip install opencv-python numpy imutils
```

または、headless版を使用する場合：

```bash
pip install opencv-python-headless numpy imutils
```

## 使用方法

```bash
python3 meteor-detect.py <input_file> -e <exposure_time> -o <output_dir> [オプション]
```

または、このディレクトリ内から実行する場合：

```bash
cd meteor-detect
python3 meteor-detect.py <input_file> -e <exposure_time> -o <output_dir> [オプション]
```

### オプション

- `-e, --exposure`: 露出時間（秒）。デフォルト: 1秒
- `-o, --output`: 検出画像の出力先ディレクトリ名。デフォルト: カレントディレクトリ
- `--mask`: マスク画像ファイル名（オプション）。時刻表示部分などをマスクするために使用
- `--min_length`: HoughLinesPで検出する最短線の長さ（ピクセル）。デフォルト: 30

### 使用例

```bash
# 基本的な使用方法
python3 meteor-detect.py sample_movie.MOV -e 1 -o output

# マスク画像を指定して実行
python3 meteor-detect.py sample_movie.MOV -e 1 -o output --mask mask.png

# 最小検出長を調整
python3 meteor-detect.py sample_movie.MOV -e 1 -o output --min_length 50
```

### 出力ファイル

検出された流星は以下の形式で保存されます：

- **画像**: `{元ファイル名}_meteor-frame_{フレーム数}.jpg` - 検出されたフレームの比較明合成画像
- **動画**: `{元ファイル名}_meteor-clip_{フレーム数}.mp4` - 検出されたフレーム範囲の動画クリップ

例: `sample_movie.MOV`から検出された場合
- `sample_movie_meteor-frame_000001.jpg`
- `sample_movie_meteor-clip_000001.mp4`

### マスク画像について

マスク画像は、検出から除外したい領域（時刻表示部分や地上景など）を白で塗りつぶした画像です。マスク画像を指定しない場合、デフォルトで右下の時刻表示部分が自動的にマスクされます。

### 処理の流れ

1. 動画ファイルを読み込み、指定された露出時間ごとにフレームをブロックに分割
2. 各ブロック内の連続フレーム間で差分画像を計算
3. 差分画像を比較明合成して、流星の軌跡を強調
4. Cannyエッジ検出とHoughLinesPを使用して線状のパターンを検出
5. 検出された場合は、該当フレームの画像と動画クリップを保存

## 検出ロジックの詳細

流星検出は以下のステップで行われます。各ステップの詳細と生成される中間画像の説明を以下に示します。

### ステップ1: フレームの読み込みとマスク処理

動画ファイルから、指定された露出時間（デフォルト1秒）ごとにフレームを読み込みます。

時刻表示部分などの誤検出を防ぐため、マスク画像を適用します。

マスク画像を指定しない場合、デフォルトで右下の時刻表示部分が自動的にマスクされます。

#### 元のフレーム

![元のフレーム（最初）](sample_movie_steps/02_original_first.jpg)

*02_original_first.jpg*: ブロック内の最初のフレーム

![元のフレーム（最後）](sample_movie_steps/03_original_last.jpg)

*03_original_last.jpg*: ブロック内の最後のフレーム

#### マスク画像

![マスク画像](sample_movie_steps/01_mask.png)

*01_mask.png*: マスク画像（白い部分が検出から除外される領域）

#### マスク適用後

![マスク適用後（最初）](sample_movie_steps/04_masked_first.jpg)

*04_masked_first.jpg*: マスク適用後の最初のフレーム

![マスク適用後（最後）](sample_movie_steps/05_masked_last.jpg)

*05_masked_last.jpg*: マスク適用後の最後のフレーム

### ステップ2: 差分画像の計算

連続するフレーム間の差分を計算して、移動する物体を検出します。

```python
diff_img = cv2.subtract(img1, img2)
```

`cv2.subtract()`は`img1 - img2`を計算し、負の値は0にクランプされます。流星が明るくなる方向に移動するため、差分画像に軌跡が現れます。

![差分画像 00](sample_movie_steps/06_diff_00.jpg)

*06_diff_00.jpg*: 最初のフレームペア間の差分画像

![差分画像 01](sample_movie_steps/06_diff_01.jpg)

*06_diff_01.jpg*: 2番目のフレームペア間の差分画像

![差分画像 02](sample_movie_steps/06_diff_02.jpg)

*06_diff_02.jpg*: 3番目のフレームペア間の差分画像

...（中間の差分画像）...

![差分画像 55](sample_movie_steps/06_diff_55.jpg)

*06_diff_55.jpg*: 後半のフレームペア間の差分画像

![差分画像 56](sample_movie_steps/06_diff_56.jpg)

*06_diff_56.jpg*: 後半のフレームペア間の差分画像

![差分画像 57](sample_movie_steps/06_diff_57.jpg)

*06_diff_57.jpg*: 最後のフレームペア間の差分画像

### ステップ3: 比較明合成

複数の差分画像を比較明合成（lighten blend）して、流星の軌跡を強調します。

```python
brightest_diff = max(diff_0, diff_1, diff_2, ...)
```

比較明合成により、複数フレームにわたる流星の軌跡が1つの画像に集約されます。

![比較明合成された差分画像](sample_movie_steps/07_diff_brightest.jpg)

*07_diff_brightest.jpg*: 比較明合成された差分画像

### ステップ4: エッジ検出

グレースケール変換後、GaussianBlurでノイズを除去し、Cannyエッジ検出を適用します。

Cannyエッジ検出は、グラデーションの強い部分（エッジ）を検出します。流星の軌跡が線状のエッジとして検出されます。

![グレースケール変換後](sample_movie_steps/08_gray.jpg)

*08_gray.jpg*: グレースケール変換後の画像

![GaussianBlur後](sample_movie_steps/09_blur.jpg)

*09_blur.jpg*: GaussianBlur後の画像（ノイズ除去）

![Cannyエッジ検出後](sample_movie_steps/10_canny.jpg)

*10_canny.jpg*: Cannyエッジ検出後の画像（エッジのみが白で表示）

### ステップ5: 線検出（HoughLinesP）

Hough変換（Probabilistic Hough Line Transform）を使用して、エッジ画像から線状のパターンを検出します。

HoughLinesPは、エッジ画像上に存在する線を検出し、その端点の座標を返します。検出された線の長さが指定された最小長（デフォルト30ピクセル）以上の場合、流星として判定されます。

![検出された線を描画したCanny画像](sample_movie_steps/11_canny_with_lines.jpg)

*11_canny_with_lines.jpg*: 検出された線を描画したCanny画像

![検出された線を描画した差分画像](sample_movie_steps/12_diff_with_lines.jpg)

*12_diff_with_lines.jpg*: 検出された線を描画した差分画像

### ステップ6: 結果の保存

検出された場合、以下のファイルが保存されます：

![最終的な比較明合成画像](sample_movie_steps/13_composite.jpg)

*13_composite.jpg*: 元のフレームの比較明合成画像（流星が強調された画像）

- **{元ファイル名}_meteor-frame_{フレーム数}.jpg**: 検出されたフレームの比較明合成画像
- **{元ファイル名}_meteor-clip_{フレーム数}.mp4**: 検出されたフレーム範囲の動画クリップ

## ライセンス

このスクリプトは [MIT License](LICENSE) の下で公開されています。

Copyright (c) 2026 Yager

元のスクリプト（atomcam.py）は [kin-hasegawa](https://github.com/kin-hasegawa) 氏によって作成されました。
