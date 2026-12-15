import launcher as l
from PIL import Image, ImageChops, ImageStat
import os, sys, time, subprocess as sp, io, collections

def region(x,y,w,h,scale):
    # Bound to the launcher, compare pixels in RAM only.
    raw=sp.check_output(['grim','-s','1','-g',f'{x},{y} {w}x{h}','-t','ppm','-'],timeout=2)
    return Image.open(io.BytesIO(raw)).convert('RGB')

def procids():
    return sp.check_output(['ps','-C','vivid-producer,vivid-layer-shell-consumer,vivid-scene-renderer,vivid-web-renderer','-o','pid=']).split()

def test():
    if not sp.call(['pgrep','-x','rofi'],stdout=sp.DEVNULL): raise RuntimeError('Rofi is in use')
    d=l.state(); m=next(m for m in l.hypr('monitors') if (m['name']==sys.argv[1] if len(sys.argv)>1 else m['focused']))
    o=l.live_output(d,m); before=procids()
    cmd=l.rofi_args(l.make_theme()) + ['-m', m['name'],'-dmenu','-p','Preview test']
    # No commands can be launched from this empty test menu.
    menu=sp.Popen(cmd,stdin=sp.DEVNULL, stdout=sp.DEVNULL)
    preview=None
    try:
        time.sleep(.42)
        lays=l.hypr('layers'); rofis=[(k,v) for k,mo in lays.items() for v in mo['levels']['3'] if v['pid']==menu.pid]; print('menu',rofis)
        if len(rofis)!=1 or rofis[0][0]!=m['name']:return
        layer=rofis[0][1]; x,y,w,h=l.panel(layer,m); x+=layer['x']-m['x']; y+=layer['y']-m['y']; print('expected rectangle',x,y,w,h)
        left=x-l.BORDER+m['x'];top=y-l.BORDER+m['y']
        img=region(left-10, top-10,l.WIDTH+20,l.HEIGHT+20,1)
        if os.getenv("SAMPLE"):img.resize((420,224)).save("test-"+m["name"]+".png")
        # Find the long border stripes near the intended edges, no screenshot files.
        for orient,rot in [('rows',img),('cols',img.transpose(Image.Transpose.TRANSPOSE))]:
            hits=[]
            for i in [*range(22),*range(rot.height-22,rot.height)]:
                col,n=collections.Counter(rot.crop((0,i,rot.width,i+1)).get_flattened_data()).most_common(1)[0]
                if n>rot.width*.85: hits.append((i-10, n, col))
            print(orient,hits[:12])
        if os.getenv('STATIC_ONLY'):return
        preview=l.attach(menu,m,o,True)
        time.sleep(.58)
        print('preview',preview.pid,preview.poll(),[(it['namespace'],it['x'],it['y'],it['w'],it['h']) for it in l.hypr('layers')[m['name']]['levels']['2']])
        print('outputs during',[(o['displayKey'],o['outputId'],o['active'],o['routeWidth'],o['routeHeight']) for o in l.state()['outputs']])
        a=region(x+m['x']+5,y+m['y']+5,w-10,h-10,1);time.sleep(.45);b=region(x+m['x']+5,y+m['y']+5,w-10,h-10,1)
        if os.getenv("SAMPLE"):region(left-10,top-10,l.WIDTH+20,l.HEIGHT+20,1).resize((520,277)).save("live-"+m["name"]+".png")
        print('mean frame delta',ImageStat.Stat(ImageChops.difference(a,b)).mean)
    finally:
        if menu.poll() is None:menu.terminate()
        menu.wait(timeout=1.5)
        if preview:print('preview exit',preview.wait(timeout=2))
        time.sleep(.28)
        print('output count',len(l.state()['outputs']),'desktop processes unchanged',before==procids(), 'remaining overlays', [v['namespace'] for v in l.hypr('layers')[m['name']]['levels']['3']])
if __name__=='__main__':test()
