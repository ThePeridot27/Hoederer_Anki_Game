"""Package the add-on as dist/hoederer_camp.ankiaddon (install via Tools > Add-ons > Install from file)."""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "addon")
DIST = os.path.join(ROOT, "dist")
SKIP_DIRS = {"__pycache__", "save_backups"}
SKIP_FILES = {"save.json", "error.log", "meta.json"}


def main() -> None:
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "hoederer_camp.ankiaddon")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(SRC):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in files:
                if name in SKIP_FILES or name.endswith((".pyc", ".tmp")) or ".broken-" in name:
                    continue
                full = os.path.join(folder, name)
                rel = os.path.relpath(full, SRC)
                if rel.startswith("user_files" + os.sep + "portraits" + os.sep) and name != "README.txt":
                    continue
                z.write(full, rel)
    print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
