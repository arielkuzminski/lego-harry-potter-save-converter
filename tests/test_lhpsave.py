import datetime
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lhpsave  # noqa: E402

SAVES = ROOT / "saves"


@unittest.skipUnless((SAVES / "steam-HP1Slot0").exists(), "brak prywatnych zapisów w saves/")
class ContainerTest(unittest.TestCase):
    def test_steam_crc_and_round_trip(self):
        for name in ("steam-HP1Slot0", "steam-LHP1MetaData"):
            data = (SAVES / name).read_bytes()
            s = lhpsave.read(data)
            self.assertTrue(s["crc_ok"], name)
            self.assertEqual(lhpsave.build_new(s["payload"], s["unknown"], s["version"]), data)

    def test_header_timestamp_matches_game_written_files(self):
        for path in SAVES.glob("steam-LHP1MetaData*"):
            s = lhpsave.read(path.read_bytes())
            *date, micro = struct.unpack_from("<6HI", s["payload"], 8)
            expected = lhpsave.new_unknown(datetime.datetime(*date, micro))
            self.assertEqual(s["unknown"][8:], expected[8:], path.name)
            self.assertEqual(s["unknown"][0], 0)

    def test_gog_payload_size(self):
        self.assertEqual(len(lhpsave.read((SAVES / "gog-hp1.sav").read_bytes())["payload"]), 389132)


if __name__ == "__main__":
    unittest.main()
