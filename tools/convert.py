"""Konwersja zapisu LEGO Harry Potter: Years 1-4 (GOG, 2010) -> Collection (Steam).

Użycie:
    python tools/convert.py saves/gog-hp1.sav --template HP1Slot0 --meta LHP1MetaData --slot 1

Tworzy w katalogu --out (domyślnie out/converted) pliki HP1Slot<N> i LHP1MetaData.
--template to dowolny zapis Steam tej samej gry: daje opcje i liczniki osiągnięć Steam.
Układ obu formatów i dowody: docs/format.md.
"""
import argparse
import datetime
import os
import struct
import sys
from pathlib import Path

import lhpsave

HEADER = 0x0C              # float z procentem, hash tego floata, hash struktury
GOG_STRUCT = 0x5E130
STEAM_STRUCT = 0x5E148
GOG_PAYLOAD = 0x5F00C
STEAM_PAYLOAD = 0x5F02C
POOL_SIZE = 0x50000
GOG_POOL = 0xE0EA
STEAM_POOL = 0xE102

# (początek GOG, początek Steam, długość) względem początku struktury.
COPY = [
    (0x0000, 0x0000, 0x4),                     # wersja struktury
    (0x001C, 0x0024, 0xE090 - 0x1C),           # postęp, monety, postacie, bitfieldy
    (0xE090, 0xE0A8, GOG_POOL - 0xE090),       # reszta pól przed pulą poziomów
    (0x5E0EA, 0x5E102, GOG_STRUCT - 0x5E0EA),  # bieżący poziom
]
# Pola bez odpowiednika w GOG: zostają z szablonu Steam.
FROM_TEMPLATE = [
    (0x0004, 0x20),   # opcje (Steam ma o 8 B więcej)
    (0xE098, 0x10),   # liczniki osiągnięć Steam
]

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


def split(payload, struct_size, payload_size, label):
    """Sprawdza rozmiar i oba hashe, zwraca (surowy float, struktura)."""
    if len(payload) != payload_size:
        raise ConvertError(f"{label}: payload ma {len(payload)} B zamiast {payload_size} B; "
                           "to nie jest zapis Years 1-4 w znanej wersji")
    body = payload[HEADER:HEADER + struct_size]
    h_percent, h_body = struct.unpack_from("<2I", payload, 4)
    if fnv(payload[:4]) != h_percent or fnv(body) != h_body:
        raise ConvertError(f"{label}: suma kontrolna się nie zgadza, plik jest uszkodzony")
    return payload[:4], body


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


def convert(gog_payload, template_payload):
    percent, src = split(gog_payload, GOG_STRUCT, GOG_PAYLOAD, "zapis GOG")
    _, template = split(template_payload, STEAM_STRUCT, STEAM_PAYLOAD, "szablon Steam")
    if src[:4] != template[:4]:
        raise ConvertError("różne wersje struktury zapisu")
    out = bytearray(STEAM_STRUCT)
    for gog, steam, size in COPY:
        out[steam:steam + size] = src[gog:gog + size]
    for start, size in FROM_TEMPLATE:
        out[start:start + size] = template[start:start + size]
    records = read_records(src[GOG_POOL:GOG_POOL + POOL_SIZE], GOG_RECORD, "zapis GOG")
    out[STEAM_POOL:STEAM_POOL + POOL_SIZE] = build_pool(records)
    head = percent + struct.pack("<2I", fnv(percent), fnv(out))
    return (head + out).ljust(STEAM_PAYLOAD, b"\0")


def update_meta(meta_payload, slot, save_payload, when):
    """Wpis slotu na ekranie wyboru zapisu. Pozostałe sloty bez zmian."""
    percent = struct.unpack_from("<f", save_payload)[0]
    counter = struct.unpack_from("<H", save_payload, HEADER + 0x1A8A)[0]
    entry = META_ENTRY.pack(percent, counter, when.year, when.month, when.day,
                            when.hour, when.minute, when.second, when.microsecond)
    out = bytearray(meta_payload)
    out[slot * META_ENTRY.size:(slot + 1) * META_ENTRY.size] = entry
    return bytes(out)


def is_game_dir(path):
    appdata = os.environ.get("APPDATA")
    path = path.resolve()
    return bool(appdata) and Path(appdata).resolve() in (path, *path.parents)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gog", type=Path)
    ap.add_argument("--template", type=Path, required=True, help="istniejący zapis Steam (HP1Slot*)")
    ap.add_argument("--meta", type=Path, required=True, help="istniejący LHP1MetaData")
    ap.add_argument("--slot", type=int, choices=range(4), default=1, help="numer slotu od 0 (domyślnie 1)")
    ap.add_argument("--out", type=Path, default=Path("out/converted"))
    args = ap.parse_args(argv)
    if is_game_dir(args.out):
        raise ConvertError("nie zapisuję do APPDATA; wskaż inny katalog i skopiuj pliki ręcznie")

    gog, template, meta = (lhpsave.read(p.read_bytes()) for p in (args.gog, args.template, args.meta))
    if gog["kind"] != "gog" or not template.get("crc_ok") or not meta.get("crc_ok"):
        raise ConvertError("zły typ pliku albo niezgodny CRC32 kontenera")
    payload = convert(gog["payload"], template["payload"])
    meta_payload = update_meta(meta["payload"], args.slot, payload, datetime.datetime.now())

    args.out.mkdir(parents=True, exist_ok=True)
    for name, data, src in ((f"HP1Slot{args.slot}", payload, template), ("LHP1MetaData", meta_payload, meta)):
        (args.out / name).write_bytes(lhpsave.build_new(data, src["unknown"], src["version"]))
        print(args.out / name)
    print(f"postęp: {struct.unpack_from('<f', payload)[0]:.2f}%, "
          f"monety: {struct.unpack_from('<I', payload, HEADER + 0x1A80)[0]}")


if __name__ == "__main__":
    try:
        main()
    except (ConvertError, OSError) as e:
        sys.exit(f"błąd: {e}")
