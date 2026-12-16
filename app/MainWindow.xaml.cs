using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;

namespace LhpKonwerter
{
    /// <summary>Zapis pokazany jako klocek.</summary>
    public sealed class SaveItem
    {
        static readonly Brush Burgundy = Frozen(0x8E, 0x1F, 0x2F), Navy = Frozen(0x23, 0x4A, 0x86);

        public SaveFile Save { get; set; }
        public Brush Color => Save.Game == Game.Years14 ? Burgundy : Navy;
        public string Title => Save.Game.Title;
        public string Percent => Text.Percent(Save.Percent);
        public string Coins => Text.Coins(Save.Coins);
        public string Where => Save.IsOld ? Lang.T("Stara wersja gry", "Original game") : Save.Slot >= 0 ? "Collection, " + Text.Slot(Save.Slot) : "Collection";
        public string Spoken => Title + ", " + Where + ", " + Percent + ", " + Coins;

        static Brush Frozen(byte r, byte g, byte b)
        {
            var brush = new SolidColorBrush(System.Windows.Media.Color.FromRgb(r, g, b));
            brush.Freeze();
            return brush;
        }
    }

    public sealed class SlotItem
    {
        public SlotState State { get; set; }
        public bool Chosen { get; set; }
        public string Title => Text.Slot(State.Index);
        public string Detail => !State.Occupied ? Lang.T("Puste", "Empty")
            : State.Save == null ? Lang.T("Zajęte, ale nie da się odczytać tego zapisu", "In use, but this save can't be read")
            : Text.Percent(State.Save.Percent) + ", " + Text.Coins(State.Save.Coins) + ", " + State.Save.Modified.ToString(Lang.T("d.MM.yyyy HH:mm", "d MMM yyyy, HH:mm"), Lang.Culture);
        public string Spoken => Title + ", " + Detail;
    }

    public sealed class CharacterItem
    {
        public Character Character { get; set; }
        public bool Locked { get; set; }
        public bool Picked { get; set; }
        public string Label => Character.Name + (Locked ? "" : Lang.T(" (już odblokowana)", " (already unlocked)"));
    }

    static class Text
    {
        public static string Slot(int index) => Lang.T("Miejsce ", "Slot ") + (index + 1);
        public static string Percent(float value) => value.ToString("0.0", Lang.Culture) + "%";

        public static string Coins(long n)
        {
            if (!Lang.IsPolish) return n.ToString("N0", Lang.Culture) + (n == 1 ? " stud" : " studs");
            var tens = n % 100;
            var word = n == 1 ? "moneta" : n % 10 >= 2 && n % 10 <= 4 && (tens < 12 || tens > 14) ? "monety" : "monet";
            return n.ToString("N0", Lang.Culture) + " " + word;
        }
    }

    public partial class MainWindow : Window
    {
        enum Step { Pick, Edit, Slot, Done }

        readonly List<Character> characters = Character.LoadAll();
        Step step;
        SaveFile save;
        byte[] payload;                  // wybrany zapis w formacie Collection, przed zmianami
        List<CharacterItem> people = new List<CharacterItem>();
        InstallResult result;
        bool exported;

        public MainWindow()
        {
            InitializeComponent();
            Show(Step.Pick);
            SetSaves(new List<SaveFile>(), Lang.T("Szukam zapisów…", "Looking for saves…"));
        }

        // ---- Krok 1: wybór zapisu ----

        public Task FindSaves() => Run(async () =>
        {
            Show(Step.Pick);
            var found = await Task.Run(() => GameFolder.FindKnown());
            SetSaves(found, found.Count > 0
                ? Lang.T("Masz inny zapis?\nPrzeciągnij tutaj plik albo cały folder.", "Have another save?\nDrop a file or a whole folder here.")
                : Lang.T("Nie ma zapisów w typowych miejscach.\nPrzeciągnij tutaj plik albo cały folder z zapisami.", "No saves in the usual folders.\nDrop a save file or a whole folder here."));
        });

        /// <summary>Pliki albo foldery wskazane przez użytkownika. Jeden zapis otwiera od razu.</summary>
        public Task OpenPaths(string[] paths) => Run(async () =>
        {
            var found = await Task.Run(() => paths.SelectMany(p => Directory.Exists(p) ? GameFolder.Scan(p) : new List<SaveFile> { SaveFile.Load(p) }).ToList());
            if (found.Count == 0) throw new SaveException(Lang.T("W tym folderze nie ma zapisów z LEGO Harry Potter.", "There are no LEGO Harry Potter saves in this folder."));
            Show(Step.Pick);
            SetSaves(found, Lang.T("Przeciągnij tutaj inny plik albo folder.", "Drop another file or folder here."));
            if (found.Count == 1) Choose(found[0]);
        });

        void SetSaves(List<SaveFile> saves, string dropText)
        {
            SaveList.ItemsSource = saves.Select(s => new SaveItem { Save = s }).ToList();
            DropText.Text = dropText;
        }

        public void Choose(SaveFile chosen)
        {
            payload = GameFolder.ToSteam(chosen);
            save = chosen;
            Chosen.Content = new SaveItem { Save = chosen };
            CoinsCheck.IsChecked = false;
            CoinsBox.Text = chosen.Coins.ToString(Lang.Culture);
            KeepCharacters.IsChecked = true;
            AchievementsOk.IsChecked = false;
            SearchBox.Text = "";
            var hasCharacters = chosen.Game == Game.Years57;
            CharacterOptions.Visibility = hasCharacters ? Visibility.Visible : Visibility.Collapsed;
            NoCharacters.Visibility = hasCharacters ? Visibility.Collapsed : Visibility.Visible;
            var owned = hasCharacters ? SaveFormat.OwnedCharacters(payload) : new HashSet<int>();
            people = !hasCharacters ? new List<CharacterItem>() : characters
                .Select(c => new CharacterItem { Character = c, Locked = !owned.Contains(c.Id), Picked = owned.Contains(c.Id) })
                .OrderBy(c => c.Character.Name, StringComparer.Create(Lang.Culture, true)).ToList();
            CharacterList.ItemsSource = people;
            Show(Step.Edit);
            UpdateEdit();
        }

        void Save_Click(object sender, RoutedEventArgs e)
        {
            Message.Visibility = Visibility.Collapsed;
            Guard(() => Choose(((SaveItem)((Button)sender).Content).Save));
        }

        /// <summary>Teksty ustala XAML przy tworzeniu okna, więc zmiana języka otwiera okno od nowa.</summary>
        async void Language_Click(object sender, RoutedEventArgs e)
        {
            Lang.IsPolish = !Lang.IsPolish;
            var next = new MainWindow { WindowStartupLocation = WindowStartupLocation.Manual, Left = Left, Top = Top, Width = Width, Height = Height };
            next.Show();
            Close();
            await next.FindSaves();
        }

        async void Rescan_Click(object sender, RoutedEventArgs e) => await FindSaves();

        async void PickFile_Click(object sender, RoutedEventArgs e)
        {
            var dialog = new Microsoft.Win32.OpenFileDialog { Title = Lang.T("Wybierz zapis z LEGO Harry Potter", "Choose a LEGO Harry Potter save"), Filter = Lang.T("Wszystkie pliki|*.*", "All files|*.*") };
            if (dialog.ShowDialog(this) == true) await OpenPaths(new[] { dialog.FileName });
        }

        async void PickFolder_Click(object sender, RoutedEventArgs e)
        {
            var folder = FolderPicker.Pick(this, Lang.T("Wybierz folder z zapisami", "Choose the folder with your saves"));
            if (folder != null) await OpenPaths(new[] { folder });
        }

        void Window_DragOver(object sender, DragEventArgs e)
        {
            var ok = e.Data.GetDataPresent(DataFormats.FileDrop) && Root.IsEnabled;
            e.Effects = ok ? DragDropEffects.Copy : DragDropEffects.None;
            DropFrame.StrokeThickness = ok ? 5 : 2;
            e.Handled = true;
        }

        void Window_DragLeave(object sender, DragEventArgs e) => DropFrame.StrokeThickness = 2;

        async void Window_Drop(object sender, DragEventArgs e)
        {
            DropFrame.StrokeThickness = 2;
            if (Root.IsEnabled && e.Data.GetData(DataFormats.FileDrop) is string[] paths) await OpenPaths(paths);
        }

        // ---- Krok 2: zmiany ----

        long? NewCoins
        {
            get
            {
                if (CoinsCheck.IsChecked != true) return null;
                var digits = new string(CoinsBox.Text.Where(c => !char.IsWhiteSpace(c) && c != ',' && c != '.').ToArray());
                if (!long.TryParse(digits, NumberStyles.None, CultureInfo.InvariantCulture, out var n) || n > SaveFormat.MaxCoins)
                    throw new SaveException(Lang.T("Wpisz liczbę monet od 0 do 999 999 999.", "Enter a number of studs from 0 to 999,999,999."));
                return n;
            }
        }

        List<Character> Unlocked => AllCharacters.IsChecked == true ? people.Where(p => p.Locked).Select(p => p.Character).ToList()
            : SomeCharacters.IsChecked == true ? people.Where(p => p.Locked && p.Picked).Select(p => p.Character).ToList()
            : new List<Character>();

        string Changes
        {
            get
            {
                var parts = new List<string>();
                if (NewCoins is long coins) parts.Add(Text.Coins(coins));
                if (Unlocked.Count > 0) parts.Add(Lang.T("nowe postacie: ", "new characters: ") + (Unlocked.Count <= 3 ? string.Join(", ", Unlocked.Select(c => c.Name)) : Unlocked.Count.ToString()));
                return parts.Count == 0 ? Lang.T("Bez zmian w zapisie", "No changes to the save") : Lang.T("Zmiany: ", "Changes: ") + string.Join("; ", parts);
            }
        }

        void Edit_Changed(object sender, RoutedEventArgs e)
        {
            if (IsInitialized) UpdateEdit();
        }

        void Character_Click(object sender, RoutedEventArgs e) => UpdateEdit();

        void UpdateEdit()
        {
            CharacterPicker.Visibility = SomeCharacters.IsChecked == true ? Visibility.Visible : Visibility.Collapsed;
            PickedCount.Text = Lang.T("Wybrane: ", "Selected: ") + people.Count(p => p.Locked && p.Picked);
            var changes = CoinsCheck.IsChecked == true || Unlocked.Count > 0;
            EditWarning.Visibility = When(changes);
            AchievementsOk.Visibility = When(Unlocked.Count > 0);
            WarningText.Text = Unlocked.Count > 0
                ? Lang.T("Steam może od razu przyznać osiągnięcia za postacie", "Steam may grant character achievements right away") + (AllCharacters.IsChecked == true ? Lang.T(", po kilka naraz", ", several at once") : "")
                    + Lang.T(". Przycisk „Cofnij tę zmianę” ich nie zabierze.", ". The “Undo this change” button won't take them back.")
                : Lang.T("Duża liczba monet może przyznać osiągnięcie na Steamie. Przycisk „Cofnij tę zmianę” go nie zabierze.", "A large number of studs may grant a Steam achievement. The “Undo this change” button won't take it back.");
            Message.Visibility = Visibility.Collapsed;
        }

        void Search_Changed(object sender, TextChangedEventArgs e)
        {
            if (CharacterList?.ItemsSource == null) return;
            var query = SearchBox.Text.Trim();
            CollectionViewSource.GetDefaultView(CharacterList.ItemsSource).Filter = query.Length == 0 ? (Predicate<object>)null
                : o => Contains(((CharacterItem)o).Character.Name, query) || Contains(((CharacterItem)o).Character.Code, query);
        }

        static bool Contains(string text, string query) =>
            Lang.Culture.CompareInfo.IndexOf(text, query, CompareOptions.IgnoreCase | CompareOptions.IgnoreNonSpace) >= 0;

        // ---- Krok 3: miejsce ----

        SlotItem Target => ((List<SlotItem>)SlotList.ItemsSource).FirstOrDefault(s => s.Chosen);

        void LoadSlots()
        {
            var slots = GameFolder.Slots(save.Game).Select(s => new SlotItem { State = s }).ToList();
            // Zapis z gry wraca na swoje miejsce, inny trafia na pierwsze wolne. Zajętego nie wybieramy za użytkownika.
            var own = save.Slot >= 0 && string.Equals(Path.GetDirectoryName(Path.GetFullPath(save.Path)), Path.GetFullPath(GameFolder.PathOf(save.Game)), StringComparison.OrdinalIgnoreCase);
            var start = own ? slots[save.Slot] : slots.FirstOrDefault(s => !s.State.Occupied);
            if (start != null) start.Chosen = true;
            SlotList.ItemsSource = slots;
        }

        void Slot_Click(object sender, RoutedEventArgs e)
        {
            var chosen = (SlotItem)((RadioButton)sender).DataContext;
            foreach (var slot in (List<SlotItem>)SlotList.ItemsSource) slot.Chosen = slot == chosen;
            UpdateSlotButtons();
        }

        void UpdateSlotButtons()
        {
            var target = Target;
            NextButton.IsEnabled = ExportButton.IsEnabled = target != null;
            NextButton.Content = target == null ? Lang.T("Wybierz miejsce", "Choose a slot") : (target.State.Occupied ? Lang.T("Zastąp ", "Replace ") : Lang.T("Zapisz w grze: ", "Save to ")) + target.Title;
        }

        // ---- Krok 4: zapis i wynik ----

        public Task SaveToGame() => Run(async () =>
        {
            var edited = SaveFormat.Edit(save.Game, payload, NewCoins, Unlocked);
            var slot = Target.State.Index;
            result = await Task.Run(() => GameFolder.Install(save.Game, edited, slot, DateTime.Now));
            exported = false;
            Show(Step.Done);
        });

        async void Export_Click(object sender, RoutedEventArgs e)
        {
            var parent = FolderPicker.Pick(this, Lang.T("Gdzie zapisać pliki?", "Where should the files go?"));
            if (parent != null) await ExportTo(parent);
        }

        public Task ExportTo(string parent) => Run(async () =>
        {
            var edited = SaveFormat.Edit(save.Game, payload, NewCoins, Unlocked);
            var slot = Target.State.Index;
            result = await Task.Run(() => GameFolder.Export(save.Game, edited, slot, DateTime.Now, parent));
            exported = true;
            Show(Step.Done);
        });

        async void Undo_Click(object sender, RoutedEventArgs e) => await UndoLast();

        public Task UndoLast() => Run(async () =>
        {
            await Task.Run(() => GameFolder.Undo(result));
            Heading.Text = Lang.T("Zmiana cofnięta", "Change undone");
            Lead.Text = Lang.T("Zapisy w grze są takie jak przedtem.", "The game's saves are back to how they were.");
            DoneSteps.Text = "";
            UndoButton.Visibility = Visibility.Collapsed;
        });

        void OpenFolder_Click(object sender, RoutedEventArgs e) => Guard(() =>
            Process.Start("explorer.exe", "\"" + (exported ? result.Folder : result.Backup) + "\""));

        // ---- Nawigacja ----

        async void Next_Click(object sender, RoutedEventArgs e) => await Next();

        public async Task Next()
        {
            if (step == Step.Edit) Guard(() =>
            {
                _ = NewCoins;
                UpdateEdit();
                if (Unlocked.Count > 0 && AchievementsOk.IsChecked != true)
                {
                    EditPage.ScrollToEnd();
                    throw new SaveException(Lang.T("Zaznacz na dole, że rozumiesz, co stanie się z osiągnięciami, albo zostaw postacie bez zmian.", "Confirm below that you understand what happens to achievements, or leave the characters unchanged."));
                }
                Show(Step.Slot);
            });
            else if (step == Step.Slot) await SaveToGame();
            else if (step == Step.Done) await FindSaves();
        }

        void Back_Click(object sender, RoutedEventArgs e) => Show(step == Step.Slot ? Step.Edit : Step.Pick);

        void Show(Step next)
        {
            step = next;
            Message.Visibility = Visibility.Collapsed;
            PickPage.Visibility = PickButtons.Visibility = LanguageButton.Visibility = When(next == Step.Pick);
            StepButtons.Visibility = When(next != Step.Pick);
            ChosenStrip.Visibility = When(next == Step.Edit || next == Step.Slot);
            EditPage.Visibility = When(next == Step.Edit);
            SlotPage.Visibility = ExportButton.Visibility = When(next == Step.Slot);
            DonePage.Visibility = When(next == Step.Done);
            BackButton.Visibility = When(next == Step.Edit || next == Step.Slot);
            NextButton.IsEnabled = true;
            switch (next)
            {
                case Step.Pick:
                    Heading.Text = Lang.T("Wybierz zapis", "Choose a save");
                    Lead.Text = Lang.T("Przenieś postęp ze starej wersji gry do Collection na Steamie albo zmień istniejący zapis.", "Move your progress from the original game to the Collection on Steam, or edit an existing save.");
                    break;
                case Step.Edit:
                    Heading.Text = Lang.T("Chcesz coś zmienić?", "Want to change anything?");
                    Lead.Text = save.IsOld ? Lang.T("Jeśli tylko przenosisz zapis, kliknij Dalej.", "If you're only converting the save, click Next.") : Lang.T("Ustaw monety albo odblokuj postacie.", "Set your studs or unlock characters.");
                    NextButton.Content = Lang.T("Dalej", "Next");
                    break;
                case Step.Slot:
                    Heading.Text = Lang.T("Gdzie zapisać?", "Where should it go?");
                    Lead.Text = Lang.T("Wybierz miejsce z listy zapisów w grze. Gra musi być zamknięta.", "Choose a save slot in the game. The game must be closed.");
                    Summary.Text = Changes;
                    LoadSlots();
                    UpdateSlotButtons();
                    break;
                case Step.Done:
                    ShowDone();
                    break;
            }
        }

        void ShowDone()
        {
            var place = Text.Slot(result.Slot);
            Heading.Text = Lang.T("Gotowe", "Done");
            NextButton.Content = Lang.T("Wróć do zapisów", "Back to saves");
            UndoButton.Visibility = When(!exported);
            OpenFolder.Visibility = When(exported || result.Backup != null);
            OpenFolder.Content = exported ? Lang.T("Otwórz folder z zapisem", "Open save folder") : Lang.T("Otwórz folder z kopią", "Open backup folder");
            if (exported)
            {
                Lead.Text = Lang.T("Pliki są we wskazanym folderze. Zapisy w grze się nie zmieniły.", "The files are in the folder you chose. The game's saves haven't changed.");
                DoneSteps.Text = Lang.T("Żeby użyć zapisu:\n1. Zamknij grę i zrób kopię folderu ", "To use the save:\n1. Close the game and back up the folder ") + GameFolder.PathOf(result.Game)
                    + Lang.T(".\n2. Skopiuj do niego oba pliki.\n3. Włącz grę i wczytaj ", ".\n2. Copy both files into it.\n3. Start the game and load ") + place + ".";
                return;
            }
            Lead.Text = Lang.T("Zapis jest w grze: ", "The save is in the game: ") + (Lang.IsPolish ? result.Game.Title.ToLower(Lang.Culture) : result.Game.Title) + ", " + place + ".";
            DoneSteps.Text = Lang.T("1. Włącz grę na Steamie.\n2. Jeśli Steam zapyta o konflikt zapisów w chmurze, wybierz pliki z tego komputera.\n3. Wczytaj ",
                "1. Start the game on Steam.\n2. If Steam reports a cloud save conflict, choose the files on this computer.\n3. Load ") + place + "."
                + (NewCoins == null ? "" : Lang.T("\n\nW trakcie poziomu gra pokazuje tylko monety zebrane w tym poziomie. Ustawionej sumy tam nie widać.",
                    "\n\nDuring a level the game only shows studs collected in that level. You won't see your total there."))
                + (result.Backup == null ? "" : Lang.T("\n\nPoprzednie zapisy są w kopii:\n", "\n\nYour previous saves are backed up in:\n") + result.Backup);
        }

        static Visibility When(bool visible) => visible ? Visibility.Visible : Visibility.Collapsed;

        // ---- Błędy ----

        async Task Run(Func<Task> work)
        {
            Message.Visibility = Visibility.Collapsed;
            Root.IsEnabled = false;
            Cursor = Cursors.Wait;
            try { await work(); }
            catch (Exception e) when (IsExpected(e)) { ShowError(e); }
            finally
            {
                Root.IsEnabled = true;
                Cursor = null;
            }
        }

        void Guard(Action work)
        {
            try { work(); }
            catch (Exception e) when (IsExpected(e)) { ShowError(e); }
        }

        static bool IsExpected(Exception e) => e is SaveException || e is IOException || e is UnauthorizedAccessException || e is Win32Exception;

        void ShowError(Exception e)
        {
            MessageText.Text = e is SaveException ? e.Message : Lang.T("Windows nie pozwolił odczytać albo zapisać pliku: ", "Windows didn't allow the file to be read or written: ") + e.Message;
            Message.Visibility = Visibility.Visible;
        }
    }
}
