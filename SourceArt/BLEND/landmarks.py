"""Large shapes that belong to this map only: towers, bridges, big trees, a station roof.

Shape and size only. Solid things that a player can touch go in layout.json as well, or they have no collision.
"""


def add(G):
    """G is build_greybox: use G.prism, G.lathe, G.hip_roof, G.tree, G.palm and G.Frame. Example: G.tree(-20, 14, 10, 3.4, seed=1)"""
