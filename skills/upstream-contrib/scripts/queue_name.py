#!/usr/bin/env python3
"""Print a fresh name for a new contrib queue: a tributary, at random.

usage: queue_name.py [USED_NAME...]

USED_NAME are the names the user's existing queues already carry (the part
after " · " in titles like "Catala contrib queue · Moselle"); matching
ignores case and accents. Prints one name not among them, picked with
`secrets.choice`, or exits with status 1 when every name is taken.

Every name is a tributary: a river that flows into another river, never
into a sea, an ocean or a lake. The river it joins is kept next to it so
the list can be checked. Names that are common words, or that are also
the name of the river they join, are left out.
"""
import secrets
import sys
import unicodedata

TRIBUTARIES = {
    # Mississippi basin
    "Missouri": "Mississippi", "Ohio": "Mississippi",
    "Arkansas": "Mississippi", "Tennessee": "Ohio", "Cumberland": "Ohio",
    "Wabash": "Ohio", "Platte": "Missouri", "Yellowstone": "Missouri",
    # Columbia, Saint Lawrence
    "Willamette": "Columbia", "Kootenay": "Columbia",
    "Ottawa": "Saint Lawrence", "Saguenay": "Saint Lawrence",
    # Amazon, Paraná
    "Madeira": "Amazon", "Purus": "Amazon", "Xingu": "Amazon",
    "Tapajós": "Amazon", "Juruá": "Amazon", "Japurá": "Amazon",
    "Paraguay": "Paraná", "Iguazu": "Paraná", "Pilcomayo": "Paraguay",
    # Africa
    "Ubangi": "Congo", "Kasai": "Congo", "Benue": "Niger",
    "Atbara": "Nile", "Sobat": "White Nile",
    # Siberia, Volga, Dnieper
    "Irtysh": "Ob", "Tobol": "Irtysh", "Ishim": "Irtysh",
    "Angara": "Yenisei", "Aldan": "Lena", "Vilyuy": "Lena",
    "Oka": "Volga", "Kama": "Volga", "Vyatka": "Kama",
    "Pripyat": "Dnieper", "Desna": "Dnieper",
    # Rhône, Seine, Loire, Garonne
    "Saône": "Rhône", "Isère": "Rhône", "Durance": "Rhône",
    "Marne": "Seine", "Oise": "Seine", "Yonne": "Seine",
    "Allier": "Loire", "Vienne": "Loire", "Tarn": "Garonne",
    # Rhine, Danube, Elbe, Oder, Vistula, Po
    "Moselle": "Rhine", "Neckar": "Rhine", "Aare": "Rhine",
    "Lahn": "Rhine", "Ruhr": "Rhine",
    "Inn": "Danube", "Isar": "Danube", "Lech": "Danube",
    "Drava": "Danube", "Sava": "Danube", "Tisza": "Danube",
    "Vltava": "Elbe", "Saale": "Elbe", "Havel": "Elbe",
    "Warta": "Oder", "Narew": "Vistula",
    "Ticino": "Po", "Adda": "Po", "Tanaro": "Po",
    # Ganges, Indus, Yangtze
    "Yamuna": "Ganges", "Gandaki": "Ganges", "Kosi": "Ganges",
    "Chambal": "Yamuna", "Jhelum": "Chenab", "Chenab": "Panjnad",
    "Sutlej": "Panjnad", "Beas": "Sutlej", "Jialing": "Yangtze",
    # Murray
    "Darling": "Murray", "Murrumbidgee": "Murray",
    "Lachlan": "Murrumbidgee",
}


def key(name):
    """Case- and accent-insensitive form of a name."""
    decomposed = unicodedata.normalize("NFKD", name.strip())
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def main(argv):
    used = {key(n) for n in argv}
    fresh = [n for n in TRIBUTARIES if key(n) not in used]
    if not fresh:
        print("every tributary name is taken", file=sys.stderr)
        return 1
    print(secrets.choice(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
