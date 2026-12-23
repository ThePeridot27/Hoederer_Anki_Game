# Trial: the clerk, drawn from code

A placeholder design for the player's character, not in the add-on. Everything is a curve; no pictures are loaded.

- `ink.py`: the paint engine (curves, soft relief, light in steps, folds, ink lines).
- `cloth.py`: knitting (stitch by stitch), fur, straps, brass, half-gloved fingers, lettering.
- `head.py`, `fig.py`: the drawing itself, back to front. The page is 3600 x 5000 units.
- `poster.py [scale] [out.jpg] [crop.jpg=x,y,w,h ...]`: light, background, the finished still. `python poster.py .28` takes 4 seconds, full size about 35.
- `motion.py part parts scale folder`: a five-second loop of 120 frames, made by bending the same curves.

Needs numpy, opencv, cairocffi, Pillow, fonttools, brotli and the Noto CJK fonts.
