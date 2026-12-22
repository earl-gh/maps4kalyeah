"""Give every building its own mix of painted variants.

Run after build_corner.py: python corner/assign_variants.py, then build again.
Reads build/pairs.json (which building uses which material). Writes one 'auto' look per surface and texture, and 'zones', the
list that says which building wears it, so two buildings with the same surface share one material on the phone.
Hand-written entries keep their tint; only their texture is chosen here.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# material: textures in turn, with an optional tint and roughness.
# Clean is normal. Damage needs a cause (water, salt air, traffic), so it is in WORN, by place, never in turn.
MIX = {
    "joinery": ["joinery_plain"], "shutter": ["shutter_green", "shutter_cream", "shutter_blue", "shutter_oxide"],
    "hardwood": ["wood"], "stone": ["marble"], "adobe": ["tuff"], "teja": ["teja", "teja_new", "teja"],
    "capiz": ["capiz", "capiz_amber"], "iron": ["iron_black"], "crate": ["crate"], "jute": ["jute"],
    "granite": ["granite", "granite_polished"], "concrete": ["concrete_clean"], "slab": ["concrete_clean"],
    "chb": ["hollow_block"], "paint2": ["enamel_green", "enamel_oxide"], "rolap": ["rolap_clean"],
    "tin": ["tin_clean", "tin_green"], "steel": ["steel_painted"], "tarp": ["tarp_blue", "canvas_stripe", "canvas_blue"],
    "plastic": ["plastic_red", "plastic_yellow", "plastic_blue"], "poster": ["paper_teatro", "paper_bodega", "paper_torn"],
    "bill": ["paper_room", "paper_liga", "paper_job"],
}
WORN = {  # the estero side is wet, the tyre shop is rough, the bodega is old, viaduct piers take the drains
    "adobe@W_EsteroHouse": "tuff_mossy", "granite@-36_-26": "granite_mossy", "stone@W_EsteroHouse": "stone_lichen",
    "joinery@SW_Bodega": "joinery_worn", "crate@SW_Bodega": "crate_old", "iron@W_EsteroHouse": "iron_rust",
    "iron@SE_Bahay": "iron_rust", "tin@SE_Lote": "tin_rust", "iron@SE_Lote": "iron_rust",
    "rolap@ForkB_Vulcanizing": "rolap_scratched", "tin@ForkB_Vulcanizing": "tin_rust", "concrete@LRT_Pier_S": "concrete_stained",
}


def assign(looks, pairs):
    base = {k["name"]: k for k in looks if not k.get("auto") and "@" not in k["name"]}
    hand = {k["name"]: k for k in looks if not k.get("auto")}
    out, zones = list(hand.values()), {}
    for m, turn in MIX.items():
        for i, z in enumerate(sorted(z for q, z in pairs if q == m)):
            name = f"{m}@{z}"
            tex = WORN.get(name, turn[i % len(turn)])
            if name in hand:
                hand[name]["tex"] = tex
            else:
                zones[name] = f"{m}-{tex}"
                if not any(k["name"] == zones[name] for k in out):
                    out.append({**base[m], "name": zones[name], "tex": tex, "auto": True})
    return out, zones


def main():
    p = HERE / "looks.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    pairs = [tuple(q) for q in json.loads((HERE.parent / "build/pairs.json").read_text())]
    looks, zones = assign(d["looks"], pairs)
    p.write_text('{"note": ' + json.dumps(d["note"]) + ',\n "looks": [\n' + ",\n".join("  " + json.dumps(k, ensure_ascii=False) for k in looks) + "\n],\n \"zones\": " + json.dumps(zones, indent=2) + "}\n", encoding="utf-8", newline="\n")
    print("LOOKS", len(looks), "textures used", len({k["tex"] for k in looks}))


if __name__ == "__main__":
    main()
