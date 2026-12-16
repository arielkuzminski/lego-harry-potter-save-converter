"""Edytor zapisu LEGO Harry Potter: Years 5-7 (Collection, Steam): monety i postacie.

Użycie:
    python tools/edit.py HP2Slot0 --list
    python tools/edit.py HP2Slot0 --coins 5000000 --unlock DRACOMALFOY Dobby --meta LHP2MetaData --slot 0
    python tools/edit.py HP2Slot0 --unlock all --meta LHP2MetaData --slot 0

Tworzy NOWE pliki HP2Slot<N> i LHP2MetaData w --out (domyślnie out/edited). Niczego nie nadpisuje
i nie zapisuje do katalogów gry. Postać można podać nazwą albo numerem z --list.
Uwaga: odblokowanie postaci i duża liczba monet mogą przyznać osiągnięcia Steam.
"""
import argparse
import csv
import datetime
import struct
import sys
from pathlib import Path

import convert as c
import lhpsave

MAX_COINS = 999_999_999      # od 1 000 000 000 gra uruchamia osobną akcję (0x140038172)
PROGRESS = 0x1A80            # u16; gra przelicza go sama przy wczytaniu
PROGRESS_TOTAL = 699


def load_characters():
    """{numer: (nazwa, cena)}; postacie z ceną liczą się do postępu po 1 punkcie."""
    with open(Path(__file__).with_name("characters_5_7.csv"), encoding="utf-8", newline="") as f:
        return {int(r["numer"]): (r["nazwa"], int(r["cena"])) for r in csv.DictReader(f, delimiter=";")}


def find_characters(wanted, characters):
    if [w.lower() for w in wanted] == ["all"]:
        return set(characters)
    by_name = {name.lower(): i for i, (name, _) in characters.items()}
    found = set()
    for w in wanted:
        number = int(w) if w.isdecimal() else by_name.get(w.lower())
        if number not in characters:
            hints = [name for name, _ in characters.values() if w.lower() in name.lower()]
            raise c.ConvertError(f"nie ma postaci „{w}”" + (f"; podobne: {', '.join(hints[:8])}" if hints else ""))
        found.add(number)
    return found


def edit(payload, coins=None, unlock=(), characters=None):
    _, body = c.split(c.HP2, payload, "steam")
    out = bytearray(body)
    if coins is not None:
        if not 0 <= coins <= MAX_COINS:
            raise c.ConvertError(f"liczba monet musi być od 0 do {MAX_COINS}")
        struct.pack_into("<Q", out, c.HP2.coins, coins)
    _, owned = c.read_characters(body)
    added = set(unlock) - owned.keys()
    for i in added:
        out[c.HP2_CHARACTERS + (i >> 3)] |= 1 << (i & 7)
        out[c.HP2_CHARACTERS + c.HP2_CHARACTER_BITS + i] = 1
    percent = payload[c.HP2.header - 12:c.HP2.header - 8]
    points = sum(characters[i][1] > 0 for i in added)
    if points:
        progress = min(struct.unpack_from("<H", out, PROGRESS)[0] + points, PROGRESS_TOTAL)
        struct.pack_into("<H", out, PROGRESS, progress)
        percent = struct.pack("<f", progress * 100 / PROGRESS_TOTAL)
    head = c.HP2.prefix + percent + struct.pack("<2I", c.fnv(percent), c.fnv(out))
    return head + bytes(out) + payload[len(head) + len(out):]


def describe(payload):
    _, body = c.split(c.HP2, payload, "steam")
    bits, owned = c.read_characters(body)
    return (f"postęp: {struct.unpack_from('<f', payload, c.HP2.header - 12)[0]:.2f}%, "
            f"monety: {struct.unpack_from('<Q', body, c.HP2.coins)[0]}, "
            f"odblokowane postacie: {len(owned)}, żetony do kupienia: {len(bits - owned.keys())}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("save", type=Path, help="kopia zapisu Steam HP2Slot*")
    ap.add_argument("--list", action="store_true", help="pokaż postacie i ich stan, nic nie zapisuj")
    ap.add_argument("--coins", type=int, help="ustaw liczbę monet")
    ap.add_argument("--unlock", nargs="+", default=[], metavar="POSTAĆ", help="nazwy albo numery; all = wszystkie")
    ap.add_argument("--slot", type=int, choices=range(4), default=0, help="numer slotu od 0 (domyślnie 0)")
    ap.add_argument("--meta", type=Path, help="kopia aktualnego LHP2MetaData")
    ap.add_argument("--out", type=Path, default=Path("out/edited"))
    args = ap.parse_args(argv)

    now = datetime.datetime.now()
    save = c.read_steam(args.save, now)
    characters = load_characters()
    if args.list:
        bits, owned = c.read_characters(c.split(c.HP2, save["payload"], "steam")[1])
        for i, (name, price) in characters.items():
            state = "odblokowana" if i in owned else "żeton" if i in bits else "-"
            print(f"{i:4} {name:36} {price:>9} {state}")
        print(describe(save["payload"]))
        return
    if args.coins is None and not args.unlock:
        raise c.ConvertError("podaj --coins, --unlock albo --list")
    if c.is_game_dir(args.out):
        raise c.ConvertError("nie zapisuję do APPDATA; wskaż inny katalog i skopiuj pliki ręcznie")
    targets = [args.out / f"{c.HP2.slot_name}{args.slot}", args.out / c.HP2.meta_name]
    if existing := [str(t) for t in targets if t.exists()]:
        raise c.ConvertError(f"plik już istnieje, nie nadpisuję: {', '.join(existing)}")
    if args.meta is None:
        print("uwaga: nowy LHP2MetaData opisuje tylko ten slot. Jeśli masz inne zapisy, podaj --meta")

    meta = c.read_steam(args.meta, now, bytes(c.META_SIZE))
    payload = edit(save["payload"], args.coins, find_characters(args.unlock, characters), characters)
    meta_payload = c.update_meta(c.HP2, meta["payload"], args.slot, payload, now)
    args.out.mkdir(parents=True, exist_ok=True)
    for target, data in zip(targets, (payload, meta_payload)):
        with open(target, "xb") as f:
            f.write(lhpsave.build_new(data, lhpsave.new_unknown(now)))
        print(target)
    print("przed:", describe(save["payload"]))
    print("po:   ", describe(payload))


if __name__ == "__main__":
    try:
        main()
    except (c.ConvertError, OSError, ValueError) as e:
        sys.exit(f"błąd: {e}")
