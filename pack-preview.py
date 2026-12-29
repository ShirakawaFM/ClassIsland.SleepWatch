"""把刚打出来的预览版包改成 2.2 专用包。

CreateCipx 只会压 bin 输出目录，manifest 只能用项目里那份（apiVersion 2.1.0.1）。
预览版必须声明 apiVersion 2.1.1.1，否则正式版用户会误装 net10 的包然后加载失败。

输出名标的是「适配哪个 ClassIsland 版本」，不是插件版本。

用法：
    dotnet build -c Release -p:PreviewBuild=true -p:CreateCipx=true -p:PowershellBinaryName=powershell
    python pack-preview.py
"""

import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path


def pack_preview(src, dst, manifest_path):
    manifest = manifest_path.read_bytes()
    # 在同一文件系统中构建临时包。失败时保留上一次成功的产物。
    with tempfile.TemporaryDirectory(dir=dst.parent) as work:
        pending = Path(work) / dst.name
        with zipfile.ZipFile(src) as zin:
            entries = zin.infolist()
            if sum(i.filename.lower() == "manifest.yml" for i in entries) != 1:
                raise ValueError("包内根目录必须恰好有一份 manifest.yml")
            with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
                for entry in entries:
                    if entry.filename.lower() == "manifest.yml":
                        zout.writestr(entry.filename, manifest)
                    elif entry.is_dir():
                        zout.writestr(entry.filename, b"")
                    else:
                        # 模型与原生库可能很大，按块拷贝，不同时解压到内存。
                        with zin.open(entry) as source, zout.open(
                            entry.filename, "w", force_zip64=entry.file_size >= 2**31
                        ) as target:
                            shutil.copyfileobj(source, target, length=1024 * 1024)
        os.replace(pending, dst)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    cipx_dir = root / "cipx"
    src = cipx_dir / "ClassIsland.SleepWatch.cipx"
    dst = cipx_dir / "ClassIsland.SleepWatch_for_ClassIsland_2.1.1.1.cipx"
    if not src.exists():
        sys.exit("找不到 %s，先用 -p:PreviewBuild=true -p:CreateCipx=true 构建" % src)
    try:
        pack_preview(src, dst, root / "manifest.preview.yml")
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit("预览包生成失败：%s" % exc)
    print("已生成 %s（%.1f MB）" % (dst, dst.stat().st_size / 1048576))
