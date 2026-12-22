"""Give every building its own mix of painted variants.

Run after build_corner.py: python corner/assign_variants.py, then build again.
Reads build/pairs.json (which building uses which material). Writes one 'auto' look per surface and texture, and 'zones', the
list that says which building wears it, so two buildings with the same surface share one material on the phone.
Hand-written entries keep their tint; only their texture is chosen here.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# material: textures in turn, with an optional tint and roughness
MIX = {
    "plaster": ["plaster_worn", "plaster_peeled", "plaster_patched", "plaster_mossy", "plaster_sooty", "plaster_worn", "plaster_peeled"],
    "joinery": ["joinery_plain", "joinery_worn", "joinery_grey", "joinery_worn"],
    "shutter": ["shutter_green", "shutter_cream", "shutter_blue", "shutter_green_peeled", "shutter_oxide"],
    "hardwood": ["wood", "wood_worn", "wood_silver", "wood_dark"],
    "stone": ["stone_worn", "stone_chipped", "marble", "stone_lichen"],
    "adobe": ["tuff", "tuff_worn", "tuff_mossy", "tuff_dark"],
    "teja": ["teja", "teja_lichen", "teja_dark", "teja", "teja_new"],
    "capiz": ["capiz", "capiz_amber", "capiz_patched"],
    "iron": ["iron_black", "iron_rust", "iron_black"],
    "crate": ["crate", "crate_old", "crate_wet"],
    "jute": ["jute", "jute_wet"],
    "granite": ["granite", "granite_polished", "granite_mossy", "granite_wet"],
    "concrete": ["concrete_clean", "concrete_stained", "concrete_worn", "concrete_cracked", "concrete_mossy"],
    "slab": ["concrete_clean", "asphalt", "concrete_cracked", "asphalt_patched", "concrete_clean"],
    "chb": ["hollow_block", "hollow_block_old"],
    "paint": ["paint_chalky", "paint_stained", "paint_clean", "paint_peeling"],
    "paint2": ["gate_green", "gate_red"],
    "rolap": ["rolap_clean", "rolap_scratched", "rolap_rust"],
    "tin": ["tin_clean", "tin_rust", "tin_painted"],
    "steel": ["steel_painted", "steel_chipped"],
    "tarp": ["tarp_blue", "canvas_stripe", "tarp_faded", "canvas_blue"],
    "plastic": ["plastic_red", "plastic_yellow", "plastic_blue"],
    "poster": ["paper_teatro", "paper_bodega", "paper_torn"],
}


def assign(looks, pairs):
    base = {k["name"]: k for k in looks if not k.get("auto") and "@" not in k["name"]}
    hand = {k["name"]: k for k in looks if not k.get("auto")}
    out, zones = list(hand.values()), {}
    for m, turn in MIX.items():
        for i, z in enumerate(sorted(z for q, z in pairs if q == m)):
            name = f"{m}@{z}"
            if name in hand:
                hand[name]["tex"] = turn[i % len(turn)]
            else:
                tex = turn[i % len(turn)]
                zones[name] = f"{m}-{tex}"
                if not any(k["name"] == zones[name] for k in out):
                    out.append({**base[m], "name": zones[name], "tex": tex, "auto": True})
    return out, zones


def main():
    p = HERE / "looks.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    pairs = [tuple(q) for q in json.loads((HERE.parent / "build/pairs.json").read_text())]
    looks, zones = assign(d["looks"], pairs)
    p.write_text('{"note": ' + json.dumps(d["note"]) + ',\n "looks": [\n' + ",\n".join("  " + json.dumps(k) for k in looks) + "\n],\n \"zones\": " + json.dumps(zones, indent=2) + "}\n", encoding="utf-8", newline="\n")
    print("LOOKS", len(looks), "textures used", len({k["tex"] for k in looks}))


if __name__ == "__main__":
    main()
