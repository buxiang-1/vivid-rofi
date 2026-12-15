import launcher as l, check as c
import subprocess as sp, time, os
from PIL import ImageStat, ImageChops
if not sp.call(['pgrep','-x','rofi'],stdout=sp.DEVNULL): raise SystemExit('menu in use')
mon=next(m for m in l.hypr('monitors') if m['focused']); before=c.procids()
app=sp.Popen([os.getenv('LAUNCHER','./launcher.py')]); menu=None
try:
    for i in range(35):
        time.sleep(.07)
        levels=l.hypr('layers')[mon['name']]['levels']; layers=levels['3']+levels['2']
        for v in layers:
            if v['namespace']=='rofi' and int(open('/proc/%s/stat'%v['pid']).read().split()[3])==app.pid: menu=v
        if menu and any(it['namespace']=='vivid-rofi-preview' for it in layers):break
    print('layers:',[(v['namespace'], v['x'],v['y'],v['w'],v['h'])for v in layers]);print('time to overlay (approx)', (i+1)*70,'ms')
    assert menu
    x,y,w,h=l.panel(menu,mon); x+=menu['x']; y+=menu['y']; time.sleep(.38)
    box=(x-l.BORDER,y-l.BORDER,l.WIDTH,l.HEIGHT,1)
    a=c.region(*box);time.sleep(.36);b=c.region(*box)
    if os.getenv('SAMPLE'):b.resize((600,314)).save('menu-result.png')
    for name,clip in [('art',(80,10,704,614)),('list',(730,10,1180,614))]:
        print(name,'frame difference',ImageStat.Stat(ImageChops.difference(a,b).crop(clip)).mean)
finally:
    if menu and app.poll() is None and any(i['pid']==menu['pid'] and i['namespace']=='rofi' for i in l.hypr('layers')[mon['name']]['levels']['3']):
        os.kill(menu['pid'],15)
    print('launcher rc',app.wait(timeout=3))
    time.sleep(.25)
    print('remaining preview:',[v['namespace'] for lv in l.hypr('layers')[mon['name']]['levels'].values() for v in lv if v['namespace']=='vivid-rofi-preview'],'desktop unchanged',before==c.procids(),'Vivid outputs:',[(o['displayKey'],o['active']) for o in l.state()['outputs']])
