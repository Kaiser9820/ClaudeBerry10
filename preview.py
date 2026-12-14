"""Render upstream UI code using desktop Java2D for a physical-pixel Q20 preview."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

root=Path(sys.argv[1])
classes=sys.argv[2]
with tempfile.TemporaryDirectory() as work:
    d=Path(work)
    code=Path('headless.java.in').read_text()
    for part in code.split('// FILE ')[1:]:
        name,body=part.split('\n',1)
        (d/name).write_text('package javax.microedition.lcdui;\n'+body)
    sp.run(['javac','-cp',classes,'-d',work,*d.glob('*.java')],check=True)
    sp.run(['java','-Djava.awt.headless=true','-cp',work+':'+classes+':'+str(root/'ssh/res'),'javax.microedition.lcdui.Preview'],check=True)
