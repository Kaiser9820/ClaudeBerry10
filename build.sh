#!/bin/bash
set -eu
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt="$sdk/build-tools/${BUILD_TOOLS:-34.0.0}"
jar="$sdk/platforms/android-${PLATFORM:-34}/android.jar"
archive=${1:-claudeberry-main.zip}
if [ ! -f "$archive" ] && [ "$#" = 0 ]; then archive=$HOME/Downloads/claudeberry-main.zip; fi
echo "0563ead84e49f51e9326f97bfd1e361896f784808e63c0a900ba18024e5d6d1c  $archive" | sha256sum -c -
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
unzip -q "$archive" -d "$out"
src=$out/claudeberry-main
mkdir -p "$out"/{classes,res/drawable-nodpi,dex}
cp "$src/ssh/res/icon.png" "$out/res/drawable-nodpi/icon.png"
cp -r "$src/ssh/res/fonts" "$out/dex/"
cp "$src"/{LICENSE,NOTICE.md} "$out/dex/"
cp PORT.md "$out/dex/"
cp -r "$src/ssh/src/berryssh" "$out/"
cp VoiceRecorder.java UsbLaunchReceiver.java "$out/berryssh/device/"
sed -i 's|x.com/|github.com/|g' "$out/berryssh/device/AboutScreen.java"
sed -i 's/BlackBerry 9900/BlackBerry Classic Q20/g;s/private String badge = ""/private String badge = "@Kaiser9820"/' "$out/berryssh/device/BerrysshMIDlet.java"
python3 - "$out" <<'PY'
import sys,pathlib
out=pathlib.Path(sys.argv[1])
for block in pathlib.Path('adapter.java.in').read_text().split('// FILE ')[1:]:
    name,source=block.split('\n',1)
    f=out/'javax/microedition'/name
    f.parent.mkdir(parents=True,exist_ok=True)
    import os
    if os.environ.get('KEYDEBUG'):source=source.replace('DEBUG_KEYS=false','DEBUG_KEYS=true')
    f.write_text('package javax.microedition.'+name.split('/')[0]+';\n'+source)
p=out/'berryssh/device/BerrysshMIDlet.java'
s=p.read_text()
s=s.replace("protected void pauseApp() {", """protected void pauseApp() {
        recorder.cancel();
        if (canvas != null) canvas.setRecording(false);""")
s=s.replace("private void shutdown() {", """private void shutdown() {
        recorder.cancel();
        synchronized (promptLock) {
            promptAnswer = Boolean.FALSE;
            promptLock.notifyAll();
        }""")
p.write_text(s)
p=out/'berryssh/terminal/VT320.java'
s=p.read_text()
old='BackSpace[0] = BackSpace[1] = BackSpace[2] = BackSpace[3] = "\\b";'
assert s.count(old)==1,'VT320 backspace line not found'
s=s.replace(old,old.replace('"\\b"','"\\177"'))
p.write_text(s)
p=out/'berryssh/device/TerminalCanvas.java'
s=p.read_text()
old="if (keyCode == 8 || keyCode == 127 || keyCode == -8) {"
assert s.count(old)==1,'panel backspace not found'
s=s.replace(old,"""if (keyCode == 8 || keyCode == 127) {
            // The real Backspace key deletes; only the Back command (-8) steps the panel.
            closePanel();
            if (keyboard != null) {
                keyboard.keyPressed(keyCode, 0);
            }
            return;
        }
        if (keyCode == -8) {""")
p.write_text(s)
p=out/'berryssh/crypto/EntropyPool.java'

s=p.read_text()
a=s.index('    public void seed()')
b=s.index('    public byte[] nextBytes',a)
s=s[:a]+'''    public synchronized void seed() {
        byte[] bytes = new byte[32];
        new java.security.SecureRandom().nextBytes(bytes);
        addSample(bytes);
        credit(REQUIRED_BITS);
    }

'''+s[b:]
p.write_text(s)
PY
linkdir=link
if [ ! -f link/integrate.py ]; then linkdir=.; fi
python3 "$linkdir/integrate.py" "$out"
javac -encoding UTF-8 -source 8 -target 8 -nowarn -bootclasspath "$jar:$bt/core-lambda-stubs.jar" -d "$out/classes" $(find "$out/berryssh" "$out/javax" -name '*.java')
javac -nowarn -cp "$out/classes:$jar" -d "$out/check" "$src"/spike2/src/*.java
for suite in CryptoTests TransportTests TerminalTests; do
 java -cp "$out/check:$out/classes:$jar" "$suite" > "$out/log" || { tail -30 "$out/log"; exit 1; }
 tail -1 "$out/log"
done
python3 preview.py "$src" "$out/classes"
"$bt/aapt" package -f -M AndroidManifest.xml -I "$jar" -S "$out/res" -F "$out/unsigned.apk"
"$bt/d8" --min-api 16 --lib "$jar" --output "$out/dex" $(find "$out/classes" -name '*.class')
(cd "$out/dex"; zip -qr ../unsigned.apk .)
"$bt/zipalign" -f 4 "$out/unsigned.apk" "$out/aligned.apk"
export KS_PASS=${KS_PASS:-android}
ks=${KEYSTORE:-$HOME/.android/debug.keystore}
"$bt/apksigner" sign --ks "$ks" --ks-key-alias "${KEY_ALIAS:-androiddebugkey}" --ks-pass "env:KS_PASS" --v1-signing-enabled true --out ClaudeBerry10.apk "$out/aligned.apk"
"$bt/apksigner" verify --verbose --min-sdk-version 16 ClaudeBerry10.apk
python3 bar.py
