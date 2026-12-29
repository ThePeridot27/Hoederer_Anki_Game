# Four themes for the medic's shelf (trial, 28 and 29 Dec 2026, third round)

The four the player picked out of twelve (11, 6, 2, 5): the sky over the camp, the winter garden, the book wagon, the records room. One a day, dealt by the day alone (`Shelf.themeFor`): every four days each comes once, in a random order, never the same two days running. **In the add-on since v0.30.0** (D120): `addon/web/js/shelf*.js`, `css/shelf.css`, `img/shelf`, `sounds/shelf`. Those files are the ones that count now; `page/` is the page he approved them on ("The medic's shelf: four themes", https://claude.ai/artifact/ErAEAsmrrUkNYHgW9AeMXS), kept as it was. New pictures are baked into `page/art` and copied to `addon/web/img/shelf`.

What he asked for, and what therefore has to stay:

- **How far**: everything goes by the day's progress towards the goal he sets for the day (all of today's cards if he sets none), 0 to 1. Leaving a session changes nothing.
- **Sky**: real stars and real constellations (`stars.py`), 10 to 14 of them, dealt anew each time the theme comes up. They are **never turned**: each stands as one sees it from Slovenia (north up, east to the left), and those that never rise there are left out; only which ones and where is dealt. Name, topic and count show only under the pointer. A constellation whose cards are all held keeps a faint outline, without name or flash (`Shelf.finished("stay")`; a setting offers "once" and "none"). The card is parchment, its three-star mark three stars out of an old atlas. A shooting star every minute or two: one (60 %), two (30 %) or three (10 %), one shortly after the other, each somewhere else.
- **Garden**: five pictures, from a broken pane and snow on the beds to full bloom in the sun (at 25, 50, 75 and 92 %); day breaks from 80 % on.
- **Wagon**: not all of it equally bright; lamps are weaker by day. Sixteen places outside (`roads.py`), four to a quarter: dread, uneasy, calm, hopeful; three hours each (`hours.py`), and no hour may turn a quarter's mood round (no pretty sunset over the uneasy ones). The day decides which. **It rolls only when the place changes.** The back is open canvas: two halves tied to the sides, a ragged strip, a tailboard with snow on it, never a clean frame round the picture (it looked like a television). The wind moves it in gusts: the canvas gives out how far each part can move as a light of its own (`flap` in `inside.py`), and the page shifts the picture there. The marker on the map moves with every card.
- **Records room**: uneasy at first, warm and at rest from 75 % on. What goes on in it is written in `page/room.js`; **the player isn't told**. It obeys the Horror effects setting (`Shelf.strange(0, 1, 2)`), never begins because of an answer, never right after a miss, and things move only while a card changes.
- **Three stars**: something red at the card's upper right corner in every theme (seal, label on a sprig, ribbon, flag in the folder). It has to be seen at once; the stars stand there only once.
- **Sound**: a quiet bed and now and then a single thing (`page/sound.js`), 10 to 25 dB under the sound of an answer (`loud.py` works it out).

## The page

- `shelf.js`, `night.js`, `room.js` and `sound.js` became the add-on's `shelf.js`, `shelf_sky.js`, `shelf_room.js` and `shelf_sounds.js`; what `trial.js` does for its few cards, `shelf_page.js` and `app.js` do there. What is different: drawing slows down when nobody is there and stops when one leaves, the constellations fill with today's cards, and the sounds follow the volume of the surroundings.
- Every light is a picture of its own (linear, cube root, `art/index.json` holds the scale) and the page adds them up. The road is a second picture behind the wagon's opening, with its depth: rolling moves each thing by how far away it is, fog and hour are added in the page. The records room is three pictures (A, B, C) put together out of three columns whose joins lie on its own edges, and a fourth (E) for the end.
- Only what is on the screen stays on the graphics card (`sweep`).

## Making the pictures

```
pip install bpy pyoidn OpenEXR opencv-python pillow playwright
mkdir -p raw out
SCALE=.5 SAMPLES=14 python garden.py 3 && python mix.py garden3 2.2     # a look in a minute: out/garden3.jpg
python sky_make.py && python sky_ground.py                             # full size: 4 to 16 minutes a picture on two cores
python garden.py 1                                                     # 1 to 5
python records.py A                                                    # A, B, C (as found, things moved), E (the end)
python inside.py && python roads.py mill                               # the wagon's inside; one place outside (names in hours.py)
python roadlook.py mill lake                                           # places in their three hours: out/road.jpg
CROP=.60,.42,.72,.63 python inside.py && python patch.py .60,.42,.72,.63 inside    # light a part of it anew
python bake.py sky garden1 garden5 rec:A inside road:mill skyset       # into page/art ("roads" does all sixteen)
python sprig.py                                                        # the sprig on the garden's three-star cards
python hours.py                                                        # the hours, into page/art/road.json
python stars.py package/data page/art/stars.json                       # the constellations (says where the data is from)
python make_shelf.py page/snd ESC                                      # the sounds the game doesn't have yet
```

## Looking and testing

```
python look.py "a|sky|0.5|Shelf.hover(Shelf.stars()[0])|0,0,1280,680|1"   # name|theme|progress|what to do first|part|scale
python flap.py out/f.jpg pass-0 20 20.3 20.6  # the canvas at the back at several moments
python visit.py out/v.jpg mill-0 wood-1-25   # places on the road from inside the wagon: name-hour-seconds
python roll.py 1 .2 .27 out/roll.jpg     # the wagon rolling, step by step
python events.py .1 NAME,NAME            # small things in the records room, step by step (their names are in page/room.js)
python cuts.py ABC,CCC                   # its three columns in any mixture
python trytest.py                        # everything the page has to do; csp.py: under a strict page policy; phone.py
python pack.py pub                       # the hosted page: the same, its pictures and sounds in a few bundles (test it: trytest.py pub)
```

An independent reviewer looked at this round before it went to him: sky 7.5, garden 8, wagon 8, records 7, three-star marks 6.5. What he found was changed afterwards; those changes were not scored again. Nobody here can hear or see it run at full speed: smoothness and sound are for the player to judge.
