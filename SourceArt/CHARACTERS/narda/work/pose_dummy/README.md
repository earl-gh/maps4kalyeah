# Pose dummy

A plain gray kid mannequin for animation reference. It has real child proportions (126.5 cm), a blank head and a sealed shell with no body detail. It is not a game asset.

- Shape source: the MakeHuman base mesh and child shapes inside the Python package `anny` 0.6.2. Those files are CC0 1.0. The rest of the package is Apache 2.0. The user asked for this dummy on 2026-12-23.
- Get it: `pip download --no-deps anny==0.6.2 -d dl`, then unpack the wheel into `an/`.
- Order: `body.py` (makes the dummy), `poses.py` (key poses), `film.py` (motion and joint test), `go.sh file.npz folder width height [fast]` (Blender pictures), `lay.py` (sheet and film frames).
- `kin.py` holds the joints. Each one is an anatomical angle with a hard limit: elbow 3 to 140, palm up 85, palm down 80, wrist 60 each way, knee 2 to 138, foot up 32. A lunge may pass the foot limit by a few degrees. `film.py` prints it.
- `slinky.py` tests Narda's clips for flips. It needs the files of `../pilot_arm`.
