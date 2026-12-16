"""Szukanie wewnętrznej sumy kontrolnej w zapisie Steam (ostatnie 4 B pliku).

Jednorazowy skrypt analizy. Ścieżka tylko do odczytu, wyniki trafiają do out/sumsearch.txt.
Porównuje wiele znanych funkcji skrótu/sum na kilku zakresach bajtów pliku.
Cel: 4 B 90 1d 79 22 (LE 0x22791d90), zapisany pod offsetem len-4.
"""
import hashlib
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVE = ROOT / "saves" / "steam-HP1Slot0"
OUT = ROOT / "out" / "sumsearch.txt"
M32 = 0xFFFFFFFF


def make_crc32_table(poly, refl):
    table = []
    if refl:
        r = poly  # poly już odwrócony
        for i in range(256):
            c = i
            for _ in range(8):
                c = (c >> 1) ^ r if c & 1 else c >> 1
            table.append(c)
    else:
        for i in range(256):
            c = i << 24
            for _ in range(8):
                c = ((c << 1) ^ poly) & M32 if c & 0x80000000 else (c << 1) & M32
            table.append(c)
    return table


def crc32_tab(data, table, init, xorout, refl):
    c = init
    if refl:
        for b in data:
            c = table[(c ^ b) & 0xFF] ^ (c >> 8)
    else:
        for b in data:
            c = table[((c >> 24) ^ b) & 0xFF] ^ ((c << 8) & M32)
    return c ^ xorout


def rev32(x):
    return int(f"{x:032b}"[::-1], 2)


def adler32(data):
    return zlib.adler32(data) & M32


def fletcher32(data):
    s1 = s2 = 0
    n = len(data) // 2 * 2
    for i in range(0, n, 2):
        s1 = (s1 + (data[i] | data[i + 1] << 8)) % 65535
        s2 = (s2 + s1) % 65535
    if len(data) % 2:
        s1 = (s1 + data[-1]) % 65535
        s2 = (s2 + s1) % 65535
    return (s2 << 16) | s1


def fnv1(data, prime, offset, a=False):
    h = offset
    for b in data:
        h = ((h ^ b) * prime if a else (h * prime) ^ b) & M32
    return h


def djb2(data, init=5381):
    h = init
    for b in data:
        h = (h * 33 + b) & M32
    return h


def java_hash(data):
    h = 0
    for b in data:
        h = (31 * h + b) & M32
    return h


def sdbm(data):
    h = 0
    for b in data:
        h = (b + (h << 6) + (h << 16) - h) & M32
    return h


def elf_hash(data):
    h = 0
    for b in data:
        h = ((h << 4) + b) & M32
        g = h & 0xF0000000
        if g:
            h ^= g >> 24
        h &= ~g & M32
    return h


def jenkins_oaat(data, seed=0):
    h = seed
    for b in data:
        h = (h + b) & M32
        h = (h + (h << 10)) & M32
        h ^= h >> 6
    h = (h + (h << 3)) & M32
    h ^= h >> 11
    h = (h + (h << 15)) & M32
    return h


def murmur3_32(data, seed=0):
    c1, c2 = 0xCC9E2D51, 0x1B873593
    h = seed
    n = len(data) // 4
    for i in range(n):
        k = struct.unpack_from("<I", data, i * 4)[0]
        k = (k * c1) & M32
        k = ((k << 15) | (k >> 17)) & M32
        k = (k * c2) & M32
        h ^= k
        h = ((h << 13) | (h >> 19)) & M32
        h = (h * 5 + 0xE6546B64) & M32
    tail = data[n * 4:]
    k = 0
    for j, b in enumerate(tail):
        k |= b << (8 * j)
    if tail:
        k = (k * c1) & M32
        k = ((k << 15) | (k >> 17)) & M32
        k = (k * c2) & M32
        h ^= k
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & M32
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & M32
    h ^= h >> 16
    return h


def sum_bytes(data):
    return sum(data) & M32


def sum_words16_ones(data):
    """Suma 16-bitowych słów LE z przeniesieniem (one's complement), zwrot 32-bit."""
    s = 0
    n = len(data) // 2
    for i in range(n):
        s += data[2 * i] | (data[2 * i + 1] << 8)
    if len(data) % 2:
        s += data[-1]
    return s & M32


def sum_dwords(data):
    s = 0
    for i in range(len(data) // 4):
        s += struct.unpack_from("<I", data, i * 4)[0]
    return s & M32


def xor_dwords(data):
    x = 0
    for i in range(len(data) // 4):
        x ^= struct.unpack_from("<I", data, i * 4)[0]
    return x


def hashes_truncated(data):
    out = {}
    for name in ("md5", "sha1", "sha256"):
        d = hashlib.new(name, data).digest()
        out[f"{name}[:4]"] = struct.unpack("<I", d[:4])[0]
        out[f"{name}[:4]be"] = struct.unpack(">I", d[:4])[0]
    return out


def candidates(data):
    """Zwraca słownik {nazwa: wartość 32-bit} dla jednego bufora danych."""
    res = {}
    res["adler32"] = adler32(data)
    res["fletcher32"] = fletcher32(data)
    res["sum8"] = sum_bytes(data)
    res["sum16ones"] = sum_words16_ones(data)
    res["sum32dw"] = sum_dwords(data)
    res["xor32dw"] = xor_dwords(data)
    res["~sum32dw"] = (~sum_dwords(data)) & M32
    res["djb2"] = djb2(data)
    res["djb2_0"] = djb2(data, 0)
    res["java"] = java_hash(data)
    res["sdbm"] = sdbm(data)
    res["elf"] = elf_hash(data)
    res["oaat0"] = jenkins_oaat(data, 0)
    res["oaat_seedff"] = jenkins_oaat(data, M32)
    for seed in (0, M32, 0x9747B28C, 0xDEADBEEF):
        res[f"murmur3_{seed:08x}"] = murmur3_32(data, seed)
    res["fnv1"] = fnv1(data, 0x01000193, 0x811C9DC5, False)
    res["fnv1a"] = fnv1(data, 0x01000193, 0x811C9DC5, True)
    res.update(hashes_truncated(data))
    return res


POLYS = {
    "crc32_ieee": 0x04C11DB7,
    "crc32c": 0x1EDC6F41,
    "crc32k": 0x741B8CD7,
    "crc32q": 0x814141AB,
}


def crc_variants(data):
    res = {}
    for pname, poly in POLYS.items():
        rp = rev32(poly)
        for refl in (True, False):
            tab = make_crc32_table(rp if refl else poly, refl)
            for init in (0, M32):
                for xo in (0, M32):
                    key = f"{pname}{'_r' if refl else '_n'}_i{init:x}_x{xo:x}"
                    res[key] = crc32_tab(data, tab, init, xo, refl)
    res["zlib"] = zlib.crc32(data) & M32
    return res


def main():
    file = SAVE.read_bytes()
    target = struct.unpack("<I", file[-4:])[0]
    print(f"plik {len(file)} B, cel LE={target:08x} BE={struct.unpack('>I', file[-4:])[0]:08x}")

    # zakresy: (opis, dane). Tylko końce: wszystko przed polem sumy, lub z wyzerowanym polem.
    zero_tail = file[:-4] + b"\0" * 4
    starts = {"plik[0:]": 0, "plik[0x04:]": 4, "plik[0x08:]": 8, "plik[0x10:]": 0x10, "plik[0x20:]": 0x20}
    ranges = []
    for sn, s in starts.items():
        ranges.append((f"{sn}..len-4", file[s:-4]))
        ranges.append((f"{sn}..len(zero tail)", zero_tail[s:]))
    # wariant: bez pola CRC w nagłówku (0x04..0x08) zerowanego
    hdr_zero = file[:4] + b"\0" * 4 + file[8:-4] + b"\0" * 4
    ranges.append(("plik z zerowanym CRC(0x04) i sumą", hdr_zero))

    OUT.parent.mkdir(exist_ok=True)
    hits = []
    with OUT.open("w", encoding="utf-8") as f:
        for label, data in ranges:
            table = {}
            table.update(crc_variants(data))
            table.update(candidates(data))
            for name, val in table.items():
                for vn, v in (("LE", val), ("BE", rev32(val))):
                    line = f"{label} | {name} | {vn}={v:08x}"
                    if v == target:
                        hits.append(line)
                        line = "TRAFIENIE! " + line
                    f.write(line + "\n")
                    if v == target:
                        print(line, flush=True)
            print("gotowe:", label, flush=True)
        f.write("\nTRAFIENIA: " + (str(len(hits)) if hits else "brak") + "\n")
    print("trafienia:", len(hits))


if __name__ == "__main__":
    sys.exit(main())
