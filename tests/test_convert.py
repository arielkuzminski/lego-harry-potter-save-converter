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


def gog_records(data, game=c.HP1):
    return c.read_records(data[game.header + game.gog_pool:][:c.POOL_SIZE], c.GOG_RECORD, "gog")


def steam_records(data, game=c.HP1):
    return c.read_records(data[game.header + game.steam_pool:][:c.POOL_SIZE], c.STEAM_RECORD, "steam")


@unittest.skipUnless((SAVES / "gog-hp1.sav").exists() and STEAM, "brak prywatnych zapisów w saves/")
class ConvertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gog = payload(SAVES / "gog-hp1.sav")
        cls.template = payload(STEAM[0])
        cls.out = c.convert(c.HP1, cls.gog, cls.template)

    def test_hashes_match_every_save_written_by_the_games(self):
        c.split(c.HP1, self.gog, "gog")
        for path in STEAM:
            with self.subTest(path.name):
                c.split(c.HP1, payload(path), "steam")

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
        percent, _ = c.split(c.HP1, self.out, "steam")
        self.assertEqual(percent, self.gog[:4])
        self.assertEqual(steam_records(self.out), gog_records(self.gog))

    def test_corrupted_input_is_rejected(self):
        bad = bytearray(self.gog)
        bad[0x2000] ^= 1
        with self.assertRaises(c.ConvertError):
            c.convert(c.HP1, bytes(bad), self.template)

    def test_meta_counter_matches_game_written_files(self):
        for path in STEAM:
            meta = payload(str(path).replace("HP1Slot0", "LHP1MetaData"))
            self.assertEqual(struct.unpack_from("<I", meta, 4)[0],
                             struct.unpack_from("<H", payload(path), c.HP1.header + c.HP1.meta_counter)[0])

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


class LayoutTest(unittest.TestCase):
    def test_field_map_covers_both_structures_exactly_once(self):
        for game, gog_options in ((c.HP1, 0x18), (c.HP2, 0x14)):
            pool = (game.gog_pool, game.steam_pool, c.POOL_SIZE)
            gog = [(g, n) for g, _, n in (*game.copy, pool)] + [(0x4, gog_options)]
            steam = [(s, n) for _, s, n in (*game.copy, pool)] + list(game.from_template)
            for regions, size in ((gog, game.gog_struct), (steam, game.steam_struct)):
                with self.subTest(game.title, size=size):
                    end = 0
                    for start, length in sorted(regions):
                        self.assertEqual(start, end)
                        end = start + length
                    self.assertEqual(end, size)


@unittest.skipUnless((SAVES / "gog-hp2.sav").exists(), "brak prywatnych zapisów w saves/")
class Years57Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gog = payload(SAVES / "gog-hp2.sav")
        cls.out = c.convert(c.HP2, cls.gog)

    def test_output_is_valid_and_keeps_all_levels(self):
        percent, body = c.split(c.HP2, self.out, "steam")
        self.assertEqual(percent, self.gog[4:8])
        records = steam_records(self.out, c.HP2)
        self.assertTrue(records)
        self.assertEqual(records, gog_records(self.gog, c.HP2))

    def test_second_section_is_moved_unchanged(self):
        body = c.split(c.HP2, self.out, "steam")[1]
        section = body[0x54160:]
        self.assertEqual(section, c.split(c.HP2, self.gog, "gog")[1][0x54158:])
        # Tak czyta ją gra: 0, wersja 1, liczba wpisów, wpisy (hash nazwy, rozmiar, dane), znacznik.
        zero, version, count = struct.unpack_from("<3I", section)
        self.assertEqual((zero, version), (0, 1))
        pos = 12
        for _ in range(count):
            pos += 8 + struct.unpack_from("<I", section, pos + 4)[0]
        self.assertEqual(struct.unpack_from("<I", section, pos)[0], 0x075BCD15)

    def test_options_match_defaults_of_the_steam_game(self):
        # Ten zapis GOG ma opcje domyślne, więc wynik ma być równy domyślnym opcjom Steam.
        expected = bytes([1, 1, 0x32, 1, 7, 7, 10, 1]) + bytes(4) + struct.pack("<f", 10) + bytes(12)
        self.assertEqual(self.out[c.HP2.header + 4:][:0x1C], expected)

    def test_layout_matches_saves_written_by_the_steam_game(self):
        paths = sorted(SAVES.glob("steam-HP2Slot0*"))
        if not paths:
            self.skipTest("brak zapisu Years 5-7 ze Steama")
        ours = c.split(c.HP2, self.out, "steam")[1]
        sizes = {name: len(data) for name, _, data in steam_records(self.out, c.HP2)}
        for path in paths:
            with self.subTest(path.name):
                data = payload(path)
                body = c.split(c.HP2, data, "steam")[1]
                self.assertEqual(body[:0x20], ours[:0x20])  # wersja i opcje
                for name, _, record in steam_records(data, c.HP2):
                    self.assertEqual(len(record), sizes.get(name, len(record)), name)
                meta = payload(str(path).replace("HP2Slot0", "LHP2MetaData"))
                self.assertEqual(meta[:4], data[4:8])
                self.assertEqual(meta[4:8], bytes(4))

    def test_characters_are_renumbered(self):
        gog = c.split(c.HP2, self.gog, "gog")[1]
        bits, owned = c.read_characters(bytes(8) + gog)  # to samo pole, w GOG o 8 B wcześniej
        new_bits, new_owned = c.read_characters(c.split(c.HP2, self.out, "steam")[1])
        shift = lambda ids: {i + (i >= 273) for i in ids}  # noqa: E731
        self.assertEqual(new_bits, shift(bits))
        self.assertEqual(set(new_owned), shift(owned))
        # Harry, Hermiona, Ron i 10 własnych postaci: numery z listy w pamięci gry ze Steama.
        self.assertLessEqual({328, 329, 624, 403, *range(365, 374)}, set(new_owned))

    def test_steam_game_unlocks_only_dlc_characters(self):
        # Te zapisy powstały z konwersji bez zmiany numerów, stąd ponowne odblokowanie 4 darmowych postaci.
        ours = set(c.read_characters(c.split(c.HP2, self.out, "steam")[1])[1])
        dlc = {314, 315, 407, 427, 453, 513, 538, 670, 680, 750}
        for path in SAVES.glob("steam-HP2Slot0-after-game-save-191*"):
            owned = set(c.read_characters(c.split(c.HP2, payload(path), "steam")[1])[1])
            stale = {327, 364, 402, 623}  # stare numery Harry'ego, Custom 01, Custom 06 i Rona
            self.assertEqual(owned - ours, dlc | stale)
            self.assertLessEqual(ours, owned)

    def test_game_keeps_corrected_save_and_adds_only_dlc(self):
        path = SAVES / "steam-HP2Slot1-after-game-save-1933"
        if not path.exists():
            self.skipTest("brak zapisu po poprawce")
        percent, body = c.split(c.HP2, payload(path), "steam")
        bits, owned = c.read_characters(body)
        our_bits, our_owned = c.read_characters(c.split(c.HP2, self.out, "steam")[1])
        dlc = {314, 315, 407, 427, 453, 513, 538, 670, 680, 750}
        self.assertEqual(percent, self.gog[4:8])
        self.assertEqual(bits, our_bits | dlc)
        self.assertEqual(set(owned), set(our_owned) | dlc)

    def test_cli_works_without_template(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            c.main([str(SAVES / "gog-hp2.sav"), "--slot", "0", "--out", tmp])
            save = lhpsave.read((Path(tmp) / "HP2Slot0").read_bytes())
            meta = lhpsave.read((Path(tmp) / "LHP2MetaData").read_bytes())
        self.assertTrue(save["crc_ok"] and meta["crc_ok"])
        self.assertEqual(save["payload"], self.out)
        self.assertEqual(meta["payload"][:4], self.gog[4:8])
        self.assertFalse(any(meta["payload"][24:]))


if __name__ == "__main__":
    unittest.main()
