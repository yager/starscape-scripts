#!/usr/bin/env python3
"""
Startrail composer - 星の軌跡を合成するスクリプト
ImageMagickを使用して画像を比較明合成します。
16bit深度で処理を行い、高画質を維持します。
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List


def check_imagemagick():
    """ImageMagickがインストールされているか確認"""
    if not shutil.which('magick'):
        print("Error: ImageMagick is not installed or not found in PATH.", file=sys.stderr)
        print("Please install ImageMagick:", file=sys.stderr)
        print("  Windows: Download from https://imagemagick.org/script/download.php#windows", file=sys.stderr)
        print("           Or use: choco install imagemagick  or  scoop install imagemagick", file=sys.stderr)
        print("  macOS: brew install imagemagick", file=sys.stderr)
        print("  Linux: apt-get install imagemagick  or  yum install ImageMagick", file=sys.stderr)
        sys.exit(1)


def get_opacity(idx: int, total: int, mode: str) -> float:
    """
    透明度を計算する
    
    Args:
        idx: 画像のインデックス（1から開始）
        total: 総画像数
        mode: モード（default, comet, reverse, pickaxe）
    
    Returns:
        透明度（0.0-100.0）
    """
    if mode == 'comet':
        # 1% から 100% へ徐々に濃く
        return idx * 100.0 / total
    elif mode == 'reverse':
        # 100% から 1% へ徐々に薄く
        return (total - idx + 1) * 100.0 / total
    elif mode == 'pickaxe':
        # 1% -> 中央100% -> 1% (山なり)
        mid = (total + 1) / 2.0
        if idx <= mid:
            return idx * 100.0 / mid
        else:
            return (total - idx + 1) * 100.0 / (total - mid)
    else:  # default
        # 全て不透明度100%で合成
        return 100.0


def main():
    parser = argparse.ArgumentParser(
        description='Startrail composer - 星の軌跡を合成するスクリプト（ImageMagick使用）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modes:
  default  : 全て不透明度100%%で合成 (初期値)
  comet    : 1%% から 100%% へ徐々に濃く
  reverse  : 100%% から 1%% へ徐々に薄く
  pickaxe  : 1%% -> 中央100%% -> 1%% (山なり)

Examples:
  %(prog)s -m comet img1.jpg img2.jpg img3.jpg
  %(prog)s -m pickaxe *.jpg

Note:
  This script requires ImageMagick to be installed.
        """
    )
    parser.add_argument(
        '-m', '--mode',
        default='default',
        choices=['default', 'comet', 'reverse', 'pickaxe'],
        help='合成モード（デフォルト: default）'
    )
    parser.add_argument(
        'files',
        metavar='FILE',
        nargs='+',
        help='入力画像ファイル（JPEG/TIFFなど）'
    )
    
    args = parser.parse_args()
    
    # ImageMagickの確認
    check_imagemagick()
    
    # ファイルの存在確認
    files: List[Path] = []
    for f in args.files:
        path = Path(f)
        if not path.exists():
            print(f"Error: File not found: {f}", file=sys.stderr)
            sys.exit(1)
        files.append(path)
    
    num_files = len(files)
    
    if num_files < 1:
        print("Error: No input files specified.", file=sys.stderr)
        parser.print_help()
        sys.exit(1)
    
    # 出力ファイル名の決定
    first_file = files[0]
    base_name = first_file.stem
    # 末尾の「-数字」または「_数字」を除去
    output_base = re.sub(r'[-_][0-9]+$', '', base_name)
    output = f'{output_base}_startrail_{args.mode}.tif'
    output_path = Path(output)
    
    # 情報表示
    print("--------------------------------")
    print(f"Mode       : {args.mode}")
    print(f"Files      : {num_files}")
    print(f"First File : {first_file}")
    print(f"Output     : {output}")
    print("--------------------------------")
    
    try:
        # 1枚目をベースとして作成（16bit深度）
        first_opacity = get_opacity(1, num_files, args.mode)
        print(f"\rProcessing: [1/{num_files}] {first_opacity:.2f}%", end='', flush=True)
        
        cmd = [
            'magick',
            '-quiet',
            str(first_file),
            '-depth', '16',
            '-alpha', 'set',
            '-channel', 'A',
            '-evaluate', 'set', f'{first_opacity:.2f}%',
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        # 2枚目以降を順次合成
        for i, file_path in enumerate(files[1:], start=2):
            opacity = get_opacity(i, num_files, args.mode)
            print(f"\rProcessing: [{i}/{num_files}] {opacity:.2f}%", end='', flush=True)
            
            # 比較明合成（16bit深度）
            cmd = [
                'magick',
                str(output_path),
                '(',
                '-quiet',
                str(file_path),
                '-depth', '16',
                '-alpha', 'set',
                '-channel', 'A',
                '-evaluate', 'set', f'{opacity:.2f}%',
                ')',
                '-compose', 'lighten',
                '-composite',
                str(output_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        print("\n\nDone! Successfully saved to", output)
        
    except subprocess.CalledProcessError as e:
        print(f"\n\nError: ImageMagick command failed.", file=sys.stderr)
        if e.stderr:
            print(f"Error message: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.", file=sys.stderr)
        # 途中で中断された場合、出力ファイルを削除
        if output_path.exists():
            output_path.unlink()
            print(f"Removed incomplete output file: {output}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n\nError: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()