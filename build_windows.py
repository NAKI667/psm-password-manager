import argparse, os, shutil, stat, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent
ZIP_LIBS = (("libtcl9*.zip", "tcl_library", "init.tcl", "_tcl_data"), ("libtk9*.zip", "tk_library", "tk.tcl", "_tk_data"))

def extract_zip_lib(tcl_dir: Path, pattern: str, prefix: str, marker: str, dest: Path) -> bool:
    for zpath in sorted(tcl_dir.glob(pattern)):
        with zipfile.ZipFile(zpath) as zf:
            if f"{prefix}/{marker}" not in {n.replace("\\", "/") for n in zf.namelist()}:
                continue
            root = dest.resolve()
            root.mkdir(parents=True, exist_ok=True)
            for info in zf.infolist():
                p = PurePosixPath(info.filename.replace("\\", "/"))
                if p.parts[:1] != (prefix,) or len(p.parts) < 2:
                    continue
                if p.is_absolute() or ".." in p.parts or stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError(f"Unsafe zip entry: {info.filename}")
                rel = Path(*p.parts[1:])
                target = (root / rel).resolve()
                if rel.drive or not target.is_relative_to(root):
                    raise ValueError(f"Unsafe zip target: {info.filename}")
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
            return True
    return False

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--folder", action="store_true")
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    opts = parser.parse_args()
    dist = opts.dist if opts.dist.is_absolute() else ROOT / opts.dist
    build = ROOT / "build"
    entry, name = ("demo.py", "PSM-Demo") if opts.demo else ("psm.py", "PSM-Portable")
    cmd = ["--clean", "--noconfirm", "--windowed", "--onefile", "--name", name, "--distpath", str(dist), "--workpath", str(build), "--specpath", str(build)]
    if opts.folder:
        cmd[cmd.index("--onefile")] = "--onedir"
        cmd[cmd.index("--name") + 1] = name.removesuffix("-Portable")
    with tempfile.TemporaryDirectory() as tmp:
        tcl_dir = Path(sys.base_prefix) / "tcl"
        if sys.platform == "win32" and tcl_dir.is_dir():
            for pat, prefix, marker, target in ZIP_LIBS:
                if extract_zip_lib(tcl_dir, pat, prefix, marker, out := Path(tmp) / target):
                    cmd.extend(["--add-data", f"{out}{os.pathsep}{target}"])
        PyInstaller.__main__.run(cmd + [str(ROOT / entry)])

if __name__ == "__main__":
    main()
