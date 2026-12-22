"""What every sign says and how it was made. Plain data, read by the painter (sign_art.py) and by the builder (signs.py).

1896 makes: carved (letters cut in planks and gilded), mural (lime-wash lettering on the wall), enamel (fired iron plate).
           fascia, stack and cloth (painted for a house front, see FACADES).
2026 makes: painted (brush and enamel by hand, the most common), tarp (printed trapal), light (acrylic light box), station (LRT wayfinding),
            visor, flank and strip (jeepney). Only tarp, light and station come from a computer, and few shops can pay for them.
"""


def s(text, make, font, back, ink, line, sub="", icon="", lay="", lines=()):
    """lay: how a hand-painted board is arranged. solo (one word), under (word and a second line), list (equal lines),
    sides (a store name between two sponsor panels), arrow."""
    return {"text": text, "make": make, "font": font, "back": back, "ink": ink, "line": line, "sub": sub, "icon": icon, "lay": lay, "lines": list(lines), "top": ""}


# None is a shop without a board. Many small businesses have none: everybody on the street knows them, or a card on the shutter is enough.
SIGNS = {
    "SE_Hardware": [s("HARDWARE", "painted", "SpicyRice", "C8372D", "FFD23F", "2A1716", lay="solo"), None, s("PAKO", "painted", "LondrinaSolid", "F6C945", "26303E", "26303E", lay="list", lines=("PAKO", "TUBO", "PINTURA", "YERO", "ALAMBRE", "SEMENTO")), None, s("UKAY-UKAY", "tarp", "Ranchers", "D9417E", "FFE15A", "3B1030")],
    "SE_Condo": [None, s("Labada", "light", "OleoSwash", "3AA7C9", "FFFFFF", "12466B", icon="shirt"), s("ALING NENA STORE", "painted", "LondrinaSolid", "F4EBD6", "B3261E", "2464A8", lay="sides")],
    "MidW_Bank": [s("BANGKO DE LAS ISLAS", "carved", "AbrilFatface", "1F3350", "E9B84E", "0D1725"), None],
    "MidB_Core": [s("BOTIKA", "light", "Righteous", "2C9A66", "FFFFFF", "0F4A31", icon="cross"), None, s("Salon ni Ligaya", "painted", "OleoSwash", "F7D3E0", "C22B72", "FFFFFF", lay="solo"), None, s("PISONET", "tarp", "Anton", "14275C", "FFE14A", "0A1230")],
    "MidS_Lotto": [s("LOTTO", "light", "Chango", "1F58A8", "FFD63E", "B3261E", icon="balls"), None],
    "MidS_Pawnshop": [s("SANGLAAN", "painted", "SpicyRice", "1D6B47", "F4C74C", "0A2B1C", "MABABA ANG TUBO", lay="under"), None],
    "ForkB_Tip": [None, s("Halo-Halo", "painted", "OleoSwash", "7FD3DA", "E0407F", "FFFFFF", icon="ice", lay="solo")],
    "ForkB_KarinderyaE": [s("TAPSILOG", "painted", "Kavoon", "FFCF4A", "C4302B", "FFFFFF", lay="list", lines=("TAPSILOG", "LONGSILOG", "TOSILOG", "BANGSILOG")), None, None],
    "ForkB_Vulcanizing": [s("VULCANIZING", "painted", "LondrinaSolid", "F7F1DF", "C4302B", "26303E", icon="tire", lay="solo"), None],
    "E_Tower": [None, s("GUPIT", "painted", "Bevan", "F3EBDA", "B52B2B", "25406E", icon="scissors", lay="arrow")],
    "E_UnderpassOuter": [None, s("CELLPHONE", "tarp", "RacingSans", "F07E26", "FFFFFF", "43210B", "AYOS  BILI  PALIT", "phone"), None, s("BIGASAN", "painted", "SpicyRice", "2F8A50", "FFFFFF", "0F3820", lay="solo"), None],
    "E_Rowhouse": [s("Panaderya", "painted", "OleoSwash", "F3C35B", "7A3A1C", "FFF3D2", lay="solo"), None],
    "E_SiteWall": [None, s("AYOS SAPATOS", "painted", "LondrinaSolid", "2B5A8C", "FFFFFF", "0F2A45", lay="list", lines=("AYOS", "SAPATOS", "PAYONG"))],
    "E_StairWall": [None],
    "NB_StairHouse": [None, s("Kapihan", "painted", "OleoSwash", "5B3524", "F6E3BD", "24130B", icon="cup", lay="solo")],
    "NB_Station": [s("Estasyon", "station", "BarlowBold", "1E4F8F", "FFFFFF", "F2B72E", "", "train"), None, s("LABASAN", "station", "BarlowBold", "F2B72E", "1D2430", "1E4F8F", "", "arrow")],
    "NB_Turnstile": [s("PASUKAN", "station", "BarlowBold", "1E4F8F", "FFFFFF", "F2B72E", "", "arrow"), None],
    "N_YardEast": [None, s("MACHINE SHOP", "painted", "LondrinaSolid", "D9D3C4", "26303E", "B3261E", "TORNO  HINANG", lay="under")],
    "N_Terminal": [s("TERMINAL", "station", "BarlowBold", "2C7A4B", "FFFFFF", "F2B72E", "", "jeep"), None],
    "CC_Main": [None, s("MANG TOMAS STORE", "painted", "LondrinaSolid", "F4EBD6", "1F4E8C", "B3261E", lay="sides"), None, None],
    "CC_Strip": [None],
}
SPARE = [None]
CARDS = [  # marker on cardboard, or one line of house paint. Taped to a shutter or a wall.
    s("BAWAL UMIHI DITO", "card", "PermanentMarker", "C9A878", "2A2326", "2A2326", lines=("BAWAL", "UMIHI DITO")),
    s("PAUPAHAN", "card", "PermanentMarker", "F2EDE0", "B3261E", "B3261E", lines=("PAUPAHAN", "TANONG SA LOOB")),
    s("LOAD NA DITO", "card", "PermanentMarker", "F2EDE0", "1F4E8C", "1F4E8C", lines=("LOAD NA", "DITO")),
    s("YELO", "card", "PermanentMarker", "C9A878", "1F4E8C", "1F4E8C", lines=("MAY YELO", "P5")),
    s("BUKAS ANG UTANG", "card", "PermanentMarker", "C9A878", "2A2326", "2A2326", lines=("BAWAL UTANG", "NGAYON", "BUKAS PWEDE")),
    s("SARADO", "card", "PermanentMarker", "F2EDE0", "2A2326", "2A2326", lines=("SARADO", "LINGGO")),
]
POSTS = [  # paper on the posts: photocopies and marker, glued in layers. Every one is an original text without a real name or number.
    s("ROOM FOR RENT", "card", "ArchivoBlack", "F5F2E8", "1C1C22", "B3261E"),
    s("LIPAT BAHAY", "card", "Anton", "F2D24A", "1C1C22", "B3261E"),
    s("TUBERO", "card", "ArchivoBlack", "F5F2E8", "1F4E8C", "B3261E"),
    s("TUTOR", "card", "Arimo", "F3B7C6", "1C1C22", "1F4E8C"),
    s("SIPSIP POZO NEGRO", "card", "Anton", "9FD19A", "1C1C22", "B3261E"),
    s("PALIGSAHAN SA BASKETBOL", "card", "Anton", "1F3F86", "FFD23F", "D9281E"),
    s("NAWAWALANG ASO", "card", "ArchivoBlack", "F5F2E8", "B3261E", "1C1C22"),
]
TRADES = {  # the old side: few names. Most houses have no sign at all.
    "W_Botica": s("BOTICA", "enamel", "AbrilFatface", "E4DCC6", "2B4A3A", "2B4A3A"),
    "MidA_Core": s("CAFE", "carved", "AbrilFatface", "5E3430", "CDA75E", "26130F"),
    "SW_Almacen": s("ABACA TABACO AZUCAR COPRA", "mural", "Bevan", "DCCFAE", "7C3F31", "7C3F31"),
    "ForkA_Tip": s("LIBROS", "carved", "IMFell", "5B4030", "D9C39A", "25170E", lines=("LIBROS", "PAPEL", "TINTA")),
}
# Shops known by the thing that hangs over the door, for customers who could not read Spanish. A 1903 account of the Escolta names a huge wooden hat.
FACADES = {  # long lettering along a balcony, a stacked board, a painted cloth: the three kinds the photographs of the Escolta show
    "W_Casa2": s("GRAN SOMBRERERIA", "fascia", "OldStandard", "EADFC2", "3A2A22", "7C3F31"),
    "W_Casa3": s("RELOJERIA Y PLATERIA", "fascia", "Bevan", "2F3B34", "E2CB92", "E2CB92"),
    "MidW_Sastreria": s("SASTRERIA", "fascia", "OldStandard", "5A2E28", "E8D6A8", "E8D6A8"),
    "W_Casa1": s("FONDA", "stack", "Bevan", "E6DABB", "2B4A5C", "2B4A5C"),
    "W_EsteroHouse": s("HELADOS", "cloth", "Sancreek", "EFE6CF", "A23A2B", "2B4A5C", lines=("HELADOS", "Y REFRESCOS")),
}
FIGURES = {"W_Casa3": "watch", "MidW_Sastreria": "scissors", "W_Botica": "mortar", "W_Casa2": "hat"}
ONES = {
    "karinderya": s("Karinderya", "painted", "OleoSwash", "1F5C86", "FFC93C", "0D2A3F", icon="bowl", lay="solo"),
    "ticket": s("TIKET", "station", "BarlowBold", "1E4F8F", "FFFFFF", "F2B72E", "", "train"),
    "tren": s("TREN", "station", "BarlowBold", "1E4F8F", "FFFFFF", "F2B72E", "", "train"),
    "visor": s("ANAK QUIAPO", "visor", "SpicyRice", "17603F", "FF8A2A", "FFFFFF", "", "star"),
    "route": s("QUIAPO  ILALIM  ESPAÑA  RECTO", "strip", "LondrinaSolid", "F7CE3C", "B3241D", "1C1C22"),
    "hood": s("Biyaheng Langit", "strip", "OleoSwash", "1F58A8", "FFFFFF", "0C2748"),
    "flank": s("REYNA ng QUIAPO", "flank", "SpicyRice", "B8302A", "FFD23F", "2A0D0B", "GOD BLESS OUR TRIP", "horse"),
    "flank2": s("REYNA ng QUIAPO (kaliwa)", "flank", "SpicyRice", "B8302A", "FFD23F", "2A0D0B", "GOD BLESS OUR TRIP", "horse"),
    "presyo": s("PRESYO NG FISHBALL", "card", "PermanentMarker", "F6EFD9", "B3261E", "B3261E", lines=("FISHBALL  2", "KIKIAM  5", "KWEK-KWEK 15")),
    "lote": s("LOT FOR SALE", "tarp", "Anton", "F4F0E2", "C8281F", "1F4E8C"),
    "basura": s("BAWAL MAGTAPON NG BASURA", "painted", "LondrinaSolid", "E9E2CE", "B3261E", "26242A", lay="list"),
    "permiso": s("BUILDING PERMIT", "painted", "LondrinaSolid", "F7F3E6", "1F4E8C", "26242A", lay="list"),
    "tram": s("TRANVIAS DE FILIPINAS", "coach", "OldStandard", "7A3A2C", "E3BE68", "2B120C"),
    "stall": s("FLORES", "carved", "IMFell", "6A3A34", "DCC8A0", "2B1512"),
    "kariton": s("FISHBALL", "painted", "LondrinaSolid", "F6C945", "C8281F", "26242A"),
    "diyaryo": s("DYARYO", "painted", "LondrinaSolid", "1F4E8C", "FFE08A", "0D2440", lay="solo"),
}


def every():
    for house in SIGNS.values():
        yield from (q for q in house if q)
    yield from CARDS
    yield from POSTS
    yield from TRADES.values()
    yield from FACADES.values()
    yield from ONES.values()
