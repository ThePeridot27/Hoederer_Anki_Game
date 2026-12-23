# Trial: the clerk, small

A small figure with clean flat shading who keeps a beat and makes one cut per right answer. Not in the add-on.

- `clerk.py`: the model (colours at the top, the resting pose in `REST`). `python clerk.py` shows him from four sides.
- `clerk2.py`: the second design: dormouse ears and tail, short wavy hair, a jaw, the scarf below the chin. Same clothes and the same joints, so `anim.py` can use it in place of `clerk.py`. `python clerk2.py sheet.jpg` draws the design sheet.
- `clerk3.py`: the third design: grown-up proportions (small head, long legs, real shoulders and hands), the same clothes, ears and tail. Standing still only: the lengths have changed, so the moves in `anim.py` need new key poses before they fit him. `python clerk3.py sheet.jpg` draws the design sheet.
- `anim.py`: two stances (`S0`, `S2`), the bounce (`idle`), a cut each way (`A`, `B`), the scarf (`lift`), the slash (`crescent`). One beat is 36 frames at 60 a second.
- `cel.py`, `rast.c`: the renderer: flat colour, one shadow tone, thin lines. Needs gcc, numpy, scipy, opencv.
- `python export.py 560 clerk.webp clerk.json` renders 130 frames into one sheet (about a minute, 2 MB), then `python pack.py` builds `clerk_cut_demo.html`, a page that plays him with the game's own hit sounds. `film.py` films it.

Playing him costs one drawImage per frame. The sheet takes about 70 MB of memory once it is unpacked; smaller frames would bring that down.
