"""Repackage the verified ARM runtime, retaining third-party notices."""
from base64 import urlsafe_b64encode
from hashlib import sha256, sha512
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

SOURCE = "8be3ea3ba125bc94b0b453a0fa2f0279584618eee36f793830bb79c55a6bb97e"
APP = "io.github.kaiser9820.ClaudeBerry10"
VERSION = "0.1.0.1"
ROOT = Path(__file__).resolve().parent


def encode(data):
    return urlsafe_b64encode(data).decode().rstrip("=")


def build(source):
    if sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Expected the original BerryFarm Term49-0.4.1.8.bar")
    with ZipFile(source) as z:
        files = {n: z.read(n) for n in z.namelist() if n.startswith("native/")
                 and not n.endswith(".png") and n != "native/bar-descriptor.xml"}
    if not (ROOT / "icon.png").exists():
        import subprocess
        subprocess.run(["magick", "-size", "144x144", "xc:none", "-fill", "#191920", "-draw",
                        "roundrectangle 3,3 140,140 29,29", "-stroke", "#ff9468", "-strokewidth", "11",
                        "-fill", "none", "-draw", "polyline 29,43 60,74 29,105 line 70,103 113,103",
                        "-stroke", "none", "-fill", "#f9ddc9", "-draw", "circle 106,40 115,40",
                        "-strip", "PNG32:icon.png"], cwd=ROOT, check=True)
    for n in ("boot.sh", "claudeberry.sh", "icon.png", "LICENSE", "README.md"):
        files["native/" + ("COPYING" if n == "LICENSE" else n)] = (ROOT / n).read_bytes()
    uid = "testDev_ClaudeBerry" + sha256(APP.encode()).hexdigest()[:8]
    vid = "test" + encode(VERSION.encode().ljust(17))
    author = "gYA" + encode(sha256(b"Kaiser9820").digest()[:18])
    files["native/bar-descriptor.xml"] = f"""<qnx xmlns="http://www.qnx.com/schemas/application/1.0">
<id>{APP}</id><name>ClaudeBerry10</name><versionNumber>0.1.0</versionNumber>
<buildId>1</buildId><author>Kaiser9820</author><authorId>{author}</authorId>
<asset path="Term49" entry="true" type="Qnx/Elf">Term49</asset>
<icon><image>icon.png</image></icon>
<env var="LD_LIBRARY_PATH" value="app/native/lib"/>
<env var="ENV" value="../app/native/boot.sh"/>
<action system="true">run_native</action><action>access_internet</action>
</qnx>""".encode()
    manifest = f"""Archive-Manifest-Version: 1.1
Archive-Created-By: ClaudeBerry10

Package-Type: application
Package-Author: Kaiser9820
Package-Author-Id: {author}
Package-Name: {APP}
Package-Id: {uid}
Package-Version: {VERSION}
Package-Version-Id: {vid}
Package-Architecture: armle-v7

Application-Name: ClaudeBerry10
Application-Id: {uid}
Application-Description: SSH and tmux for the BlackBerry Classic
Application-Version: {VERSION}
Application-Version-Id: {vid}
Application-Requires-System: BlackBerry 10/10.3.0.0
Application-Development-Mode: true

Entry-Point-Name: ClaudeBerry10
Entry-Point: ENV=../app/native/boot.sh LD_LIBRARY_PATH=app/native/lib app/native/Term49
Entry-Point-Type: Qnx/Elf
Entry-Point-Icon: native/icon.png
Entry-Point-User-Actions: access_internet
Entry-Point-System-Actions: run_native

"""
    for name, data in files.items():
        manifest += f"Archive-Asset-Name: {name}\nArchive-Asset-SHA-512-Digest: {encode(sha512(data).digest())}\n"
        if data.startswith(b"\x7fELF"):
            manifest += "Archive-Asset-Type: Qnx/Elf\n"
        manifest += "\n"
    out = ROOT / "ClaudeBerry10.bar"
    with ZipFile(out, "w") as z:
        for name, data in {"META-INF/MANIFEST.MF": manifest.replace("\n", "\r\n").encode(), **files}.items():
            info = ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.external_attr = (0o100755 if data.startswith(b"\x7fELF") else 0o100644) << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED)
    print(sha256(out.read_bytes()).hexdigest(), out.name)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
