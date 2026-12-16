"""Konwersja zapisów LEGO Harry Potter (GOG) -> Collection (Steam): Years 1-4 i Years 5-7.

Użycie:
    python tools/convert.py saves/gog-hp1.sav --template HP1Slot0 --meta LHP1MetaData --slot 1
    python tools/convert.py saves/gog-hp2.sav --slot 0

Grę rozpoznaje po rozmiarze zapisu. Wynik w --out (domyślnie out/converted):
HP1Slot<N> i LHP1MetaData albo HP2Slot<N> i LHP2MetaData.
--template to dowolny zapis Steam tej samej gry: daje opcje i liczniki osiągnięć Steam.
Years 5-7 działa też bez --template i --meta.
Układ formatów i dowody: docs/format.md.
"""
import argparse
import datetime
import os
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

import lhpsave

POOL_SIZE = 0x50000
META_SIZE = 0x60


@dataclass(frozen=True)
class Game:
    """Układ zapisu jednej gry. Offsety względem początku struktury."""
    title: str
    slot_name: str
    meta_name: str
    header: int          # ostatnie 12 B nagłówka: float z procentem, jego hash, hash struktury
    gog_struct: int      # rozmiar danych objętych hashem
    steam_struct: int
    gog_payload: int
    steam_payload: int
    gog_pool: int
    steam_pool: int
    copy: tuple          # (początek GOG, początek Steam, długość)
    from_template: tuple  # (początek Steam, długość): pola inne niż w GOG
    coins: int           # offset Steam
    meta_counter: int | None  # offset Steam licznika w metadanych (złote klocki); None = gra wpisuje 0
    prefix: bytes = b""  # początek nagłówka przed floatem


HP1 = Game(
    title="Years 1-4", slot_name="HP1Slot", meta_name="LHP1MetaData", header=0x0C,
    gog_struct=0x5E130, steam_struct=0x5E148, gog_payload=0x5F00C, steam_payload=0x5F02C,
    gog_pool=0xE0EA, steam_pool=0xE102,
    copy=(
        (0x0000, 0x0000, 0x4),                  # wersja struktury
        (0x001C, 0x0024, 0xE090 - 0x1C),        # postęp, monety, postacie, bitfieldy
        (0xE090, 0xE0A8, 0xE0EA - 0xE090),      # reszta pól przed pulą poziomów
        (0x5E0EA, 0x5E102, 0x5E130 - 0x5E0EA),  # bieżący poziom
    ),
    from_template=(
        (0x0004, 0x20),   # opcje (Steam ma o 8 B więcej)
        (0xE098, 0x10),   # liczniki osiągnięć Steam
    ),
    coins=0x1A80, meta_counter=0x1A8A,
)
HP2 = Game(
    title="Years 5-7", slot_name="HP2Slot", meta_name="LHP2MetaData", header=0x10,
    gog_struct=0x54658, steam_struct=0x54660, gog_payload=0x54668, steam_payload=0x54690,
    gog_pool=0x4154, steam_pool=0x415C,
    copy=(
        (0x0000, 0x0000, 0x4),                    # wersja struktury
        (0x0018, 0x0020, 0x4154 - 0x18),          # postęp, monety, postacie, bitfieldy
        (0x54154, 0x5415C, 0x54658 - 0x54154),    # koniec struktury i druga sekcja (ostatnie drzwi)
    ),
    from_template=((0x0004, 0x1C),),              # opcje (Steam ma o 8 B więcej)
    coins=0x1A78, meta_counter=None, prefix=struct.pack("<I", 1),
)
GAMES = (HP1, HP2)

# Years 5-7: postacie są zapisane jako numery z listy postaci. Najpierw pole bitowe (zebrany
# żeton albo odblokowana), potem po bajcie na postać (odblokowana). Lista w Steam ma jedną
# pozycję więcej, więc postacie od numeru 273 mają w Steam numer o 1 większy.
HP2_CHARACTERS = 0x377C       # offset Steam
HP2_CHARACTER_BITS = 0x74     # rozmiar pola bitowego
HP2_GOG_CHARACTERS = 754
HP2_FIRST_SHIFTED = 273

GOG_RECORD = struct.Struct("<32s4I")     # nazwa, rozmiar z nagłówkiem, rozmiar danych, flaga, wskaźnik
STEAM_RECORD = struct.Struct("<32s4IQ")  # to samo + wyrównanie i wskaźnik 64-bit
META_ENTRY = struct.Struct("<fI6HI")     # procent, licznik, data i czas, mikrosekundy


class ConvertError(ValueError):
    pass


def fnv(data):
    """FNV-1 z seedem 0xFFFFFFFF i negacją wyniku: tak liczą obie gry."""
    h = 0xFFFFFFFF
    for byte in data:
        h = (h * 0x1000193 & 0xFFFFFFFF) ^ byte
    return h ^ 0xFFFFFFFF


def split(game, payload, platform):
    """Sprawdza rozmiar i oba hashe, zwraca (surowy float, struktura)."""
    label = f"zapis {platform.upper()}"
    struct_size, payload_size = ((game.gog_struct, game.gog_payload) if platform == "gog"
                                 else (game.steam_struct, game.steam_payload))
    if len(payload) != payload_size:
        raise ConvertError(f"{label}: payload ma {len(payload)} B zamiast {payload_size} B; "
                           f"to nie jest zapis {game.title} w znanej wersji")
    head, body = payload[:game.header], payload[game.header:game.header + struct_size]
    percent = head[-12:-8]
    if struct.pack("<2I", fnv(percent), fnv(body)) != head[-8:] or head[:-12] != game.prefix:
        raise ConvertError(f"{label}: suma kontrolna się nie zgadza, plik jest uszkodzony")
    return percent, body


def read_records(pool, fmt, label):
    """Lista (nazwa, flaga, dane) z puli stanów poziomów."""
    records, pos = [], 0
    while pos < len(pool) and pool[pos]:
        if pos + fmt.size > len(pool):
            raise ConvertError(f"{label}: ucięty nagłówek rekordu pod 0x{pos:x}")
        fields = fmt.unpack_from(pool, pos)
        name, total, size, flag = fields[:4]
        if total != size + fmt.size or pos + total > len(pool):
            raise ConvertError(f"{label}: błędny rozmiar rekordu pod 0x{pos:x}")
        records.append((name, flag, pool[pos + fmt.size:pos + total]))
        pos += total
    if any(pool[pos:]):
        raise ConvertError(f"{label}: niespodziewane dane za ostatnim rekordem (0x{pos:x})")
    return records


def build_pool(records):
    # Wskaźnik zostaje zerowy: gra ustawia go sama przy wyszukaniu rekordu.
    pool = b"".join(STEAM_RECORD.pack(name, STEAM_RECORD.size + len(data), len(data), flag, 0, 0) + data
                    for name, flag, data in records)
    if len(pool) > POOL_SIZE:
        raise ConvertError("stany poziomów nie mieszczą się w puli Steam")
    return pool.ljust(POOL_SIZE, b"\0")


def hp2_options(src):
    """Opcje Steam dla Years 5-7 z opcji GOG. Nowe pola dostają wartości domyślne z kodu gry."""
    old, new = src[0x4:0x18], bytearray(0x1C)
    new[:0x10] = old[:0x10]          # przełączniki, głośności, jasność
    new[0] = new[1] = 1              # GOG na PC zawsze wpisuje 0, Steam domyślnie 1
    new[2] |= 0x30                   # dwa przełączniki, których GOG nie ma
    new[0x14:0x18] = old[0x10:0x14]
    return bytes(new)


def read_characters(body):
    """Numery postaci z pola bitowego i z tablicy bajtów (układ Steam)."""
    bits = body[HP2_CHARACTERS:HP2_CHARACTERS + HP2_CHARACTER_BITS]
    owned = body[HP2_CHARACTERS + HP2_CHARACTER_BITS:][:900]
    return ({i for i in range(900) if bits[i >> 3] >> (i & 7) & 1}, {i: v for i, v in enumerate(owned) if v})


def renumber_characters(out):
    """Zamienia w miejscu numery postaci GOG na numery Steam."""
    bits, owned = read_characters(out)
    if max(bits | owned.keys(), default=0) >= HP2_GOG_CHARACTERS:
        raise ConvertError("zapis GOG: nieznany numer postaci")
    out[HP2_CHARACTERS:HP2_CHARACTERS + HP2_CHARACTER_BITS + 900] = bytes(HP2_CHARACTER_BITS + 900)
    for i in bits:
        i += i >= HP2_FIRST_SHIFTED
        out[HP2_CHARACTERS + (i >> 3)] |= 1 << (i & 7)
    for i, value in owned.items():
        out[HP2_CHARACTERS + HP2_CHARACTER_BITS + i + (i >= HP2_FIRST_SHIFTED)] = value


def convert(game, gog_payload, template_payload=None):
    percent, src = split(game, gog_payload, "gog")
    out = bytearray(game.steam_struct)
    for gog, steam, size in game.copy:
        out[steam:steam + size] = src[gog:gog + size]
    if game is HP2:
        renumber_characters(out)
    if template_payload is not None:
        _, template = split(game, template_payload, "steam")
        if src[:4] != template[:4]:
            raise ConvertError("różne wersje struktury zapisu")
        for start, size in game.from_template:
            out[start:start + size] = template[start:start + size]
    elif game is HP2:
        out[0x4:0x20] = hp2_options(src)
    else:
        raise ConvertError(f"{game.title}: potrzebny jest --template z istniejącym zapisem Steam")
    records = read_records(src[game.gog_pool:game.gog_pool + POOL_SIZE], GOG_RECORD, "zapis GOG")
    out[game.steam_pool:game.steam_pool + POOL_SIZE] = build_pool(records)
    head = game.prefix + percent + struct.pack("<2I", fnv(percent), fnv(out))
    return (head + out).ljust(game.steam_payload, b"\0")


def update_meta(game, meta_payload, slot, save_payload, when):
    """Wpis slotu na ekranie wyboru zapisu. Pozostałe sloty bez zmian."""
    if len(meta_payload) != META_SIZE:
        raise ConvertError(f"metadane mają {len(meta_payload)} B zamiast {META_SIZE} B")
    percent = struct.unpack_from("<f", save_payload, game.header - 12)[0]
    counter = 0 if game.meta_counter is None else save_payload[game.header + game.meta_counter]
    entry = META_ENTRY.pack(percent, counter, when.year, when.month, when.day,
                            when.hour, when.minute, when.second, when.microsecond)
    out = bytearray(meta_payload)
    out[slot * META_ENTRY.size:(slot + 1) * META_ENTRY.size] = entry
    return bytes(out)


def is_game_dir(path):
    appdata = os.environ.get("APPDATA")
    path = path.resolve()
    return bool(appdata) and Path(appdata).resolve() in (path, *path.parents)


def read_steam(path, when, default=None):
    if path is None:
        return {"payload": default, "unknown": lhpsave.new_unknown(when), "version": 1}
    data = lhpsave.read(path.read_bytes())
    if not data.get("crc_ok"):
        raise ConvertError(f"{path}: to nie jest plik Steam albo nie zgadza się CRC32")
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gog", type=Path)
    ap.add_argument("--template", type=Path, help="istniejący zapis Steam tej samej gry (wymagany dla Years 1-4)")
    ap.add_argument("--meta", type=Path, help="istniejący LHP1MetaData / LHP2MetaData (wymagany dla Years 1-4)")
    ap.add_argument("--slot", type=int, choices=range(4), default=1, help="numer slotu od 0 (domyślnie 1)")
    ap.add_argument("--out", type=Path, default=Path("out/converted"))
    args = ap.parse_args(argv)
    if is_game_dir(args.out):
        raise ConvertError("nie zapisuję do APPDATA; wskaż inny katalog i skopiuj pliki ręcznie")

    gog = lhpsave.read(args.gog.read_bytes())
    game = next((g for g in GAMES if g.gog_payload == len(gog["payload"])), None)
    if gog["kind"] != "gog" or game is None:
        raise ConvertError(f"{args.gog}: to nie jest zapis GOG z Years 1-4 ani Years 5-7")
    if game is HP1 and not (args.template and args.meta):
        raise ConvertError("Years 1-4 wymaga --template i --meta")
    if args.meta is None:
        print(f"uwaga: nowy {game.meta_name} opisuje tylko ten slot. "
              "Jeśli gra ma już inne zapisy, podaj jej plik przez --meta")

    now = datetime.datetime.now()
    template = read_steam(args.template, now)
    meta = read_steam(args.meta, now, bytes(META_SIZE))
    payload = convert(game, gog["payload"], template["payload"])
    meta_payload = update_meta(game, meta["payload"], args.slot, payload, now)

    args.out.mkdir(parents=True, exist_ok=True)
    for name, data, src in ((f"{game.slot_name}{args.slot}", payload, template),
                            (game.meta_name, meta_payload, meta)):
        (args.out / name).write_bytes(lhpsave.build_new(data, src["unknown"], src["version"]))
        print(args.out / name)
    print(f"{game.title}, postęp: {struct.unpack_from('<f', payload, game.header - 12)[0]:.2f}%, "
          f"monety: {struct.unpack_from('<I', payload, game.header + game.coins)[0]}")


if __name__ == "__main__":
    try:
        main()
    except (ConvertError, OSError) as e:
        sys.exit(f"błąd: {e}")
