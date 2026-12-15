"""Write an unsigned Qnx/Android development package for BB10."""
from base64 import urlsafe_b64encode
from hashlib import sha256, sha512
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

def encode(b):
    return urlsafe_b64encode(b).decode().rstrip('=')

app = 'io.github.kaiser9820.claudeberry10'
version = '0.3.5.1'
vid = 'test' + encode(version.encode().ljust(17))
uid = 'testDev_ClaudeQ20' + sha256(app.encode()).hexdigest()[:10]
author = 'gYA' + encode(sha256(b'Kaiser9820').digest()[:18])
apk = Path('ClaudeBerry10.apk')
with ZipFile(apk) as z:
    assert z.testzip() is None
    assert z.read('classes.dex')[:8] == b'dex\n035\0'
    assert len([n for n in z.namelist() if n.startswith('fonts/') and n.endswith('.png')]) == 5
    icon, = [n for n in z.namelist() if n.startswith('res/drawable') and n.endswith('/icon.png')]
    assets = {'android/'+apk.name: apk.read_bytes(), 'android/'+icon: z.read(icon)}
mf = f"""Archive-Manifest-Version: 1.2
Archive-Created-By: ClaudeBerry10

Package-Author: Kaiser9820
Package-Name: {app}
Package-Version: {version}
Package-Type: application
Package-Architecture: armle-v7
Package-Author-Id: {author}
Package-Id: {uid}
Package-Version-Id: {vid}

Application-Name: ClaudeBerry10
Application-Version: {version}
Application-Id: {uid}
Application-Version-Id: {vid}
Application-Development-Mode: true

Entry-Point-Name: ClaudeBerry10
Entry-Point-Icon: android/{icon}
Entry-Point-Type: Qnx/Android
Entry-Point: android://{app}?activity-name=berryssh.device.BerrysshMIDlet
Entry-Point-User-Actions: access_internet,record_audio

"""
for name,data in assets.items():
    mf += f'Archive-Asset-Name: {name}\nArchive-Asset-SHA-512-Digest: {encode(sha512(data).digest())}\n\n'
bar = Path('ClaudeBerry10-Q20.bar')
with ZipFile(bar,'w',ZIP_DEFLATED) as z:
    z.writestr('META-INF/MANIFEST.MF',mf.replace('\n','\r\n'))
    for name,data in assets.items():
        z.writestr(name,data)
with ZipFile(bar) as z:
    assert z.testzip() is None
    assert z.read('android/'+apk.name)==apk.read_bytes()
    for name in assets:
        assert encode(sha512(z.read(name)).digest()) in z.read('META-INF/MANIFEST.MF').decode()
for item in (bar,apk):
    print(sha256(item.read_bytes()).hexdigest(),item)
