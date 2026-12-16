using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;

namespace LhpKonwerter
{
    /// <summary>Stan jednego z 4 miejsc na zapis w grze.</summary>
    public sealed class SlotState
    {
        public int Index;
        public bool Occupied;
        public SaveFile Save;  // null, gdy puste albo nieczytelne
    }

    /// <summary>Wynik zapisania; pozwala cofnąć zmianę.</summary>
    public sealed class InstallResult
    {
        public Game Game;
        public int Slot;
        public string Folder, Backup;  // Backup = null, gdy nie było czego kopiować
        public byte[] SlotFile, MetaFile;
    }

    /// <summary>Foldery gry: szukanie zapisów, kopia zapasowa, zapis i cofanie.</summary>
    public static class GameFolder
    {
        // Zmienne środowiskowe pozwalają testom działać na fałszywych folderach.
        static string AppData => Environment.GetEnvironmentVariable("APPDATA") ?? Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
        static string BackupRoot => Path.Combine(
            Environment.GetEnvironmentVariable("LHP_KOPIE") ?? Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),
            Lang.T("LEGO Harry Potter - kopie zapisów", "LEGO Harry Potter - save backups"));

        public static string PathOf(Game game) => Path.Combine(AppData, game.FolderName);

        /// <summary>Zapisy w typowych miejscach: gra z 2010 r. i Collection.</summary>
        public static List<SaveFile> FindKnown()
        {
            var found = Scan(Path.Combine(AppData, "WB Games"));
            foreach (var game in Game.All) found.AddRange(Scan(PathOf(game)));
            return found;
        }

        /// <summary>Wszystkie poprawne zapisy w folderze i podfolderach. Pomija to, czego nie da się odczytać.</summary>
        public static List<SaveFile> Scan(string root)
        {
            var found = new List<SaveFile>();
            var clock = Stopwatch.StartNew();
            var folders = new Queue<string>();
            if (Directory.Exists(root)) folders.Enqueue(root);
            while (folders.Count > 0 && clock.Elapsed < TimeSpan.FromSeconds(20))
            {
                try
                {
                    var folder = new DirectoryInfo(folders.Dequeue());
                    foreach (var file in folder.EnumerateFiles().Where(f => f.Length > 300000 && f.Length < 450000))
                        try { found.Add(SaveFile.Load(file.FullName)); }
                        catch (Exception e) when (e is SaveException || e is IOException || e is UnauthorizedAccessException) { }
                    foreach (var sub in folder.EnumerateDirectories())
                        if ((sub.Attributes & FileAttributes.ReparsePoint) == 0) folders.Enqueue(sub.FullName);
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
            }
            return found.OrderBy(s => s.Game == Game.Years14 ? 0 : 1).ThenBy(s => s.Path, StringComparer.OrdinalIgnoreCase).ToList();
        }

        public static List<SlotState> Slots(Game game)
        {
            return Enumerable.Range(0, 4).Select(i =>
            {
                var path = Path.Combine(PathOf(game), game.SlotName + i);
                var slot = new SlotState { Index = i, Occupied = File.Exists(path) };
                if (slot.Occupied) slot.Save = TryLoad(path, game);
                return slot;
            }).ToList();
        }

        /// <summary>Payload Collection dla wybranego zapisu, przed zmianami użytkownika.</summary>
        public static byte[] ToSteam(SaveFile save)
        {
            if (!save.IsOld) return save.Payload;
            var template = Slots(save.Game).Where(s => s.Save != null).Select(s => s.Save).OrderByDescending(s => s.Modified).FirstOrDefault();
            return SaveFormat.Convert(save, template);
        }

        public static InstallResult Install(Game game, byte[] payload, int slot, DateTime now)
        {
            CheckGameClosed(game);
            var folder = PathOf(game);
            var result = new InstallResult { Game = game, Slot = slot, Folder = folder };
            BuildFiles(result, payload, now);
            if (Directory.Exists(folder) && Directory.EnumerateFiles(folder).Any())
                result.Backup = MakeBackup(folder, game, now);
            Directory.CreateDirectory(folder);
            try
            {
                WriteChecked(SlotPath(result), result.SlotFile);
                WriteChecked(MetaPath(result), result.MetaFile);
            }
            catch
            {
                Restore(result);
                throw;
            }
            return result;
        }

        /// <summary>Zapis do nowego podfolderu wybranego przez użytkownika, bez ruszania plików gry.</summary>
        public static InstallResult Export(Game game, byte[] payload, int slot, DateTime now, string parent)
        {
            var result = new InstallResult { Game = game, Slot = slot };
            BuildFiles(result, payload, now);
            result.Folder = NewFolder(Path.Combine(parent, Lang.T("Zapis LEGO Harry Potter ", "LEGO Harry Potter save ") + now.ToString("yyyy-MM-dd HH.mm.ss")));
            WriteChecked(SlotPath(result), result.SlotFile);
            WriteChecked(MetaPath(result), result.MetaFile);
            return result;
        }

        /// <summary>Przywraca stan sprzed Install, o ile gra nie zapisała już czegoś nowego.</summary>
        public static void Undo(InstallResult result)
        {
            CheckGameClosed(result.Game);
            if (!Same(SlotPath(result), result.SlotFile) || !Same(MetaPath(result), result.MetaFile))
                throw new SaveException(Lang.T("Gra zmieniła już ten zapis, więc program go nie cofnie. Poprzednia wersja jest w folderze z kopią.", "The game has already changed this save, so the program won't undo it. The previous version is in the backup folder."));
            Restore(result);
        }

        static void Restore(InstallResult result)
        {
            foreach (var path in new[] { SlotPath(result), MetaPath(result) })
            {
                var copy = result.Backup == null ? null : Path.Combine(result.Backup, Path.GetFileName(path));
                if (copy != null && File.Exists(copy)) File.Copy(copy, path, true);
                else File.Delete(path);
            }
        }

        static void BuildFiles(InstallResult result, byte[] payload, DateTime now)
        {
            SaveFormat.Check(result.Game, payload, false);
            var meta = SaveFormat.UpdateMeta(result.Game, ReadMeta(result.Game), result.Slot, payload, now);
            result.SlotFile = SaveFormat.BuildSteamContainer(payload, now);
            result.MetaFile = SaveFormat.BuildSteamContainer(meta, now);
        }

        /// <summary>Lista zapisów gry. Brakującą albo uszkodzoną odtwarza z istniejących zapisów.</summary>
        static byte[] ReadMeta(Game game)
        {
            var path = Path.Combine(PathOf(game), game.MetaName);
            if (File.Exists(path))
                try { return SaveFormat.ReadSteamContainer(File.ReadAllBytes(path)); }
                catch (SaveException) { }
            byte[] meta = null;
            foreach (var slot in Slots(game).Where(s => s.Save != null))
                meta = SaveFormat.UpdateMeta(game, meta, slot.Index, slot.Save.Payload, slot.Save.Modified);
            return meta;
        }

        static string MakeBackup(string folder, Game game, DateTime now)
        {
            var target = NewFolder(Path.Combine(BackupRoot, game.Title + " " + now.ToString("yyyy-MM-dd HH.mm.ss")));
            foreach (var file in Directory.GetFiles(folder))
            {
                var copy = Path.Combine(target, Path.GetFileName(file));
                File.Copy(file, copy);
                if (!Same(copy, File.ReadAllBytes(file))) throw new SaveException(Lang.T("Nie udało się zrobić kopii zapasowej. Pliki gry są bez zmian.", "Couldn't make a backup. The game's files haven't been changed."));
            }
            return target;
        }

        static string NewFolder(string path)
        {
            var target = path;
            for (var i = 2; Directory.Exists(target); i++) target = path + " (" + i + ")";
            Directory.CreateDirectory(target);
            return target;
        }

        static void WriteChecked(string path, byte[] data)
        {
            File.WriteAllBytes(path, data);
            if (!Same(path, data)) throw new SaveException(Lang.T("Nie udało się poprawnie zapisać pliku. Poprzedni stan został przywrócony.", "Couldn't write the file correctly. The previous state has been restored."));
        }

        static void CheckGameClosed(Game game)
        {
            var running = Process.GetProcessesByName(game.ProcessName);
            foreach (var p in running) p.Dispose();
            if (running.Length > 0) throw new SaveException(Lang.T("Gra jest włączona. Zamknij ją i spróbuj jeszcze raz.", "The game is running. Close it and try again."));
        }

        static SaveFile TryLoad(string path, Game game)
        {
            try
            {
                var save = SaveFile.Load(path);
                return save.Game == game && !save.IsOld ? save : null;
            }
            catch (Exception e) when (e is SaveException || e is IOException || e is UnauthorizedAccessException) { return null; }
        }

        static bool Same(string path, byte[] data) => File.Exists(path) && File.ReadAllBytes(path).SequenceEqual(data);
        static string SlotPath(InstallResult r) => Path.Combine(r.Folder, r.Game.SlotName + r.Slot);
        static string MetaPath(InstallResult r) => Path.Combine(r.Folder, r.Game.MetaName);
    }
}
