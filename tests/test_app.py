"""Zgodność programu z okienkiem (app/) z konwerterem w Pythonie. Najpierw: dotnet build app -c Release."""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import convert as c  # noqa: E402
import edit as e  # noqa: E402
import lhpsave  # noqa: E402

EXE = ROOT / "app" / "bin" / "Release" / "net472" / "LHP-Save-Converter.exe"
SAVES = ROOT / "saves"
NOW = datetime.datetime(2026, 12, 16, 20, 15, 30, 123000)


def payload(path):
    return lhpsave.read(Path(path).read_bytes())["payload"]


@unittest.skipUnless(EXE.exists() and (SAVES / "gog-hp2.sav").exists(), "brak zbudowanego programu albo zapisów w saves/")
class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        running = subprocess.run(["tasklist"], capture_output=True).stdout.lower()
        if b"harry1.exe" in running or b"harry2.exe" in running:
            raise unittest.SkipTest("gra jest włączona, a program celowo odmawia wtedy zapisu")
        cls.tmp = Path(tempfile.mkdtemp(prefix="lhp-test"))
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        appdata, cls.out = cls.tmp / "AppData", cls.tmp / "out"
        cls.out.mkdir()
        for source, target in (("gog-hp1.sav", "WB Games/LEGO® Harry Potter™/SavedGames/Slot1/GAME1.LEGO®_Harry_Potter™SaveGameData"),
                               ("gog-hp2.sav", "WB Games/LEGO Harry Potter 2/SavedGames/Slot1/GAME1.LEGOHarryPotter2SaveGameData"),
                               ("steam-HP1Slot0", "LegoHarry1-4/HP1Slot0"), ("steam-LHP1MetaData", "LegoHarry1-4/LHP1MetaData"),
                               ("steam-HP2Slot1-after-game-save-1933", "LegoHarry5-7/HP2Slot1"),
                               ("steam-LHP2MetaData-slot1-1933", "LegoHarry5-7/LHP2MetaData")):
            (appdata / target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(SAVES / source, appdata / target)
        cls.env = {**os.environ, "APPDATA": str(appdata), "LHP_KOPIE": str(cls.tmp / "kopie"), "LHP_LANG": "pl"}
        # LHP_OBRAZKI=katalog zostawia obrazki okna do obejrzenia.
        cls.screens = Path(os.environ.get("LHP_OBRAZKI") or cls.tmp / "obrazki")
        cls.screens.mkdir(parents=True, exist_ok=True)
        cls.run_script("app_screens.ps1", cls.screens)
        (cls.screens / "en").mkdir()
        cls.run_script("app_screens.ps1", cls.screens / "en", LHP_LANG="en")
        cls.result = json.loads(cls.run_script("app_core.ps1", cls.out).lstrip("\ufeff"))

    @classmethod
    def run_script(cls, name, out, **env):
        run = subprocess.run(
            ["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "tests" / name),
             "-Exe", str(EXE), "-Saves", str(SAVES), "-Out", str(out)],
            env={**cls.env, **env}, capture_output=True, encoding="utf-8", errors="replace", timeout=120)
        if run.returncode:
            raise AssertionError(run.stdout + run.stderr)
        return run.stdout

    def test_payloads_match_python_byte_for_byte(self):
        gog1, gog2 = payload(SAVES / "gog-hp1.sav"), payload(SAVES / "gog-hp2.sav")
        steam1, steam2 = payload(SAVES / "steam-HP1Slot0"), payload(SAVES / "steam-HP2Slot1-after-game-save-1933")
        table = e.load_characters()
        for name, expected in {
            "hp1-template": c.convert(c.HP1, gog1, steam1),
            "hp1-default": c.convert(c.HP1, gog1),
            "hp2-default": c.convert(c.HP2, gog2),
            "hp2-template": c.convert(c.HP2, gog2, steam2),
            "hp2-some": e.edit(steam2, 1234567, {279, 364, 750}, table),
            "hp2-all": e.edit(steam2, None, set(table), table),
            "hp2-same": steam2,
        }.items():
            with self.subTest(name):
                self.assertTrue((self.out / name).read_bytes() == expected)

    def test_years_1_4_coins_change_only_coins(self):
        before = c.split(c.HP1, payload(SAVES / "steam-HP1Slot0"), "steam")[1]
        after = c.split(c.HP1, (self.out / "hp1-coins").read_bytes(), "steam")[1]
        self.assertEqual(int.from_bytes(after[c.HP1.coins:c.HP1.coins + 4], "little"), 999)
        changed = {i for i in range(len(before)) if before[i] != after[i]}
        self.assertTrue(changed <= set(range(c.HP1.coins, c.HP1.coins + 4)))

    def test_window_goes_through_every_step(self):
        for folder in (self.screens, self.screens / "en"):
            self.assertEqual(len(list(folder.glob("[1-4]-*.png"))), 12)
        exported = next(self.screens.glob("Zapis LEGO Harry Potter *"))
        self.assertTrue(payload(exported / "HP2Slot1") == payload(SAVES / "steam-HP2Slot1-after-game-save-1933"))

    def test_finds_saves_in_typical_folders(self):
        self.assertEqual(sorted(self.result["found"]), sorted([
            "HP1Slot True -1 1535470", "HP1Slot False 0 121930", "HP2Slot True -1 506760", "HP2Slot False 1 506760"]))

    def test_bad_input_is_explained(self):
        self.assertIn("999 999 999", self.result["badCoins"])
        self.assertIn("nie jest zapisem", self.result["notSave"])
        self.assertIn("uszkodzony", self.result["damaged"])

    def test_install_makes_backup_and_undo_restores_everything(self):
        self.assertEqual(self.result["installed"], 506760)
        for key in ("backupSame", "undone", "backupsDiffer", "undoneOverwrite", "noBackup"):
            self.assertTrue(self.result[key], key)
        self.assertIn("Gra zmieniła już ten zapis", self.result["undoAfterGame"])
        self.assertEqual(self.result["firstFiles"], "HP1Slot0 LHP1MetaData")

    def test_installed_files_match_python(self):
        old = payload(SAVES / "steam-LHP2MetaData-slot1-1933")
        slot = lhpsave.read((self.out / "slot").read_bytes())
        self.assertTrue(slot["crc_ok"])
        self.assertEqual(slot["unknown"], lhpsave.new_unknown(NOW))
        meta = lhpsave.read((self.out / "meta").read_bytes())
        self.assertTrue(meta["crc_ok"])
        self.assertEqual(meta["payload"], c.update_meta(c.HP2, old, 2, slot["payload"], NOW))

    def test_missing_list_is_rebuilt_from_existing_saves(self):
        meta = payload(self.out / "rebuilt-meta")
        percent = [round(c.META_ENTRY.unpack_from(meta, i * 24)[0], 1) for i in range(4)]
        self.assertEqual(percent, [0, 7.6, 0, 7.6])


if __name__ == "__main__":
    unittest.main()
