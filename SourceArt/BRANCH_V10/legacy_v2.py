"""Read the old V2 to V9 layout JSON as a V10 spec, so the old map meets the same rules."""
import json
from pathlib import Path

OLD = Path(__file__).resolve().parents[2] / "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec_v2.json"


def box(o):
    return [[o["min_x"], o["min_z"]], [o["max_x"], o["min_z"]], [o["max_x"], o["max_z"]], [o["min_x"], o["max_z"]]]


def load():
    d = json.loads(OLD.read_text(encoding="utf-8-sig"))
    spec = {"map_id": "BRANCH_V9", "bounds": [-42, 42, -42, 46], "metrics": {}, "floors": [], "platforms": [],
            "decks": [], "pits": [], "stairs": [], "buildings": [], "covers": [], "roofs": []}
    for f in d["floors"]:
        top = f["max_y"]
        if top > 3:
            spec["decks"].append({"id": f["id"], "poly": box(f), "y": top, "thick": 0.35})
            continue
        spec["floors"].append({"id": f["id"], "poly": box(f)})
        if top < -1:
            spec["pits"].append({"id": f["id"], "poly": box(f), "y": top})
        elif top > 0:
            spec["platforms"].append({"id": f["id"], "poly": box(f), "y": top})
    for s in d["stairs"]:
        a, b = s["start"], s["end"]
        spec["stairs"].append({"id": s["id"], "from": [a["x"], a["z"]], "to": [b["x"], b["z"]],
                               "y0": a["y"], "y1": b["y"], "width": s["width_m"]})
        half = s["width_m"] / 2
        spec["floors"].append({"id": s["id"] + "_f", "poly": [
            [a["x"] - half, min(a["z"], b["z"])], [a["x"] + half, min(a["z"], b["z"])],
            [a["x"] + half, max(a["z"], b["z"])], [a["x"] - half, max(a["z"], b["z"])]]})
    # Only boxes that reach the ground, or stand on a deck, are solid.
    for o in d["buildings"]:
        spec["buildings"].append({"id": o["id"], "poly": box(o), "base": o["min_y"], "top": o["max_y"]})
    for o in d["covers"] + d["vehicles_and_landmarks"][:2]:
        spec["covers"].append({"id": o["id"], "center": [o["center"]["x"], o["center"]["z"]],
                               "size": [o["size"]["x"], o["size"]["z"]], "yaw": o.get("yaw_deg") or 0,
                               "base": o["min_y"], "top": o["max_y"]})
    pos = lambda p: [p["x"], p["z"]] + ([p["y"]] if p["y"] > 2 else [])
    spec["spawns"] = {"attackers": [pos(s["position"]) for s in d["spawns"] if s["team"] == "Attacker"],
                      "defenders": [pos(s["position"]) for s in d["spawns"] if s["team"] == "Defender"]}
    spec["sites"] = {}
    for s in d["spike_sites"]:
        spec["sites"][s["site_id"]] = {"poly": box(s), "plants": {
            p["kind"].lower(): pos(p["position"]) for p in s["plant_pockets"]}}
    line = lambda n, c, m=5.0: {"id": n, "min": m, "choke": 4.4, "center": c}
    spec["lanes"] = [
        line("A Long", [[-24, -14], [-22, -5], [-25.2, 7]], 7), line("Zaguan", [[-9, -2.4], [-18, -2.4]]),
        line("Imprenta", [[-15.7, 0.5], [-15.7, 7]]), line("Mid Escolta", [[-3.5, -14], [-3.5, -9.2], [3.5, -9.2], [3.5, -5]], 9),
        line("Mid Arcade", [[-2.5, 3], [-2.5, 16]], 9), line("Karinderya", [[6.5, -3.5], [15.5, -3.5]]),
        line("B Long", [[22, -14], [21.5, -4], [20.2, 7]], 7), line("Underpass", [[34.3, 11.5], [34.3, 20]], 4.5)]
    e = lambda n, s, side, at, al: {"id": n, "site": s, "side": side, "at": at, "along": al}
    spec["entrances"] = [
        e("A Long", "A", "attack", [-25.2, 6.8], [0, 1]), e("Imprenta", "A", "attack", [-15.7, 6], [0, 1]),
        e("Azotea stair", "A", "both", [-15.05, 8.6], [0, 1]), e("Estero", "A", "defend", [-27, 26], [0, 1]),
        e("B Long", "B", "attack", [20.2, 6.4], [0, 1]), e("Underpass exit", "B", "attack", [33, 25], [-1, 0]),
        e("Concourse stair", "B", "both", [14.7, 8.6], [0, 1]), e("LRT ramp", "B", "defend", [25.2, 25.4], [0, 1])]
    spec["hideouts"] = []
    spec["holds"] = []
    spec["mid"] = {"poly": [[-8, -14.5], [7.2, -14.5], [7.2, 17.5], [-8, 17.5]], "contact": [-3, 3.2]}
    spec["callouts"] = []
    return spec
