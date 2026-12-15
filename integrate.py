"""Small, checked integration points against pinned ClaudeBerry 0.12.2."""
from pathlib import Path
import sys
import shutil
dest=Path(sys.argv[1])/'berryssh/device'
for name in ['Wire.java','Link.java']:
    shutil.copy(Path(__file__).with_name(name),dest/name)
p=dest/'BerrysshMIDlet.java'
s=p.read_text()
def change(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
change('    private ListScreen connections;', '''    private ListScreen connections;
    private Link link;
    private final Command manualAddress=new Command("Link by address",Command.SCREEN,7);
    private final Command forgetLaptop=new Command("Forget laptop",Command.SCREEN,8);
    void linkHome(){refreshConnections();connections.select(0);display.setCurrent(connections);}
    Settings linkSettings(){return settings;}
    BitmapFont linkFont(int f)throws IOException{return loadFont(f);}
    protected void onResume(){super.onResume();if(link!=null)link.wake();}''')
change('connections.setHint("Menu for New, Edit, Delete, Settings");','''link=new Link(this,connections);
        connections.setHint("Move to choose  ·  Click to open  ·  Menu for options");
        connections.addCommand(manualAddress);
        connections.addCommand(forgetLaptop);''')
change('        // Only on launch:', '''        if(link!=null){link.start(null);return;}
        // Only on launch:''')
change('        connections.setRows(names, details);','''        String[] full=new String[names.length+1],info=new String[details.length+1];
        full[0]=link.name();info[0]=link.detail();
        System.arraycopy(names,0,full,1,names.length);
        System.arraycopy(details,0,info,1,details.length);
        connections.setRows(full,info);''')
change('    private void open(int index) {','''    private void open(int index) {
        if(index==0){if(link!=null){link.start(null);return;}}
        index--;''')
change('int index = connections.selectedIndex();','int index = connections.selectedIndex()-1;')
change('        if (from == connections) {','''        if (from == connections) {
            if(command==manualAddress){link.address();return;}
            if(command==forgetLaptop){link.forget();return;}
            if(connections.selectedIndex()==0 && (command==edit||command==delete)){
                if(command==edit)link.address();else link.forget();
                return;
            }''')
change('protected void pauseApp() {','protected void pauseApp() {\n        if(link!=null)link.pause();')
change('protected void destroyApp(boolean unconditional) {','protected void destroyApp(boolean unconditional) {\n        if(link!=null)link.stop();')
p.write_text(s)
