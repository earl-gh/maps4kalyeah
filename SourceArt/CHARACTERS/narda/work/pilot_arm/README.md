# Right arm pilot: scripts

Study scripts. They read copies of her mesh and write only `.pkl`, `.npz` and `.png` files next to them. Those files stay out of git.
They expect the working paths of the build machine (`/opt/kalyeah-hero-study`, and `/opt/khs` for the polished clips).

1. `look2.py`, then `split.py`: find which faces are shirt and which are hair.
2. `build1.py f .1 b1.pkl 4 .05 .05 .1`: the new arm rows in quads.
2b. Copy `b1.pkl` to `b1_round2.pkl`, then `fill.py .28`: a little more flesh above the elbow.
3. `solid.py 4`: the weights that keep the body of the arm. The result is `qr4.pkl`.
3b. `combine.py`: puts the new arm weights beside the old shirt weights in `qh.pkl`.
4. `body.py`: the thickness test. `jt.py`: volume, sharp edges, crushed and crossing faces.
5. `clip_check.py`: old against new in 6 frames of each of the 87 clips.
6. `blind.py`: side by side pictures without labels.

`sleeve.py` and `iron.py` are the sleeve attempts that did not win.

`girth.py` and `limbs.py` measure how thick each limb stays when it bends. `used.py` and `used2.py` measure how far the clips bend each joint. `three.py` draws original, last round and now, and needs `qh_round2.pkl`, the weights of the round before.
The score in `body.py` is the one of round 3.
