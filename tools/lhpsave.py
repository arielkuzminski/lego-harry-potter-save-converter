"""Odczyt i składanie kontenerów zapisu LEGO Harry Potter 1-4 i 5-7 (GOG i Steam Collection).

Użycie: python tools/lhpsave.py PLIK [PLIK...]
"""
import struct
import sys
import zlib

NEW_HEADER = 0x20


def read_old(data):
    """Zapis z 2010 r.: nagłówek HMGR, jego rozmiar pod 0x08, dalej payload."""
    magic, version, header_size = struct.unpack_from("<4sII", data)
    if magic != b"HMGR":
        raise ValueError("brak sygnatury HMGR")
    return {"kind": "gog", "version": version, "payload": data[header_size:]}


def read_new(data):
    """Zapis z Collection: wersja, CRC32 payloadu, rozmiar x2, 16 B opisanych w new_unknown."""
    version, crc, size_a, size_b = struct.unpack_from("<4I", data)
    payload = data[NEW_HEADER:]
    if size_a != len(payload) or size_b != len(payload):
        raise ValueError("rozmiar w nagłówku nie zgadza się z plikiem")
    return {"kind": "steam", "version": version, "unknown": data[0x10:NEW_HEADER],
            "crc": crc, "crc_ok": zlib.crc32(payload) == crc, "payload": payload}


def new_unknown(when):
    """Pole 0x10..0x1F: flaga zaciemnienia (0 = brak), wyrównanie, spakowana data i czas."""
    stamp = 0
    for value, bits in ((when.year, 0), (when.month, 4), (when.day, 5), (when.hour, 5),
                        (when.minute, 6), (when.second, 6), (when.microsecond // 1000, 10)):
        stamp = stamp << bits | value
    return struct.pack("<2Q", 0, stamp)


def build_new(payload, unknown, version=1):
    """Składa plik Collection. Hashe wewnątrz payloadu liczy convert.py."""
    if len(unknown) != 16:
        raise ValueError("pole unknown musi mieć 16 bajtów")
    return struct.pack("<4I", version, zlib.crc32(payload), len(payload), len(payload)) + unknown + payload


def read(data):
    return read_old(data) if data[:4] == b"HMGR" else read_new(data)


def main(paths):
    for path in paths:
        with open(path, "rb") as f:
            s = read(f.read())
        p = s["payload"]
        print(f"{path}: {s['kind']}, payload {len(p)} B, crc_ok={s.get('crc_ok', 'n/d')}, "
              f"float0={struct.unpack_from('<f', p)[0]:.3f}, ostatnie 4 B={p[-4:].hex()}")


if __name__ == "__main__":
    main(sys.argv[1:])
