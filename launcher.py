#!/usr/bin/env python3
"""Win+A: unchanged drun search with an optional live display-v1 preview."""
import http.client
import json
import os
import re
from pathlib import Path
import subprocess as sp
import sys
import time

HOME = Path.home()
ROOT = HOME / '.local/lib/vivid-rofi'
THEME = HOME / '.local/share/hyde/rofi/themes/style_1.rasi'
STATIC = ROOT / 'plain-launcher'
# Logical coordinates. Match the existing 63em x 33em HyDE style_1 at 10pt.
WIDTH, HEIGHT, WALL, BUTTONS, BORDER = 1198, 628, 704, 72, 4


def hypr(item):
    return json.loads(sp.check_output(['hyprctl', '-j', item], timeout=.4))


def state():
    # Loopback only (never proxy wallpaper paths). The launcher never sets Vivid state.
    conn = http.client.HTTPConnection('127.0.0.1', 8765, timeout=.25)
    try:
        conn.request('GET', '/api/state')
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('state unavailable')
        return json.loads(response.read(2**21))['control']['payload']
    finally:
        conn.close()


def live_output(data, mon):
    outputs = [o for o in data['outputs'] if o['displayKey'] == mon['name']]
    if len(outputs) != 1 or mon['transform'] != 0:
        raise ValueError('no unique unrotated desktop')
    o = outputs[0]
    if (not o['active'] or o['desktop'] != 'layer-shell' or
        (o['physicalWidth'], o['physicalHeight']) != (mon['width'], mon['height']) or
        abs(o['scale'] - mon['scale']) > .001 or o['logicalWidth'] < WIDTH + 8 or
        o['logicalHeight'] < HEIGHT + 64):
        raise ValueError('unsupported output')
    return o


def make_theme():
    # Remove HyDE's two static backgrounds in this menu only. The live surface
    # lives on the top layer, below Rofi's transparent overlay and its widgets.
    text = THEME.read_text()
    if '"dummywall"' not in text or '"mode-switcher"' not in text:
        raise ValueError('unexpected theme')
    text, count = re.subn(r'^\s*background-image:\s*url\([^;]+;[ \t]*$', '', text, flags=re.M)
    if count != 2:
        raise ValueError('unexpected theme images')
    cache = HOME / '.cache/vivid-rofi'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache/'full-menu.rasi'
    if not path.exists() or path.read_text() != text:
        tmp = cache / f'full-menu-{os.getpid()}.rasi'
        tmp.write_text(text)
        tmp.replace(path)
    return path


def icon_theme():
    # Follow HyDE changes without evaluating shell or Hyprland config.
    try:
        state_file = (HOME/'.local/state/hyde/staterc').read_text()
        title = re.search(r'^HYDE_THEME="([^"/]+)"', state_file, re.M)[1]
        text = (HOME/'.config/hyde/themes'/title/'hypr.theme').read_text()
        return re.search(r'^\$ICON_THEME\s*=\s*([A-Za-z0-9_ .-]+)', text, re.M)[1].strip()
    except (OSError, TypeError, ValueError):
        return 'Tela-circle-dracula'


def rofi_args(theme):
    # Render only the border and interactive controls above the wallpaper.
    layout = (f'window {{ width: {WIDTH}px; height: {HEIGHT}px; border: {BORDER}px; '
              'border-radius: 0px; location: center; anchor: center; background-color: transparent; } '
              f'dummywall {{ width: {WALL}px; }} mode-switcher {{ width: {BUTTONS}px; }} '
              'listbox {background-color: transparent;} element {border-radius: 10px; text-color: #ffffffff;}')
    return ['rofi', '-wayland-layer', 'overlay', '-show-icons', '-theme', str(theme), '-theme-str', layout,
            '-theme-str', '* {font: "JetBrainsMono Nerd Font 10";}',
            '-theme-str', 'configuration {icon-theme: "%s";}' % icon_theme()]


def panel(layer, mon):
    if (layer['w'] < WIDTH or layer['h'] < HEIGHT or
        abs(layer['w'] + mon['reserved'][0] + mon['reserved'][2] - mon['width']/mon['scale']) > 1):
        raise ValueError('Rofi surface too small')
    x = (layer['w'] - WIDTH)//2
    y = (layer['h'] - HEIGHT)//2
    return x+BORDER, y+BORDER, WIDTH-2*BORDER, HEIGHT-2*BORDER


def preview_env(layers):
    # Match the active consumer, not just a preference that may have changed.
    env = os.environ.copy()
    try:
        pid = int((Path(env['XDG_RUNTIME_DIR']) / 'vivid-rofi-nvidia.pid').read_text())
    except (KeyError, OSError, ValueError):
        return env
    if any(it['pid'] == pid and it['namespace'] == 'vivid'
           for level in ('0', '1') for it in layers.get(level, [])):
        env.update(__NV_PRIME_RENDER_OFFLOAD='1',
                   __EGL_VENDOR_LIBRARY_FILENAMES='/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
    return env


def attach(rofi, mon, output, debug=False):
    # Only attach to our own mapped Rofi, never to a generic foreground window.
    deadline = time.monotonic() + .85
    while time.monotonic() < deadline and rofi.poll() is None:
        time.sleep(.035)
        layers = hypr('layers')[mon['name']]['levels']
        if not any(item['namespace']=='vivid' for level in ('0','1') for item in layers.get(level, [])):
            return None
        for layer in layers.get('3', []):
            if layer['namespace'] != 'rofi' or layer['pid'] != rofi.pid:
                continue
            rect = panel(layer, mon)
            info = [output[k] for k in ('consumerOutputId','monitorIndex','logicalWidth',
                                         'logicalHeight','physicalWidth','physicalHeight')]
            fd = os.pidfd_open(rofi.pid)
            try:
                args = [ROOT/'preview',str(fd),mon['name'],*map(str,rect),*map(str,info),
                        str(round(output['scale']*120))]
                return sp.Popen(args, pass_fds=(fd,), stdin=sp.DEVNULL, env=preview_env(layers),
                                stderr=None if debug else sp.DEVNULL)
            finally:
                os.close(fd)
    return None


def main():
    try:
        if (ROOT/'disabled').exists() or not (Path(os.environ['XDG_RUNTIME_DIR'])/'vivid/display-v1.sock').is_socket():
            raise ValueError('static mode')
        mon = next(m for m in hypr('monitors') if m['focused'])
        data = state()
        out = live_output(data, mon)
        layers = hypr('layers')[mon['name']]['levels']
        if not any(item['namespace'] == 'vivid' for level in ('0','1') for item in layers.get(level, [])):
            raise ValueError('wallpaper is off')
        theme = make_theme()
        args = rofi_args(theme) + ['-show','drun','-run-command',
            str(HOME/'.local/lib/hyde/app2unit.sh')+' --fuzzel-compat -- {cmd}']
        rofi = sp.Popen(args)
    except Exception as e:
        print('Vivid: using plain launcher:', e, file=sys.stderr)
        os.execl(STATIC, str(STATIC))
    preview = None
    try:
        preview = attach(rofi, mon, out)
    except Exception as e:
        print('Vivid: using transparent menu:', e, file=sys.stderr)
    rofi.wait()
    if preview:
        try:
            preview.wait(timeout=.6)
        except sp.TimeoutExpired:
            preview.terminate()
            try:
                preview.wait(timeout=.6)
            except sp.TimeoutExpired:
                preview.kill()
                preview.wait()

if __name__ == '__main__':
    main()
