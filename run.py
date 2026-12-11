# -*- coding: utf-8 -*-
"""Blender を画面なしで動かし、キリン方式の建物16種と車8台を作って output/ に書き出す。

使い方:
    python run.py              # 作る → output/kirin.glb・kirin.blend・view_*.png・sheet.jpg
    python run.py --no-draco   # glb を圧縮しない(Draco に対応していないビューアで開く時)

Blender の場所は、環境変数 BLENDER があればそれを使い、無ければよくある場所と PATH を探す。
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
KEEP = re.compile(r"STEP|EXPORT|RENDER|INFO|Error|Traceback|line \d+|Exception")


def find_blender():
    env = os.environ.get("BLENDER")
    if env:
        if Path(env).exists():
            return Path(env)
        print(f"注意: 環境変数 BLENDER の場所 {env} にファイルがありません。ほかの場所を探します。")
    found = shutil.which("blender")
    if found:
        return Path(found)
    cands = []
    for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if base:
            cands += sorted(Path(base).glob("Blender Foundation/Blender */blender.exe"))
            cands += sorted(Path(base).glob("Programs/blender-*/blender.exe"))
    cands += [Path("/Applications/Blender.app/Contents/MacOS/Blender"),
              Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"]
    for c in reversed(cands):  # 新しい版を優先
        if c.exists():
            return c
    sys.exit("Blender が見つかりません。環境変数 BLENDER に blender の実行ファイルの場所を入れてください。")


def sheet():
    """写真を2列に並べて1枚にする(Pillow がある時だけ)"""
    try:
        from PIL import Image
    except ImportError:
        print("sheet: Pillow が無いので並べ絵は作りません(pip install pillow)")
        return
    ims = [Image.open(p).convert("RGB") for p in sorted(OUT.glob("view_*.png"))]
    if not ims:
        return
    w, h = ims[0].size
    cols = 2
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, h * rows), (255, 255, 255))
    for i, im in enumerate(ims):
        out.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    out = out.resize((out.width // 2, out.height // 2))
    out.save(OUT / "sheet.jpg", quality=88)
    print("sheet", OUT / "sheet.jpg")


def main():
    blender = find_blender()
    print("blender", blender)
    OUT.mkdir(exist_ok=True)
    # 前回の物を消しておく(失敗した時に古いファイルを新しい物と見間違えないため)
    for p in list(OUT.glob("view_*.png")) + [OUT / "kirin.glb", OUT / "kirin.blend", OUT / "sheet.jpg"]:
        if p.exists():
            p.unlink()
    log = OUT / "log_build.txt"
    # --python-exit-code 1: 設計図の中でエラーが出たら、Blender も失敗(1)を返す
    cmd = [str(blender), "--background", "--factory-startup", "--python-exit-code", "1",
           "--python", str(HERE / "kirin" / "build_kirin.py"), "--"] + sys.argv[1:]
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if KEEP.search(line):
            print(line)
    print("exit", code, "log", log)
    if code != 0 or not (OUT / "kirin.glb").exists():
        print("失敗しました。output/log_build.txt の中身を Claude に貼って「直して」と頼んでください。")
        sys.exit(code or 1)
    sheet()


if __name__ == "__main__":
    main()
