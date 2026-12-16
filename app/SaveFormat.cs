using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace LhpKonwerter
{
    /// <summary>Błąd z komunikatem dla użytkownika.</summary>
    public sealed class SaveException : Exception
    {
        public SaveException(string message) : base(message) { }
    }

    /// <summary>Układ zapisu jednej gry. Odpowiednik klasy Game z tools/convert.py; dowody w docs/format.md.</summary>
    public sealed class Game
    {
        public string Years, SlotName, MetaName, FolderName, ProcessName;
        public int Header, GogStruct, SteamStruct, GogPayload, SteamPayload, GogPool, SteamPool;
        public int[][] Copy;          // { początek GOG, początek Steam, długość }
        public int[][] FromTemplate;  // { początek Steam, długość }
        public int Coins;             // offset Steam; w GOG o 8 B wcześniej
        public int MetaCounter = -1;
        public byte[] Prefix = new byte[0];

        public string Title => Lang.T("Lata ", "Years ") + Years;

        public static readonly Game Years14 = new Game
        {
            Years = "1–4", SlotName = "HP1Slot", MetaName = "LHP1MetaData", FolderName = "LegoHarry1-4", ProcessName = "harry1",
            Header = 0x0C, GogStruct = 0x5E130, SteamStruct = 0x5E148, GogPayload = 0x5F00C, SteamPayload = 0x5F02C,
            GogPool = 0xE0EA, SteamPool = 0xE102,
            Copy = new[]
            {
                new[] { 0x0000, 0x0000, 0x4 }, new[] { 0x001C, 0x0024, 0xE090 - 0x1C },
                new[] { 0xE090, 0xE0A8, 0xE0EA - 0xE090 }, new[] { 0x5E0EA, 0x5E102, 0x5E130 - 0x5E0EA },
            },
            FromTemplate = new[] { new[] { 0x0004, 0x20 }, new[] { 0xE098, 0x10 } },
            Coins = 0x1A80, MetaCounter = 0x1A8A,
        };

        public static readonly Game Years57 = new Game
        {
            Years = "5–7", SlotName = "HP2Slot", MetaName = "LHP2MetaData", FolderName = "LegoHarry5-7", ProcessName = "harry2",
            Header = 0x10, GogStruct = 0x54658, SteamStruct = 0x54660, GogPayload = 0x54668, SteamPayload = 0x54690,
            GogPool = 0x4154, SteamPool = 0x415C,
            Copy = new[]
            {
                new[] { 0x0000, 0x0000, 0x4 }, new[] { 0x0018, 0x0020, 0x4154 - 0x18 },
                new[] { 0x54154, 0x5415C, 0x54658 - 0x54154 },
            },
            FromTemplate = new[] { new[] { 0x0004, 0x1C } },
            Coins = 0x1A78, Prefix = new byte[] { 1, 0, 0, 0 },
        };

        public static readonly Game[] All = { Years14, Years57 };
    }

    /// <summary>Odczytany i sprawdzony zapis: z wersji z 2010 r. (HMGR) albo z Collection.</summary>
    public sealed class SaveFile
    {
        public string Path;
        public Game Game;
        public bool IsOld;
        public byte[] Payload;
        public DateTime Modified;

        public float Percent => BitConverter.ToSingle(Payload, Game.Header - 12);
        public long Coins => BitConverter.ToUInt32(Payload, Game.Header + Game.Coins - (IsOld ? 8 : 0));

        /// <summary>Miejsce od 0 według nazwy pliku z Collection albo -1.</summary>
        public int Slot
        {
            get
            {
                var name = System.IO.Path.GetFileName(Path) ?? "";
                if (IsOld || name.Length != Game.SlotName.Length + 1 || !name.StartsWith(Game.SlotName, StringComparison.OrdinalIgnoreCase)) return -1;
                var slot = name[name.Length - 1] - '0';
                return slot >= 0 && slot <= 3 ? slot : -1;
            }
        }

        public static SaveFile Load(string path)
        {
            var info = new FileInfo(path);
            if (info.Length < 0x20 || info.Length > 4 << 20)
                throw new SaveException(Lang.T("Ten plik nie jest zapisem z LEGO Harry Potter.", "This file is not a LEGO Harry Potter save."));
            var data = File.ReadAllBytes(path);
            var save = new SaveFile { Path = path, Modified = info.LastWriteTime, IsOld = Encoding.ASCII.GetString(data, 0, 4) == "HMGR" };
            save.Payload = save.IsOld ? SaveFormat.ReadOldContainer(data) : SaveFormat.ReadSteamContainer(data);
            save.Game = Game.All.FirstOrDefault(g => save.Payload.Length == (save.IsOld ? g.GogPayload : g.SteamPayload))
                ?? throw new SaveException(Lang.T("Ten plik nie jest zapisem z LEGO Harry Potter: lata 1–4 ani 5–7.", "This file is not a save from LEGO Harry Potter: Years 1–4 or Years 5–7."));
            SaveFormat.Check(save.Game, save.Payload, save.IsOld);
            return save;
        }
    }

    /// <summary>Port tools/convert.py, tools/edit.py i tools/lhpsave.py. Zgodność bajt w bajt sprawdza tests/test_app.py.</summary>
    public static class SaveFormat
    {
        const int PoolSize = 0x50000, MetaSize = 0x60, MetaEntry = 24;
        const int Characters = 0x377C, CharacterBits = 0x74, CharacterCount = 900, GogCharacters = 754, FirstShifted = 273;
        const int Progress = 0x1A80, ProgressTotal = 699;
        public const long MaxCoins = 999999999;

        public static byte[] ReadOldContainer(byte[] data)
        {
            var header = BitConverter.ToUInt32(data, 8);
            if (header > data.Length) throw Damaged();
            return Slice(data, (int)header, data.Length - (int)header);
        }

        public static byte[] ReadSteamContainer(byte[] data)
        {
            if (data.Length < 0x20) throw Damaged();
            var payload = Slice(data, 0x20, data.Length - 0x20);
            if (BitConverter.ToUInt32(data, 0) != 1 || BitConverter.ToUInt32(data, 8) != payload.Length || BitConverter.ToUInt32(data, 12) != payload.Length)
                throw new SaveException(Lang.T("Ten plik nie jest zapisem z LEGO Harry Potter.", "This file is not a LEGO Harry Potter save."));
            // Flaga to tylko bajt 0x10; w 7 bajtach wyrównania gra zostawia resztki pamięci.
            if (data[0x10] != 0)
                throw new SaveException(Lang.T("Ten zapis jest zaszyfrowany. Program nie umie go odczytać.", "This save is encrypted. The program can't read it."));
            if (BitConverter.ToUInt32(data, 4) != Crc32(payload)) throw Damaged();
            return payload;
        }

        public static byte[] BuildSteamContainer(byte[] payload, DateTime when)
        {
            ulong stamp = 0;
            foreach (var (value, bits) in new[] { (when.Year, 0), (when.Month, 4), (when.Day, 5), (when.Hour, 5),
                                                  (when.Minute, 6), (when.Second, 6), (when.Millisecond, 10) })
                stamp = stamp << bits | (uint)value;
            var file = new byte[0x20 + payload.Length];
            Put(file, 0, BitConverter.GetBytes(1u));
            Put(file, 4, BitConverter.GetBytes(Crc32(payload)));
            Put(file, 8, BitConverter.GetBytes((uint)payload.Length));
            Put(file, 12, BitConverter.GetBytes((uint)payload.Length));
            Put(file, 0x18, BitConverter.GetBytes(stamp));
            Put(file, 0x20, payload);
            return file;
        }

        public static void Check(Game game, byte[] payload, bool isOld)
        {
            var h = game.Header;
            if (!Slice(payload, 0, h - 12).SequenceEqual(game.Prefix)
                || BitConverter.ToUInt32(payload, h - 8) != Fnv(payload, h - 12, 4)
                || BitConverter.ToUInt32(payload, h - 4) != Fnv(payload, h, isOld ? game.GogStruct : game.SteamStruct))
                throw Damaged();
        }

        /// <summary>Zapis z 2010 r. na payload Collection. template: dowolny zapis Collection tej samej gry albo null.</summary>
        public static byte[] Convert(SaveFile old, SaveFile template)
        {
            var game = old.Game;
            var src = Slice(old.Payload, game.Header, game.GogStruct);
            var body = new byte[game.SteamStruct];
            foreach (var part in game.Copy) Buffer.BlockCopy(src, part[0], body, part[1], part[2]);
            if (game == Game.Years57) RenumberCharacters(body);
            if (template != null)
            {
                for (var i = 0; i < 4; i++)
                    if (src[i] != template.Payload[game.Header + i]) throw new SaveException(Lang.T("Ten zapis pochodzi z nieznanej wersji gry.", "This save comes from an unknown version of the game."));
                foreach (var part in game.FromTemplate) Buffer.BlockCopy(template.Payload, game.Header + part[0], body, part[0], part[1]);
            }
            else
            {
                Buffer.BlockCopy(src, 4, body, 4, 0x10);
                body[4] = body[5] = 1;
                body[6] |= 0x30;
                if (game == Game.Years14) Buffer.BlockCopy(src, 0x14, body, 0x14, 8);
                else Buffer.BlockCopy(src, 0x14, body, 0x18, 4);
            }
            CopyPool(src, game.GogPool, body, game.SteamPool);
            return Assemble(game, Slice(old.Payload, game.Header - 12, 4), body, new byte[0]);
        }

        /// <summary>Zmienia monety i odblokowuje postacie (tylko lata 5–7) w payloadzie Collection.</summary>
        public static byte[] Edit(Game game, byte[] payload, long? coins, IEnumerable<Character> unlock)
        {
            var body = Slice(payload, game.Header, game.SteamStruct);
            var percent = Slice(payload, game.Header - 12, 4);
            if (coins.HasValue)
            {
                if (coins < 0 || coins > MaxCoins) throw new SaveException(Lang.T("Liczba monet musi być od 0 do 999 999 999.", "The number of studs must be between 0 and 999,999,999."));
                // Lata 5–7: u64. Lata 1–4: u32, więc następnych 4 B nie ruszamy.
                Put(body, game.Coins, game == Game.Years57 ? BitConverter.GetBytes(coins.Value) : BitConverter.GetBytes((uint)coins.Value));
            }
            var points = 0;
            foreach (var c in unlock)
            {
                if (game != Game.Years57) throw new InvalidOperationException();
                if (body[Characters + CharacterBits + c.Id] != 0) continue;
                body[Characters + (c.Id >> 3)] |= (byte)(1 << (c.Id & 7));
                body[Characters + CharacterBits + c.Id] = 1;
                if (c.Price > 0) points++;
            }
            if (points > 0)
            {
                var progress = Math.Min(BitConverter.ToUInt16(body, Progress) + points, ProgressTotal);
                Put(body, Progress, BitConverter.GetBytes((ushort)progress));
                percent = BitConverter.GetBytes((float)(progress * 100.0 / ProgressTotal));
            }
            var tail = game.Header + body.Length;
            return Assemble(game, percent, body, Slice(payload, tail, payload.Length - tail));
        }

        public static HashSet<int> OwnedCharacters(byte[] payload)
        {
            var start = Game.Years57.Header + Characters + CharacterBits;
            return new HashSet<int>(Enumerable.Range(0, CharacterCount).Where(i => payload[start + i] != 0));
        }

        /// <summary>Wpis miejsca na liście zapisów w grze. Pozostałe wpisy bez zmian.</summary>
        public static byte[] UpdateMeta(Game game, byte[] meta, int slot, byte[] payload, DateTime when)
        {
            var result = meta == null ? new byte[MetaSize] : (byte[])meta.Clone();
            if (result.Length != MetaSize) throw new SaveException(Lang.T("Lista zapisów gry ma nieznany format.", "The game's save list has an unknown format."));
            var at = slot * MetaEntry;
            Buffer.BlockCopy(payload, game.Header - 12, result, at, 4);
            Put(result, at + 4, BitConverter.GetBytes(game.MetaCounter < 0 ? 0u : payload[game.Header + game.MetaCounter]));
            var parts = new[] { when.Year, when.Month, when.Day, when.Hour, when.Minute, when.Second };
            for (var i = 0; i < parts.Length; i++) Put(result, at + 8 + 2 * i, BitConverter.GetBytes((ushort)parts[i]));
            Put(result, at + 20, BitConverter.GetBytes((uint)(when.Ticks % TimeSpan.TicksPerSecond / 10)));
            return result;
        }

        static byte[] Assemble(Game game, byte[] percent, byte[] body, byte[] tail)
        {
            var result = new byte[game.SteamPayload];
            Put(result, 0, game.Prefix);
            Put(result, game.Header - 12, percent);
            Put(result, game.Header - 8, BitConverter.GetBytes(Fnv(percent, 0, 4)));
            Put(result, game.Header - 4, BitConverter.GetBytes(Fnv(body, 0, body.Length)));
            Put(result, game.Header, body);
            Put(result, game.Header + body.Length, tail);
            return result;
        }

        static void RenumberCharacters(byte[] body)
        {
            var old = Slice(body, Characters, CharacterBits + CharacterCount);
            Array.Clear(body, Characters, old.Length);
            for (var i = 0; i < CharacterCount; i++)
            {
                var bit = (old[i >> 3] >> (i & 7) & 1) != 0;
                var owned = old[CharacterBits + i];
                if (!bit && owned == 0) continue;
                if (i >= GogCharacters) throw new SaveException(Lang.T("Ten zapis zawiera nieznaną postać, więc program go nie przeniesie.", "This save contains an unknown character, so the program won't convert it."));
                var id = i >= FirstShifted ? i + 1 : i;
                if (bit) body[Characters + (id >> 3)] |= (byte)(1 << (id & 7));
                body[Characters + CharacterBits + id] = owned;
            }
        }

        /// <summary>Stany poziomów: nagłówek rekordu ma w wersji z 2010 r. 0x30 B, w Collection 0x38 B.</summary>
        static void CopyPool(byte[] src, int from, byte[] dst, int to)
        {
            const int oldHeader = 0x30, newHeader = 0x38;
            int pos = 0, put = 0;
            while (pos < PoolSize && src[from + pos] != 0)
            {
                if (pos + oldHeader > PoolSize) throw Damaged();
                long total = BitConverter.ToUInt32(src, from + pos + 32), size = BitConverter.ToUInt32(src, from + pos + 36);
                if (total != size + oldHeader || pos + total > PoolSize) throw Damaged();
                if (put + newHeader + size > PoolSize) throw new SaveException(Lang.T("Ten zapis nie mieści się w nowym formacie.", "This save doesn't fit in the new format."));
                Buffer.BlockCopy(src, from + pos, dst, to + put, 32);
                Put(dst, to + put + 32, BitConverter.GetBytes((uint)(newHeader + size)));
                Buffer.BlockCopy(src, from + pos + 36, dst, to + put + 36, 8);
                Buffer.BlockCopy(src, from + pos + oldHeader, dst, to + put + newHeader, (int)size);
                pos += (int)total;
                put += newHeader + (int)size;
            }
            for (; pos < PoolSize; pos++)
                if (src[from + pos] != 0) throw Damaged();
        }

        static SaveException Damaged() => new SaveException(Lang.T("Ten zapis jest uszkodzony: suma kontrolna się nie zgadza.", "This save is damaged: its checksum doesn't match."));

        static byte[] Slice(byte[] data, int start, int length)
        {
            var part = new byte[length];
            Buffer.BlockCopy(data, start, part, 0, length);
            return part;
        }

        static void Put(byte[] target, int at, byte[] value) => Buffer.BlockCopy(value, 0, target, at, value.Length);

        static uint Fnv(byte[] data, int start, int length)
        {
            var h = 0xFFFFFFFFu;
            for (var i = start; i < start + length; i++) h = unchecked(h * 0x1000193) ^ data[i];
            return ~h;
        }

        static uint Crc32(byte[] data)
        {
            var crc = 0xFFFFFFFFu;
            foreach (var b in data)
            {
                crc ^= b;
                for (var k = 0; k < 8; k++) crc = (crc & 1) != 0 ? crc >> 1 ^ 0xEDB88320 : crc >> 1;
            }
            return ~crc;
        }
    }

    /// <summary>Postać z lat 5–7; lista z tools/characters_5_7.csv.</summary>
    public sealed class Character
    {
        public int Id { get; private set; }
        public string Code { get; private set; }
        string polish, english;
        public string Name => Lang.T(polish, english);
        public int Price { get; private set; }

        public static List<Character> LoadAll()
        {
            using (var reader = new StreamReader(typeof(Character).Assembly.GetManifestResourceStream("characters_5_7.csv"), Encoding.UTF8))
                return reader.ReadToEnd().Split('\n').Skip(1).Where(l => l.Length > 0).Select(l => l.TrimEnd('\r').Split(';'))
                    .Select(f => new Character { Id = int.Parse(f[0]), Code = f[1], Price = int.Parse(f[2]), polish = f[3], english = f[4] }).ToList();
        }
    }
}
