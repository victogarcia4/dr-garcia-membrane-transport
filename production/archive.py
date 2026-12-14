"""Build and verify the Netlify drag-and-drop folder as a ZIP."""

from pathlib import Path
import hashlib
import tomllib
import zipfile

root = Path(__file__).resolve().parents[1]
base = root / "app"
files = {p.relative_to(base).as_posix(): p for p in base.rglob("*") if p.is_file()}
dest = root / "membrane-transport-netlify.zip"
config = tomllib.loads((root / "netlify.toml").read_text(encoding="utf8"))
headers = "".join(
    h["for"] + "\n" + "".join("  " + k + ": " + v + "\n" for k, v in h["values"].items()) + "\n"
    for h in config["headers"]
)
with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for name, p in sorted(files.items()):
        z.write(
            p,
            name,
            compress_type=zipfile.ZIP_STORED
            if p.suffix in (".mp4", ".mp3", ".jpg", ".png")
            else zipfile.ZIP_DEFLATED,
        )
    z.writestr("_headers", headers)
with zipfile.ZipFile(dest) as z:
    assert set(z.namelist()) == set(files) | {"_headers"}
    assert {"index.html", "media/English.vtt", "media/membrane-transport.mp4", "transcript.txt"} <= set(
        z.namelist()
    )
    assert z.testzip() is None
    for name, p in files.items():
        with z.open(name) as a, p.open("rb") as b:
            assert hashlib.file_digest(a, "sha256").digest() == hashlib.file_digest(b, "sha256").digest()
    print(dest.name, dest.stat().st_size, len(z.namelist()), "files verified")
