"""Start a new map in SourceArt/<NAME>, or add the art tools to one whose outline is approved.

Run from the repository: python3 .claude/skills/map-making/new_map.py NAME          the outline kit (rules, bots, minimap, greybox, key views)
                         python3 .claude/skills/map-making/new_map.py NAME --art    the art tools of BRANCH V10, pointed at NAME
Existing files are never overwritten.
"""
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
V10 = REPO / "SourceArt/BRANCH_V10/corner"
# Tools that hold no place of BRANCH. What draws BRANCH itself (build_corner, street, surroundings, lots, bridge, vehicles, signs) is read, not copied.
ART = """kit.py sculpt.py steps.py cores.py layers.py atelier.py look.py smart.py sky.py cull.py visible.py lift.py backs.py export_unity.py
check_backs.py check_clip.py clip_groups.py check_double.py check_footprint.py check_visible.py gate.sh material_cards.json looks.json""".split()


def main():
    if len(sys.argv) < 2 or not re.fullmatch(r"[A-Z][A-Z0-9_]+", sys.argv[1]):
        sys.exit("Give the map a name in capitals, for example QUIAPO")
    name = sys.argv[1]
    home = REPO / "SourceArt" / name
    art = "--art" in sys.argv
    if art and not (home / "layout.json").exists():
        sys.exit(f"{home} has no layout.json yet. The outline comes first.")
    jobs = [(V10 / f, home / "corner" / f) for f in ART] if art else [(f, home / f.relative_to(HERE / "starter")) for f in sorted((HERE / "starter").rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
    for src, dst in jobs:
        if dst.exists():
            print("kept", dst.relative_to(REPO))
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if art and src.suffix in (".py", ".sh"):
            dst.write_text(src.read_text(encoding="utf-8").replace("branch_layout_spec_v3.json", "layout.json").replace("BRANCH_V10", name), encoding="utf-8")
        else:
            shutil.copy(src, dst)
        print("made", dst.relative_to(REPO))
    if art:
        shutil.copytree(V10 / "fonts", home / "corner/fonts", dirs_exist_ok=True)


if __name__ == "__main__":
    main()
