import base64, json, glob, os
b = lambda p: base64.b64encode(open(p, 'rb').read()).decode(); H = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../addon/web/sounds/hit_*.ogg')))[:8]
s = open('page.html').read().replace('/*META*/', open('clerk.json').read(), 1).replace('/*SHEET*/', 'data:image/webp;base64,' + b('clerk.webp'), 1).replace('/*HITS*/', json.dumps([b(h) for h in H]), 1)
open('clerk_cut_demo.html', 'w').write(s); json.dump(H, open('/tmp/hits.json', 'w')); print(len(s) // 1024, 'KB')
