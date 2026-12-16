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
import edit as e  # noqa: E402
import lhpsave  # noqa: E402

SAVE = ROOT / "saves" / "steam-HP2Slot1-after-game-save-1933"


class CharacterTableTest(unittest.TestCase):
    def test_table_matches_collection_in_game_memory(self):
        table = e.load_characters()
        self.assertEqual(len(table), 223)
        self.assertEqual(sum(price > 0 for _, price in table.values()), 200)
        self.assertEqual(len({name.lower() for name, _ in table.values()}), 223)

    def test_lookup_by_name_number_and_all(self):
        table = e.load_characters()
        self.assertEqual(e.find_characters(["dobby", "328"], table), {279, 328})
        self.assertEqual(e.find_characters(["all"], table), set(table))
        with self.assertRaisesRegex(c.ConvertError, "DRACOMALFOY"):
            e.find_characters(["draco"], table)


@unittest.skipUnless(SAVE.exists(), "brak prywatnych zapisów w saves/")
class EditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = lhpsave.read(SAVE.read_bytes())["payload"]
        cls.table = e.load_characters()

    def test_no_change_gives_identical_payload(self):
        self.assertEqual(e.edit(self.payload, characters=self.table), self.payload)

    def test_coins_change_only_the_coin_field(self):
        before = c.split(c.HP2, self.payload, "steam")[1]
        after = c.split(c.HP2, e.edit(self.payload, coins=1234567), "steam")[1]
        changed = {i for i in range(len(before)) if before[i] != after[i]}
        self.assertTrue(changed <= set(range(c.HP2.coins, c.HP2.coins + 8)))
        self.assertEqual(struct.unpack_from("<Q", after, c.HP2.coins)[0], 1234567)
        for bad in (-1, e.MAX_COINS + 1):
            with self.assertRaises(c.ConvertError):
                e.edit(self.payload, coins=bad)

    def test_unlock_all_keeps_rest_and_counts_paid_characters(self):
        out = e.edit(self.payload, unlock=set(self.table), characters=self.table)
        percent, body = c.split(c.HP2, out, "steam")
        bits, owned = c.read_characters(body)
        self.assertEqual(set(owned), set(self.table))
        self.assertEqual(bits, set(self.table))
        self.assertEqual(struct.unpack_from("<H", body, e.PROGRESS)[0], 53 + 200)
        self.assertAlmostEqual(struct.unpack("<f", percent)[0], 253 * 100 / 699, places=4)

    def test_cli_creates_new_files_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            args = [str(SAVE), "--coins", "5", "--unlock", "Dobby", "--out", tmp]
            e.main(args)
            save = lhpsave.read((Path(tmp) / "HP2Slot0").read_bytes())
            self.assertTrue(save["crc_ok"])
            self.assertIn(279, c.read_characters(c.split(c.HP2, save["payload"], "steam")[1])[1])
            with self.assertRaisesRegex(c.ConvertError, "już istnieje"):
                e.main(args)

    def test_cli_refuses_to_write_into_appdata(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, APPDATA=tmp):
            with self.assertRaises(c.ConvertError):
                e.main([str(SAVE), "--coins", "5", "--out", str(Path(tmp) / "LegoHarry5-7")])
            self.assertEqual(os.listdir(tmp), [])


if __name__ == "__main__":
    unittest.main()
