import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import convert as c  # noqa: E402
import lhpsave  # noqa: E402

SAVES = ROOT / "saves"
STEAM = sorted(SAVES.glob("steam-HP1Slot0*"))


def payload(path):
    return lhpsave.read(Path(path).read_bytes())["payload"]


def gog_records(data):
    return c.read_records(data[c.HEADER + c.GOG_POOL:][:c.POOL_SIZE], c.GOG_RECORD, "gog")


def steam_records(data):
    return c.read_records(data[c.HEADER + c.STEAM_POOL:][:c.POOL_SIZE], c.STEAM_RECORD, "steam")


@unittest.skipUnless((SAVES / "gog-hp1.sav").exists() and STEAM, "brak prywatnych zapisów w saves/")
class ConvertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gog = payload(SAVES / "gog-hp1.sav")
        cls.template = payload(STEAM[0])
        cls.out = c.convert(cls.gog, cls.template)

    def test_hashes_match_every_save_written_by_the_games(self):
        c.split(self.gog, c.GOG_STRUCT, c.GOG_PAYLOAD, "gog")
        for path in STEAM:
            with self.subTest(path.name):
                c.split(payload(path), c.STEAM_STRUCT, c.STEAM_PAYLOAD, "steam")

    def test_level_records_have_same_size_in_both_games(self):
        gog = {name: data for name, _, data in gog_records(self.gog)}
        shared = set()
        for path in STEAM:
            for name, _, data in steam_records(payload(path)):
                if name in gog:
                    shared.add(name)
                    self.assertEqual(len(gog[name]), len(data), name)
        self.assertTrue(shared)

    def test_output_is_valid_and_keeps_all_levels(self):
        percent, _ = c.split(self.out, c.STEAM_STRUCT, c.STEAM_PAYLOAD, "wynik")
        self.assertEqual(percent, self.gog[:4])
        self.assertEqual(steam_records(self.out), gog_records(self.gog))

    def test_field_map_covers_both_structures_exactly_once(self):
        pool = (c.GOG_POOL, c.STEAM_POOL, c.POOL_SIZE)
        gog = [(g, n) for g, _, n in c.COPY + [pool]] + [(0x4, 0x18)]  # opcji GOG nie przenosimy
        steam = [(s, n) for _, s, n in c.COPY + [pool]] + c.FROM_TEMPLATE
        for regions, size in ((gog, c.GOG_STRUCT), (steam, c.STEAM_STRUCT)):
            end = 0
            for start, length in sorted(regions):
                self.assertEqual(start, end)
                end = start + length
            self.assertEqual(end, size)

    def test_corrupted_input_is_rejected(self):
        bad = bytearray(self.gog)
        bad[0x2000] ^= 1
        with self.assertRaises(c.ConvertError):
            c.convert(bytes(bad), self.template)

    def test_meta_counter_matches_game_written_files(self):
        for path in STEAM:
            meta = payload(str(path).replace("HP1Slot0", "LHP1MetaData"))
            self.assertEqual(struct.unpack_from("<I", meta, 4)[0],
                             struct.unpack_from("<H", payload(path), c.HEADER + 0x1A8A)[0])

    def run_cli(self, out):
        with contextlib.redirect_stdout(io.StringIO()):
            c.main([str(SAVES / "gog-hp1.sav"), "--template", str(STEAM[0]),
                    "--meta", str(SAVES / "steam-LHP1MetaData"), "--slot", "1", "--out", str(out)])

    def test_cli_writes_slot_and_keeps_other_meta_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_cli(tmp)
            save = lhpsave.read((Path(tmp) / "HP1Slot1").read_bytes())
            meta = lhpsave.read((Path(tmp) / "LHP1MetaData").read_bytes())
        self.assertTrue(save["crc_ok"] and meta["crc_ok"])
        old = payload(SAVES / "steam-LHP1MetaData")
        self.assertEqual(meta["payload"][:24], old[:24])
        self.assertEqual(meta["payload"][48:], old[48:])
        self.assertEqual(meta["payload"][24:28], self.gog[:4])

    def test_cli_refuses_to_write_into_appdata(self):
        # Fałszywe APPDATA: prawdziwych katalogów gry test nie dotyka.
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, APPDATA=tmp):
            target = Path(tmp) / "LegoHarry1-4"
            with self.assertRaises(c.ConvertError):
                self.run_cli(target)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
