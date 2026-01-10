#!/usr/bin/env python3

# このスクリプトはatomcam.pyを参考にして作成しました。
# 指定された動画ファイルから流星を検出します。
# 
# 使用方法:
#   python meteor-detect.py <input_file> -e <exposure_time> -o <output_dir> --mask <mask_file> --min_length <min_line_length>
#
# 例:
#   python meteor-detect.py input.mp4 -e 1 -o output --mask mask.png --min_length 30
#
# オプション:
#   -e, --exposure: 露出時間(秒)
#   -o, --output: 検出画像の出力先ディレクトリ名
#   --mask: マスク画像ファイル名
#   --min_length: HoughLinesPで検出する最短長(ピクセル)
#
# 注意:
#   - マスク画像は、時刻表示部分をマスクするために使用します。

from pathlib import Path
import sys
import os
from datetime import datetime
import argparse
import numpy as np
import cv2
from imutils.video import FileVideoStream
import traceback

# 行毎に標準出力のバッファをflushする。
sys.stdout.reconfigure(line_buffering=True)


def brightest(img_list):
    """比較明合成処理
    Args:
      img_list: 画像データのリスト（numpy配列）

    Returns:
      比較明合成された画像
    """
    output = img_list[0]

    for img in img_list[1:]:
        output = cv2.max(img, output)

    return output


def diff(img_list, mask):
    """画像リストから差分画像のリストを作成する。

    Args:
      img_list: 画像データのリスト（numpy配列）
      mask: マスク画像(2値画像)（numpy配列）

    Returns:
      差分画像のリスト
    """
    diff_list = []
    for img1, img2 in zip(img_list[:-2], img_list[1:]):
        if mask is not None:
            img1 = cv2.bitwise_or(img1, mask)
            img2 = cv2.bitwise_or(img2, mask)
        diff_list.append(cv2.subtract(img1, img2))

    return diff_list


def detect(img, min_length):
    """画像上の線状のパターンを流星として検出する。
    Args:
      img: 検出対象となる画像（numpy配列）
      min_length: HoughLinesPで検出する最短長(ピクセル)
    Returns:
      検出結果
    """
    blur_size = (5, 5)
    blur = cv2.GaussianBlur(img, blur_size, 0)
    canny = cv2.Canny(blur, 100, 200, 3)

    # The Hough-transform algo:
    return cv2.HoughLinesP(canny, 1, np.pi/180, 25, minLineLength=min_length, maxLineGap=5)


class DetectMeteor():
    """
    動画ファイル(MP4)からの流星の検出
    """

    def __init__(self, file_path, mask=None, minLineLength=30):
        # video device url or movie file path
        self.capture = FileVideoStream(file_path).start()
        self.HEIGHT = int(self.capture.stream.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.WIDTH = int(self.capture.stream.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.FPS = self.capture.stream.get(cv2.CAP_PROP_FPS)
        if self.FPS < 1.0:
            # 正しく入っていない場合があるので、その場合は15固定にする。
            self.FPS = 15

        # 総フレーム数を取得
        self.total_frames = int(self.capture.stream.get(cv2.CAP_PROP_FRAME_COUNT))
        # 総時間（秒）を計算
        self.total_duration = self.total_frames / self.FPS if self.FPS > 0 else 0

        # ファイル名から時刻情報を取得
        file_name = Path(file_path).stem
        self.file_name = file_name

        if mask:
            # マスク画像指定の場合
            mask_img = cv2.imread(mask)
            if mask_img is None:
                raise ValueError(f"マスク画像を読み込めません: {mask}")
            # マスク画像を動画フレームのサイズにリサイズ
            mask_img = cv2.resize(mask_img, (self.WIDTH, self.HEIGHT))
            self.mask = mask_img
        else:
            # デフォルトマスク（時刻表示部分をマスク）
            zero = np.zeros((self.HEIGHT, self.WIDTH, 3), np.uint8)
            # 右下の時刻表示部分をマスク（解像度に応じて調整可能）
            mask_width = min(530, self.WIDTH)
            mask_height = min(70, self.HEIGHT)
            self.mask = cv2.rectangle(
                zero, 
                (self.WIDTH - mask_width, self.HEIGHT - mask_height), 
                (self.WIDTH, self.HEIGHT), 
                (255, 255, 255), -1
            )

        self.min_length = minLineLength

    def save_movie(self, img_list, pathname):
        """
        画像リストから動画を作成する。

        Args:
          img_list: 画像のリスト
          pathname: 出力ファイル名
        """
        size = (self.WIDTH, self.HEIGHT)
        fourcc = cv2.VideoWriter_fourcc('m', 'p', '4', 'v')

        video = cv2.VideoWriter(pathname, fourcc, self.FPS, size)
        for img in img_list:
            video.write(img)

        video.release()

    def meteor(self, exposure=1, output=None):
        """流星の検出
        """
        if output:
            output_dir = Path(output)
            output_dir.mkdir(exist_ok=True)
        else:
            output_dir = Path('.')

        num_frames = int(self.FPS * exposure)
        composite_img = None

        count = 0
        processed_frames = 0  # 処理済みフレーム数
        
        # 開始時刻を記録
        start_time = datetime.now()
        
        print(f"# 総フレーム数: {self.total_frames}")
        print(f"# 総時間: {self.total_duration:.1f}秒 ({self.total_duration/60:.1f}分)")
        print(f"# FPS: {self.FPS:.1f}")
        print(f"# 露出時間: {exposure}秒")
        print(f"# 1ブロックあたりのフレーム数: {num_frames}")
        print(f"# 出力先: {output_dir}")
        print(f"# 処理開始...")
        
        while self.capture.more():
            img_list = []
            for n in range(num_frames):
                try:
                    if self.capture.more():
                        frame = self.capture.read()
                    else:
                        break
                except Exception as e:
                    print(e, file=sys.stderr)
                    continue

                if frame is not None:
                    img_list.append(frame)

            # 画像のコンポジット
            number = len(img_list)
            processed_frames += number
            count += 1

            # 進行状況を表示（10ブロックごと、または最後のブロック）
            if count % 10 == 0 or not self.capture.more():
                elapsed_time = processed_frames / self.FPS if self.FPS > 0 else 0
                progress_percent = (processed_frames / self.total_frames * 100) if self.total_frames > 0 else 0
                remaining_frames = self.total_frames - processed_frames
                remaining_time = remaining_frames / self.FPS if self.FPS > 0 else 0
                
                print(f"# 進行状況: {processed_frames}/{self.total_frames} フレーム "
                      f"({progress_percent:.1f}%) | "
                      f"経過: {elapsed_time:.1f}秒 / {self.total_duration:.1f}秒 | "
                      f"残り: 約{remaining_time:.1f}秒")

            if number > 2:
                try:
                    diff_img = brightest(diff(img_list, self.mask))
                    if detect(diff_img, self.min_length) is not None:
                        now = datetime.now()
                        obs_time = "{:04}/{:02}/{:02} {:02}:{:02}:{:02}".format(
                            now.year, now.month, now.day, now.hour, now.minute, now.second)
                        print('{} A possible meteor was detected.'.format(obs_time))
                        
                        # 動画ファイルモードの場合、開始フレーム番号を使用
                        block_start_frame = processed_frames - number + 1  # このブロックの開始フレーム番号（1ベース）
                        
                        # 出力ファイル名: 画像は {元ファイル名}_meteor-frame_{フレーム数}.jpg
                        image_filename = f"{self.file_name}_meteor-frame_{block_start_frame:06d}.jpg"
                        path_name = str(Path(output_dir, image_filename))
                        
                        composite_img = brightest(img_list)
                        cv2.imwrite(path_name, composite_img)

                        # 検出した動画を保存する。動画は {元ファイル名}_meteor-clip_{フレーム数}.mp4
                        movie_filename = f"{self.file_name}_meteor-clip_{block_start_frame:06d}.mp4"
                        movie_file = str(Path(output_dir, movie_filename))
                        self.save_movie(img_list, movie_file)
                        
                except Exception as e:
                    print(traceback.format_exc(), file=sys.stderr)
                    print(e, file=sys.stderr)
        
        # 処理完了
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        print(f"# 処理完了: {processed_frames} フレーム処理 | 処理時間: {processing_time:.1f}秒")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='動画ファイルから流星を検出します。'
    )

    parser.add_argument('input', help='入力動画ファイルパス')
    parser.add_argument('-e', '--exposure', type=int,
                        default=1, help='露出時間(second)')
    parser.add_argument('-o', '--output', default=None, 
                        help='検出画像の出力先ディレクトリ名')
    parser.add_argument('--mask', default=None, help="mask image")
    parser.add_argument('--min_length', type=int, default=30,
                        help="minLineLength of HoughLinesP")

    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"Error: ファイルが見つかりません: {args.input}", file=sys.stderr)
        sys.exit(1)

    print(f"# 入力ファイル: {args.input}")
    detector = DetectMeteor(
        args.input, 
        mask=args.mask, 
        minLineLength=args.min_length
    )
    detector.meteor(args.exposure, args.output)
