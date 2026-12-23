"""Play a short session on the page and film it, sound included."""
import base64, json, os, subprocess, sys
import numpy as np
from playwright.sync_api import sync_playwright
OUT = '/tmp/cf'; subprocess.run(['rm', '-rf', OUT]); os.makedirs(OUT)
# calm answers, then a quick run: (seconds, key)
P = [(1.9, 1), (2.4, 1), (3.7, 1), (4.2, 1), (5.5, 1), (6.0, 1)] + [(7.2 + .25 * i, 1) for i in range(20)]; END = 14.4; FPS = 60
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); pg = b.new_page(viewport={'width': 960, 'height': 600}, device_scale_factor=1.5); pg.on('pageerror', lambda e: print('ERR', e)); pg.goto('file://' + os.path.abspath('clerk_cut_demo.html') + '#film'); pg.wait_for_function('window.ready')
    k = 0
    for i in range(int(END * FPS)):
        t = i / FPS
        if k < len(P) and t >= P[k][0]: pg.evaluate('press()'); k += 1
        pg.evaluate('tick(1000/%d)' % FPS); pg.screenshot(path=f'{OUT}/{i:04d}.jpg', type='jpeg', quality=93)
    log = pg.evaluate('log'); b.close()
print('hits at', [round(x[0] / 1000, 2) for x in log]); H = json.load(open('/tmp/hits.json')); SR = 48000; mix = np.zeros((int(END * SR) + SR, 2))
for ms, i in log:
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', H[i], '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout, np.float32).reshape(-1, 2); s = int(ms / 1000 * SR); n = min(len(a), len(mix) - s); mix[s:s + n] += a[:n] * .55
from scipy.io import wavfile; m = mix[:int(END * SR)]; print('peak %.2f' % abs(m).max()); wavfile.write('/tmp/cf.wav', SR, (np.clip(m, -1, 1) * 32767).astype(np.int16))
subprocess.run(f"ffmpeg -y -loglevel error -framerate {FPS} -i {OUT}/%04d.jpg -i /tmp/cf.wav -vf 'scale=1440:900:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p' -c:v libx264 -crf 17 -preset medium -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -shortest -movflags +faststart clerk_cut_demo.mp4", shell=True, check=True)
