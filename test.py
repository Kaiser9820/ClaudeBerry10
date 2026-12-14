"""Run after build.py on a Unix computer with Python 3."""
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from build import ROOT, encode, sha512

with ZipFile(ROOT / "ClaudeBerry10.bar") as z:
    assert z.testzip() is None
    mf = z.read("META-INF/MANIFEST.MF").decode().split("\r\n\r\n")
    assert set(z.namelist()) == {"META-INF/MANIFEST.MF"} | {
        item.splitlines()[0].split(": ")[1] for item in mf[4:] if item}
    for item in filter(None, mf[4:]):
        name, digest, *_ = item.splitlines()
        assert digest.split(": ")[1] == encode(sha512(z.read(name.split(": ")[1])).digest())
    assert "Entry-Point-User-Actions: access_internet\r\n" in mf[3]
    for path in ["Term49", "root/bin/ssh", "root/bin/mksh", "root/bin/ssh-keygen"]:
        assert z.read("native/" + path)[18:20] == b"\x28\x00"
    for path in ["boot.sh", "claudeberry.sh"]:
        assert z.read("native/" + path) == (ROOT / path).read_bytes()
print("BAR digests, permissions, scripts and ARM binaries passed")

with TemporaryDirectory() as d:
    env = dict(os.environ, HOME=d, PATH=d + ":" + os.environ["PATH"])
    mock = Path(d) / "ssh"
    mock.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$HOME/log"\nexit 255\n')
    mock.chmod(0o700)
    def run(keys):
        return sp.check_output(["sh", "claudeberry.sh"], env=env, input=keys,
                               cwd=ROOT, text=True, timeout=5)
    result = run('-oProxyCommand=x@host\n22\na@b\n65536\na@b;id\n22\nuser@lab\n2222\n\n\nq\n')
    assert result.count("Use user@") == 3 and result.count("SSH closed") == 2
    assert "user@lab : 2222" in run("q\n")
    args = (Path(d) / "log").read_text().splitlines()
    assert args.count("user@lab") == args.count("2222") == 2
    assert "StrictHostKeyChecking=ask" in args
    print("Invalid input, reconnect, saved profile and SSH arguments passed")
    assert args[-1].startswith("if command -v tmux ")
    shim = Path(d) / "tmux"
    shim.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    shim.chmod(0o700)
    assert sp.check_output(["sh", "-c", args[-1]], env=env, text=True).splitlines() == [
        "-u", "new-session", "-A", "-s", "bb"]
    print("Remote tmux arguments passed")
