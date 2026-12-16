# Format zapisów

Najpierw Years 1-4, potem różnice w [Years 5-7](#years-5-7).

Wszystkie liczby little-endian. "Payload" to dane po nagłówku kontenera. Offsety "S+" liczone są od początku struktury, czyli payload + 0x0C.
Ten rozdział jest aktualny. Notatki z wcześniejszych prób są w Archiwum na końcu i zawierają błędne wnioski.

## Kontener
| | GOG (2010) | Steam Collection |
|---|---|---|
| Nagłówek | `HMGR`, wersja 1, rozmiar nagłówka `0x2028` | wersja 1, CRC32 payloadu, rozmiar x2, 8 B flagi i wyrównania, 8 B daty; razem `0x20` |
| Payload | 0x5F00C B | 0x5F02C B |
| Rozmiar struktury | 0x5E130 | 0x5E148 |

Bajt 0x10 nagłówka Steam to flaga zaciemnienia payloadu XOR-em (0 we wszystkich posiadanych plikach). W 7 bajtach wyrównania za nią gra zostawia resztki pamięci, więc nie wolno ich sprawdzać. Pod 0x18 leży czas zapisu spakowany w u64:
rok, miesiąc (4 bity), dzień (5), godzina (5), minuta (6), sekunda (6), milisekundy (10). Zgadza się z datami w 4 plikach `LHP1MetaData`.

## Payload (fakty, kod obu exe i wszystkie posiadane zapisy)
| Offset | Znaczenie |
|---|---|
| 0x00 | float, procent ukończenia |
| 0x04 | hash 4 bajtów tego floata |
| 0x08 | hash całej struktury |
| 0x0C | struktura zapisu |
| za strukturą | nieużywane resztki pamięci; tu leżą "ostatnie 4 B", które nie są sumą |

Hash: FNV-1 (`h = h * 0x1000193 ^ bajt`), start `0xFFFFFFFF`, na końcu negacja bitowa.
Liczy go `harry1.exe` w 0x140563770 (zapis) i sprawdza w 0x14049D22D (odczyt; niezgodność ustawia bit 8 w 0x1414D31BC).
Zgadza się w zapisie GOG i w 4 zapisach Steam.

## Struktura: GOG a Steam
Źródło: inicjalizacja wskaźników do pól, GOG 0x439360 i Steam 0x1402F06B0 (te same pola w tej samej kolejności).

| GOG S+ | Steam S+ | Zawartość |
|---|---|---|
| 0x0000 | 0x0000 | wersja `00 05 00 00` |
| 0x0004-0x001B | 0x0004-0x0023 | opcje; Steam ma o 8 B więcej |
| 0x001C-0xE08F | 0x0024-0xE097 | postęp, postacie, bitfieldy |
| brak | 0xE098-0xE0A7 | liczniki osiągnięć Steam |
| 0xE090-0xE0E9 | 0xE0A8-0xE101 | dalsze pola |
| 0xE0EA | 0xE102 | pula stanów poziomów, 0x50000 B |
| 0x5E0EA | 0x5E102 | nazwa bieżącego poziomu (32 B) i dalsze pola |

Znane pola (Steam S+): 0x1A80 u32 monety, 0x1A8A u16 złote klocki (7 w pliku i 7/200 w grze).

Opcje bez szablonu:
- Fakt: opcje z `gog-hp1.sav` po tej samej regule co w Years 5-7 (bajty 0 i 1 = 1, bity 4 i 5 bajtu 2 = 1, ostatnie 8 B = 0) dają dokładnie opcje z `steam-HP1Slot0`.
- Hipoteza: zerowe liczniki osiągnięć (0xE098) są poprawne, jak w nowej grze. Niesprawdzone w grze.

## Pula stanów poziomów
Rekordy jeden za drugim, bez wyrównania, w kolejności pierwszych odwiedzin. Koniec: zerowy bajt nazwy.

| Pole | GOG (nagłówek 0x30) | Steam (nagłówek 0x38) |
|---|---|---|
| nazwa | 32 B | 32 B |
| rozmiar z nagłówkiem | u32 | u32 |
| rozmiar danych | u32 | u32 |
| flaga | u32 | u32 |
| wskaźnik | u32 | 4 B wyrównania + u64 |

- Dane poziomu mają ten sam rozmiar w obu grach: sprawdzone dla 15 poziomów wspólnych dla posiadanych zapisów.
- Wskaźnik w pliku jest bez znaczenia: gra szuka po nazwie i fladze, po czym sama go ustawia (0x14012A2D4).
- Hipoteza: pozostałe poziomy z zapisu GOG też mają zgodne dane. Nie ma ich w zapisach Steam, więc nie da się tego porównać.

## LHP1MetaData
Payload 96 B: 4 sloty po 24 B: float procent, u32 złote klocki, u16 rok, miesiąc, dzień, godzina, minuta, sekunda, u32 mikrosekundy.

## Test w grze, 16.12.2026
- Fakt: ekran "Wczytaj grę" pokazał skonwertowany zapis jako Miejsce 2 z postępem 31,5%.
- Fakt: gra wczytała Miejsce 2 (potwierdził użytkownik). W pamięci gry: 1 535 470 monet, 64 złote klocki, 39 poziomów, brak flagi błędu sumy.
- Fakt: o 18:55:37 gra sama zapisała Miejsce 2 (kopia: `saves/steam-HP1Slot1-after-game-save-1855`). CRC32 i oba hashe poprawne, 39 poziomów zachowanych. Zmieniły się tylko 2 B pod S+0x1A98 i rekord `Leaky_Cauldron`.
- Niesprawdzone: wejście do każdego z 39 poziomów.
- `tools/explore/peek.py [1|2]` pokazuje, który zapis jest w pamięci gry (tylko odczyt).

# Years 5-7
Offsety "S+" w tej części to payload + **0x10**. Steam: `Years 5-7\harry2.exe`, GOG: `harry2.exe`. Kontener, hash, rekordy puli i układ metadanych są takie jak w Years 1-4.

## Fakty (kod obu exe i `gog-hp2.sav`)
| Payload | Znaczenie |
|---|---|
| 0x00 | u32 = 1 |
| 0x04 | float, procent ukończenia |
| 0x08 | hash 4 bajtów tego floata |
| 0x0C | hash danych od 0x10 (GOG 0x54658 B, Steam 0x54660 B) |
| 0x10 | struktura, za nią druga sekcja |

Oba hashe zgadzają się w `gog-hp2.sav`. Steam liczy je w 0x1406AA5D0, a sprawdza w 0x140678A40.

| GOG S+ | Steam S+ | Zawartość |
|---|---|---|
| 0x0000 | 0x0000 | wersja, w GOG `00 05 00 00` |
| 0x0004-0x0017 | 0x0004-0x001F | opcje; Steam ma o 8 B więcej |
| 0x0018-0x4153 | 0x0020-0x415B | postęp, postacie, bitfieldy |
| 0x4154 | 0x415C | pula stanów poziomów, 0x50000 B |
| 0x54154 | 0x5415C | ostatnie 4 B struktury |
| 0x54158 | 0x54160 | druga sekcja, 0x500 B |

- Przesunięcie pól (+8) wynika z inicjalizacji wskaźników: GOG 0x734D20, Steam 0x1403671FD. Steam nie ma tu osobnego bloku liczników osiągnięć.
- Znane pola (Steam S+): 0x1A78 u64 monety, 0x1A80 u16 postęp (procent = postęp * 100 / 699), 0x1A82 u8 złote klocki.
- Nagłówek rekordu puli w Steam ma 0x38 B, a wskaźnik gra ustawia sama (0x1405FFAD0).
- Druga sekcja: u32 0, u32 wersja 1, u32 liczba wpisów, wpisy (hash nazwy, u32 rozmiar, dane), znacznik 0x075BCD15. Hash nazwy: FNV-1, start 0x811C9DC5, wielkie litery.
  - GOG zapisuje `PlayerActivateManager` (0x34 B) i `LastLevelAndDoor` (0x88 B). Steam czyta oba w tym samym układzie (0x140066690).
  - Steam dopisuje jeszcze `Achievements`. Czyta tyle wpisów, ile podano, więc brak tego wpisu nie przeszkadza w odczycie.
- Postacie (Steam S+0x377C, GOG S+0x3774): pole bitowe 0x74 B (zebrany żeton albo odblokowana), potem 900 bajtów (odblokowana). Indeks to numer z listy postaci.
  - **Numeracja różni się między grami.** GOG ma 754 postacie, Steam 755. Od numeru 273 numer Steam = numer GOG + 1.
  - Źródło: lista postaci w `GAME.DAT` i tablica kolekcji w pamięci gry ze Steama. Numer i cena zgadzają się dla 201 z 203 sprawdzonych postaci przy przesunięciu +1 (przy innych najwyżej 30). W zapisie GOG wszystkie 13 żetonów wskazuje wtedy postacie do kupienia.
  - Dodatkowa pozycja leży między 196 a 273, gdzie nie ma postaci do odblokowania. Hagrid (115), Kieł (123) i Hagrid weselny (181) mają w obu grach ten sam numer.
  - Gra przy wczytaniu odblokowuje postacie bez ceny i bez warunku (0x1403580D0). W Steam należy do nich 10 postaci z DLC: 314, 315, 407, 427, 453, 513, 538, 670, 680, 750.
  - Do postępu liczy się 200 postaci, po 1 punkcie: dokładnie te, które mają cenę w sklepie (pozycja kolekcji +4 cena, +9 bit 2). Pełna lista 223 postaci: `tools/characters_5_7.csv`.
- Obszary gry mają tę samą kolejność w obu grach: rekordy 20 B od S+0x13D0 pasują do listy obszarów z pamięci gry ze Steama.
- Opcje: bajty 0-9 i float pod +0xC są wspólne, dword GOG +0x10 to Steam +0x14. Wartości domyślne Steam (0x140364D40): bajty 0 i 1 = 1, bity 4 i 5 bajtu 2 = 1, dword +0x18 = 0.
- Pliki: `HP2Slot%d` i `LHP2MetaData` w `%APPDATA%\LegoHarry5-7`.

- Payload Steam ma 0x54690 B, wersja struktury to `00 05 00 00`, a licznik w `LHP2MetaData` to 0 (nie liczba klocków, jak w Years 1-4). Źródło: zapis wykonany przez grę.

## Test w grze, 16.12.2026
- Fakt: lista zapisów pokazała Miejsce 1 z postępem 7,6%, a gra je wczytała (potwierdził użytkownik). W pamięci gry: 506 760 monet, 24 złote klocki, 30 poziomów, brak flagi błędu.
- Fakt: o 19:11:16 gra sama zapisała slot (kopia: `saves/steam-HP2Slot0-after-game-save-1911`). CRC32 i oba hashe poprawne, 30 poziomów zachowanych z tymi samymi rozmiarami, opcje bez zmian. Zmieniła się treść rekordów `5Hogwarts` (2 B) i `Grounds_TECH` (80 B), a gra dopisała pusty wpis `Achievements`.
- Fakt: ten pierwszy test użył konwersji **bez zmiany numerów postaci**, czyli błędnej: żetony wskazywały sąsiednie postacie. Gra odblokowała 14 pozycji: 10 postaci z DLC oraz ponownie Hermionę, Rona, Custom 06 i Custom 10.
- Fakt: postęp wzrósł wtedy z 53 do 57. Przez stare numery gra widziała jako kupione 4 płatne postacie: Dumbledore'a (327), Draco (364), Hannah Abbot (402) i Neville'a (623). Po poprawce postęp nie rośnie. Wniosek: gra przelicza postęp przy wczytaniu.
- Fakt: nowa gra rozpoczęta w wersji Steam ma od startu te same 23 odblokowane postacie co poprawiona konwersja.
- Fakt: poprawiona konwersja (Miejsce 2) wczytana i zapisana przez grę o 19:33:15 (kopia: `saves/steam-HP2Slot1-after-game-save-1933`). Postęp 53, monety i klocki bez zmian, żadna postać ani żeton nie zniknęły, doszło dokładnie 10 postaci z DLC.
- Fakt: zapis zmieniony programem (100 000 monet, Zgredek 279, Draco 364) gra wczytała i zapisała o 20:05:58 bez zmiany tych wartości (kopia: `saves/edit-test/HP2Slot0-after-game-save-2005`). Postęp liczony po 1 punkcie za postać zgadza się z grą.
- Fakt: po wczytaniu zapisu z odblokowanymi wszystkimi 223 postaciami gra od razu przyznała osiągnięcia za zestawy postaci (czarownice, piżamy, źli czarodzieje, postacie ze zwierzętami i inne). Postęp policzyła na 36,19% (53 + 200 punktów), tak jak program.
- Fakt: monety ustawione programem (1 000 000) dało się normalnie wydać w grze, która zapisała potem poprawny plik z 20 120 monetami.
- Fakt: w trakcie poziomu ekran pokazuje osobny licznik monet (1 160), a suma w strukturze nadal wynosi 100 000.
- Niesprawdzone: własne postacie złożone z części (zapis testowy ich nie ma, a części mogą być zapisane jako numery postaci).
- Niesprawdzone: wejście do każdego z 30 poziomów.

## Numery postaci w Years 1-4
Fakt: przesunięcia nie widać. Wszystkie 21 postaci odblokowanych w zapisie Steam jest też odblokowanych w zapisie GOG pod tymi samymi numerami, a gra po wczytaniu konwersji nie zmieniła żadnej pozycji.

---

# Archiwum: wcześniejsze próby
Błędy w notatkach poniżej:
- 6031769 to `0x5C0999`, nie `0x5C0B59`. Stała jest w obu exe, ale nie służy do tego zapisu.
- Ostatnie 4 B payloadu nie są sumą kontrolną. Dlatego eksperyment E1 się udał; prawdziwy hash w 0x08 gra sprawdza.
- "Brak dopasowania od 0x1A000" wynikał z innej kolejności odwiedzin poziomów, nie z innego układu.

### GOG / oryginał z 2010 r. (`gog-hp1.sav`, 397364 B)
- `0x00` `HMGR`, `0x04` wersja 1, `0x08` rozmiar nagłówka `0x2028`, dalej tytuł w UTF-16.
- Payload od `0x2028`, 389132 B.

### Steam Collection (`steam-HP1Slot0`, 389196 B)
- `0x00` wersja 1; `0x04` CRC32 (zlib) payloadu; `0x08` i `0x0C` rozmiar payloadu.
- `0x10`-`0x1F` nieznane; w `LHP1MetaData` prawie takie same.
- Payload od `0x20`, 389164 B (o 32 B więcej niż w GOG).
- `LHP1MetaData` ma ten sam nagłówek i 96 B payloadu: na początku ten sam float co w zapisie, potem pola wyglądające na datę.

### Payload
| Offset GOG | Offset Steam | Co wiemy |
|---|---|---|
| 0x00 | 0x00 | float, prawdopodobnie procent ukończenia: 31,541 (GOG), 3,343 (Steam) |
| 0x04, 0x08 | 0x04, 0x08 | nieznane, różne w obu plikach |
| 0x0C | 0x0C | `00 05 00 00` w obu |
| 0x10 | 0x10 | `00 00 00 00` w GOG, `01 01 30 00` w Steam |
| 0x30 | 0x38 | początek powtarzalnych rekordów z `ff ff ff ff` |
| ostatnie 4 B | ostatnie 4 B | Steam: `90 1d 79 22`, prawdopodobnie wewnętrzna suma; w GOG same zera |

### Przesunięcia (offset GOG minus offset Steam)
Najlepsze dopasowanie w oknach 4 KB, offsety Steam względem payloadu:

| Okno Steam | Przesunięcie |
|---|---|
| 0x00000 | -8 |
| 0x01000 | -32 (słaba próbka) |
| 0x0E000 | -40 |
| 0x0F000-0x10000 | -48 |
| 0x11000 | -56 |
| 0x12000-0x14000 | -64 |
| 0x15000-0x17000 | -72 |
| 0x18000-0x19000 | -80 |
| od 0x1A000 | brak wiarygodnego dopasowania |

Wygląda to na 8 dodatkowych bajtów w kolejnych rekordach (hipoteza). Skoro cały plik urósł tylko o 32 B, dalej coś musi być krótsze.

### Sprawdzone bez trafienia
Dla pól 0x04, 0x08 i ostatnich 4 B, od startów 0-32 (co 4) do każdego możliwego końca:
CRC32 i negacja, FNV-1/1a (mnożniki 0x01000193 i 0x199933, start 0x811c9dc5 i 0), suma bajtów,
suma i XOR słów 32-bit, suma narastająca, suma zanegowana.

### Wewnętrzna suma (ostatnie 4 B pliku Steam) - sprawdzone bez trafienia
Fakty: w `steam-HP1Slot0` pole pod `len-4` to `90 1d 79 22` (LE 0x22791d90). W `steam-LHP1MetaData` ostatnie 4 B są zerowe, więc nie ma drugiej próbki do weryfikacji algorytmu.
Skrypt: `tools/explore/sumsearch.py`, wyniki: `out/sumsearch.txt`. Zakresy: start w pliku 0, 4, 8, 0x10, 0x20; koniec `len-4` lub z zerowanym polem sumy; wariant z zerowanym CRC w 0x04 i sumą. Wynik: 0 trafień.
Sprawdzone: CRC-32 (IEEE, CRC-32C, Koopman, Q), reflected i nie, init 0/0xFFFFFFFF, xorout 0/0xFFFFFFFF, plus zlib; Adler-32, Fletcher-32; sumy bajtów, słów 16-bit (one's complement), dwordów, XOR; djb2, Java, sdbm, ELF, Jenkins OAAT (seed 0 i 0xFFFFFFFF); MurmurHash3 x86_32 (seed 0, 0xFFFFFFFF, 0x9747B28C, 0xDEADBEEF); FNV-1 i FNV-1a; MD5, SHA-1, SHA-256 (pierwsze 4 B, LE i BE). Każdy wynik sprawdzany też w odwróconej kolejności bajtów.
Hipoteza: suma może obejmować tylko część payloadu albo mieć klucz/seed zależny od gry (nie do sprawdzenia bez drugiej próbki z niezerową sumą).

### Wewnętrzna suma - tropy z internetu (LEGO Star Wars i inne)
Źródła: LSWSCU (https://github.com/PollyPlayz/LSWSCU, kod `Drag save file onto me!.py` pobrany do `out/web/lswscu_drag.py`), gist ughman (`out/` nie zawiera, opis w tym pliku), gist modeco80 (SSX). Nie znaleziono narzędzia dla Harry Potter Collection.
Fakty z LSWSCU (dla innych gier TT Games): suma słów uint32 z solą (np. 6031769 dla TCS, 0 dla LSW2/LSW1), zapisana w 4 B tuż za zakresem sumowania; kolejność bajtów zależy od platformy (little/big).
Sprawdzone na `steam-HP1Slot0` bez trafienia (`tools/explore/saltscan.py`, wynik `out/saltscan.txt`):
- suma słów LE i BE od każdego startu 0..0x3FF, koniec len-4 i len-8: wymagana sól nie jest mała i nie jest 0 ani 6031769;
- ta sama sól przy starcie w `steam-LHP1MetaData` (ostatnie 4 B = 0): brak zgodności, więc sól nie jest stała między plikami;
- wariant NSF (suma bajtów + obrót w lewo o 3, seed 0x12345678) na ostatnim sektorze 128 B (start 389068, pole 124..127): bez trafienia.
Wniosek: wzorzec LSWSCU (suma słów + sól, pole za zakresem) jest najbliższy, ale nie pasuje przy zakresach i sólach, które sprawdzono. Nie wiadomo, czy sól jest zależna od gry (Steam) albo czy suma obejmuje inne pola.

### GitHub: LEGO Batman, LEGO Marvel i inne (wyszukiwanie)
- Brak narzędzi do zapisów LEGO Batman i LEGO Marvel z obsługą sumy kontrolnej. Repozytoria LEGO Batman/Marvel z wynikami wyszukiwania to mody, porty i dekompilacje bez kodu zapisu (sprawdzone pliki drzewa; np. `panedivitasei/LegoArkham1`: `pause_save.cpp` dotyczy menu, nie formatu).
- `erydactyl/Lego-Harry-Potter-Save-Reader` (C#): czyta tylko procent ukończenia float pod GOG `0x2028` (HP1) i `0x202C` (HP2, dodawane 50%); nie ma sumy kontrolnej. Potwierdza offset GOG.
- Wyszukiwanie kodu (`gh search code`) nie zwróciło wyników dla nazw plików i słów kluczowych gry.

### Przeszukanie GitHub (LEGO, ok. 235 repozytoriów) - wyniki
Źródła pobrane do `out/web/` (tylko odczyt, nic nie uruchamiane):
- `soniic7/LIJ1-Save-Editor` (`checksum.js`, za MR-SEVERN-Gaming, Python): suma słów LE z solą 6031769 (0x5C0B59) od 8232 do 40872, wynik w polu na końcu zakresu. Ta sama rodzina co LSWSCU.
- `MobilGame06/lhp-debug-menu` (`docs/TECHNICAL.md`): adresy w pamięci działającej gry dla HP Years 1-4 (Steam). Opisuje m.in. liczbę studów (64 bit), zdobyte czary i postacie. To nie jest format pliku, ale pozwala szukać znanych wartości w zapisie.
- `MRV6/hp_reverse`: tylko README, bez kodu zapisu.
- `davixod/slytherin-dorm-fix`: opis modyfikacji archiwum gry, bez sumy zapisu.

Sprawdzone na `steam-HP1Slot0` (skrypt jednorazowy, bez zapisu do pliku):
- wszystkie pary (początek, koniec) z wyrównaniem do 4 B, do offsetu 0x2000 na początku i do końca pliku; pole sumy może być w dowolnym miejscu; LE i BE; sole 0, 6031769 i 0x5C0B59. Bez trafień niezerowych (trafienia z solą 0 to zerowe obszary).
Wniosek: rodzina "suma słów + sól 6031769" nie pasuje do zapisu HP Collection (przy założeniu wyrównania do 4 B).

### T1: statyczna analiza harry1.exe (tylko odczyt, skrypty `tools/explore/exescan.py`, `tools/explore/xrefs.py`)
Fakty:
- PE x64, ImageBase 0x140000000, punkt wejścia RVA 0x57ef00 (VA 0x14057ef00). Sekcje: `.text` entropia 6,5 (kod, nie w pełni zaszyfrowany), `.rdata` 7,1, `.data` 0,9.
- Napisy zapisu w `.rdata`: `HP1Slot%d` (VA 0x1409379d8), `HP1BuilderSlot%d` (VA 0x1409379e8), `HP1Slot` (VA 0x140937a00), `LHP1MetaData` (VA 0x140937a18).
- Stała sumy 0x005C0B59 (sól 6031769) nie występuje w pliku (ani LE, ani BE). Wartość sumy z zapisu 0x22791D90 też nie.
- Tablica CRC32 w `.rdata` (VA ok. 0x1400fa4780 po przeliczeniu), wielomian 0xEDB88320 w dwóch miejscach. To prawdopodobnie CRC kontenera, nie wewnętrzna suma (hipoteza).
- Odwołania RIP-relative do napisów (11, dezasemblacja liniowa z resynchronizacją, 1,57 mln instrukcji):
  - 0x1404dac9d, 0x1404dacdc, 0x1404dacf2 (HP1Slot%d / HP1BuilderSlot%d; zwykłe formatowanie nazwy slotu, skok do wspólnej funkcji 0x140036e40),
  - 0x1404dc890, 0x1404dc8dd (budowanie ścieżki i wywołania 0x140342860, 0x140344110 - operacje na pliku),
  - 0x1404dfce3 (LHP1MetaData, odczyt 8 B przez movsd),
  - 0x1404e2b03 (HP1Slot),
  - 0x140537d3d, 0x140537d7c, 0x140537d8c, 0x140563a4a (ten sam wzorzec w drugim miejscu).
Hipoteza: funkcje zapisu/odczytu leżą wokół 0x1404dc890 i 0x140537d3d; funkcja sumy jest wywoływana w którejś z nich.
Kontekst: `out/xrefs_context.txt`. Dalsze kroki: T2 (pamięć działającej gry) albo Ghidra (wymaga JDK 25 i Ghidry 12.2, jeszcze niezainstalowane).

### Instalacje gry (fakty, odczyt z dysku)
- Steam: LEGO® Harry Potter™ Collection, appid 2950340, `H:\SteamLibrary\steamapps\common\LHPCR\Years 1-4\harry1.exe` (PE x64). To ona zapisuje `HP1Slot0` i liczy sumę kontrolną.
- GOG: `H:\GOG Games\LEGO Harry Potter 1-4\LEGO Harry Potter 1-4\LEGOHarryPotter.exe` (PE32, wersja z 2010 r., zapisuje format GOG `HMGR`). Nie liczy sumy w formacie Steam.
- Do badania pamięci sumy kontrolnej potrzebny jest `harry1.exe` (Steam).

### T2: bufor zapisu w pamięci działającej gry (harry1.exe, pid 2160, po wczytaniu slotu 0, bez zapisu)
Fakty (skrypt `tools/explore/memscan.py`, wynik `out/mem/memscan.txt`, zrzut `out/mem/steam_payload_23fdcfcacd4.bin`):
- Cały payload Steam (389164 B) leży w pamięci jako jeden ciągły bufor pod adresem 0x23fdcfcacd4 (20 trafień fragmentów, wszystkie zgodne co do adresu bazowego).
- Zgodność z plikiem: 381029/389164 B. 8135 różniących się bajtów, zgrupowanych w oknach 0x24000–0x26000 (≈5800 B) i 0x5e000 (≈2360 B). Najprawdopodobniej stan gry zmieniony po wczytaniu, nie błąd odczytu.
- Ostatnie 4 B w pamięci to 00 00 00 00 (w pliku 90 1d 79 22). Pole sumy nie jest w buforze stanu, więc suma jest prawdopodobnie liczona i wpisywana przy zapisie na dysk.
- Na pozycji 0x5F027 (w pliku 0x00) w pamięci jest bajt 0x01.
- Pierwsze 12 B w pamięci to zera, a w pliku float postępu `18 f4 55 40` (≈3,343) i pola 0x04-0x0B. Pole postępu prawdopodobnie aktualizowane w czasie gry.
Wnioski: sumę trzeba znaleźć w funkcji zapisu (wywołania WriteFile/CreateFile obok odwołań do HP1Slot, np. okolice 0x1404dc890), a nie w buforze stanu. Test na samym buforze nie da odpowiedzi, bo jest różny od pliku.

### T1c: ścieżka zapisu w harry1.exe (statycznie, skrypty `tools/explore/writepath.py`, `tools/explore/sumloops.py`)
Fakty:
- Tabela importów: wywołania I/O w dwóch funkcjach. `0x140350160` (CreateFileW x3, ReadFile x2, SetFilePointerEx x2) i `0x1403506c0` (WriteFile x2). Wywołania CloseHandle rozrzucone (11 miejsc).
- Graf wywołań `call rel32` NIE łączy tych funkcji z odwołaniami do `HP1Slot`: nic nie wywołuje funkcji I/O bezpośrednio. Prawdopodobnie wywołanie przez wskaźniki do funkcji / metody wirtualne (typowe dla silnika).
- Pętle sumujące (`add r32,[mem]` z krokiem i skokiem wstecz): tylko 3 kandydaty w całym pliku. `0x1403cc470` to porównanie (cmp/jne), `0x140600879` to suma z mnożeniem (imul), `0x140134dce` to błąd dezasemblacji. Żaden nie wygląda na sumę zapisu. Wzorzec jest za wąski (kompilator może ładować słowo do rejestru osobno).
Wniosek: bez wywołania zapisu (T3) albo debugera nie da się łatwo wskazać funkcji sumy statycznie.

### Zapis wykonany przez grę (16.12.2026 16:34:07) - próbka nr 2
Fakty:
- Gra sama nadpisała `%APPDATA%\LegoHarry1-4\HP1Slot0` i `LHP1MetaData` (zapis nie został zlecony przez Claude; prawdopodobnie autosave przy wczytywaniu/zmianie stanu). Kopie: `saves/steam-HP1Slot0-after-1634`, `saves/steam-LHP1MetaData-after-1634`. Backup przed zmianą: `saves/backup-2026-12-16/steam/` (bez zmian).
- Nowy plik: ten sam rozmiar (389196 B), nagłówek CRC zmieniony (0x81495993 -> 0xcb6074ad) i zgodny z CRC32 nowego payloadu.
- Payload: 5758 zmienionych bajtów, wszystkie w zakresie pliku 0x8 - 0x26e89 (okna 0x24000-0x26000 i nagłówek).
- Ostatnie 4 B (pole sumy) BEZ ZMIAN: 90 1d 79 22.
Wnioski (hipotezy):
- Suma nie obejmuje zmienionych bajtów albo gra nie przelicza jej przy zapisie. Zakres sumy (jeśli liczona) leży w obszarze bez zmian, np. za 0x26e89.
- Testy na tym obszarze (sumy słów z solą 0/6031769/małe, CRC32 i jego negacja, Adler-32; starty co 4 KB w obszarze bez zmian) - bez trafienia.

### LHP1MetaData: znacznik czasu zapisu (fakt)
- Payload LHP1MetaData zawiera datę zapisu w formacie u16 LE: rok 0x07EA (2026), miesiąc, dzień, godzina, minuta, sekunda. Próbka nr 2: 2026-12-16 16:34:07. Stara próbka: 2026-12-07 11:38. Zgadza się z mtime plików.
- Pierwsze 4 B to float (3,343), ten sam w obu próbkach.
- Brak tam sumy kontrolnej (pole sumy w LHP1MetaData to 0).

### Stałe rozmiaru w harry1.exe
- Skan `tools/explore/sizeconst.py` (0x5F020-0x5F04C, stałe bezpośrednie i przesunięcia): 0 trafień. Rozmiar zapisu nie jest zakodowany jako stała w kodzie. Prawdopodobnie jest czytany z danych lub struktury.

### Eksperyment E1: wczytywanie zapisu z wyzerowaną sumą (16.12.2026, potwierdzone przez użytkownika)
- Do `%APPDATA%\LegoHarry1-4\HP1Slot0` wstawiono kopię `saves/steam-HP1Slot0-after-1634` z ostatnimi 4 B = 00 00 00 00 (`out/exp_zero_tail_HP1Slot0`).
- Gra (Steam, kolekcja, Years 1-4) WCZYTAŁA slot 0 bez błędu i bez awarii.
- Po wczytaniu plik nie został przepisany przez grę (ten sam SHA-256, pole sumy dalej zerowe).
Wniosek (fakt): przy wczytywaniu zapisu Steam gra NIE weryfikuje wewnętrznej sumy w ostatnich 4 B. Nie wiadomo jeszcze, czy suma jest sprawdzana w innych sytuacjach albo czy gra ją liczy przy zapisie (to wymagałoby zapisu z gry).

### Konwersja GOG -> Steam: stan (dopasowanie bloków 32 B, jednoznaczne)
Fakty (skrypt w tej sesji, bez zapisu):
- 2230 jednoznacznych dopasowań bloków 32 B (z 97283 pozycji Steam).
- Przesunięcie steam-gog rośnie krokami po 8 B (w odczytanych segmentach): +48 przy 0x0F660, +56 przy 0x10E50, +64 przy 0x1371C, +72 przy 0x15958, +80 przy 0x18680. Zgodne z hipotezą "+8 B w kolejnych rekordach".
- Powyżej ok. 0x18D20 dopasowania są nieprawdziwe (np. -13176, -30824), więc układu tam nie znamy.
- Rekordy 12 B: ff ff ff ff + 2 pola (GOG od 0x30, Steam od 0x38). Znaczniki ff są zaszumione, bo 0xFF występuje też w danych.
Wniosek: pełna konwersja payloadu nie jest jeszcze możliwa. Częściowy zapis nie nadaje się do gry (przesunięcia za 0x18D20 są nieznane).
Następny krok: odtworzyć strukturę rekordów z kodu wczytującego (funkcja czytająca plik HP1Slot, odczyty pól pod stałymi przesunięciami), a nie z dopasowania danych.

### Analiza z Ghidra 12.2 (ext/ghidra, JDK 25 w ext/jdk, REA 7.1.0 w ext/rea; wszystko tylko do odczytu)
Sumy SHA-256 pobranych paczek zgodne z oficjalnymi (Ghidra 2c2cd776..., JDK 849d380a...).
Fakty z dekompilacji (`out/ghidra/*.c`):
- `FUN_1404dc860` (0x1404dc860): szuka pierwszego istniejącego slotu, próbując nazwy `HP1Slot%d` (0..3) albo `HP1BuilderSlot%d` (0..9); wynik to indeks slotu.
- `FUN_1404e2aa0` (0x1404e2aa0): skanuje listę wpisów (tablica po 6 qword), dla nazw zawierających `HP1Slot` / `HP1BuilderSlot` wywołuje powyższą funkcję i zapisuje bitmaski w strukturze stanu (pola +0x8c, +0x10c, +0x58/+0x5c). To skan istniejących zapisów, nie odczyt zawartości.
- `FUN_140350160` (0x140350160): konstruktor `d11::WinFileStream_c` (otwiera plik CreateFileW, tryby odczytu/zapisu). Fabryka `FUN_14034ce70` (alokuje 0x20 B) nie ma bezpośrednich wywołań; odwołuje się do niej tylko tabela danych (0x1406479e0), czyli wywołanie przez rejestrację/wskaźniki.
- Tabela metod wirtualnych strumienia pliku: 0x140647d90 (Write = slot 13 = 0x1403506c0).
- Klasy RTTI związane z zapisem: `NuSaveSystem::NuSaveCore`, `d11::SaveDataManager_c`, `d11::Win7SaveDataManager_c`, `ISerialise`, `Serialisable`, `FrameworkSave`.
Stan: funkcja parsująca zawartość zapisu (rekordy 12 B) i funkcja sumy nadal nieznane. Następny krok: zdekompilować metody `NuSaveCore` / `SaveDataManager_c` (adresy z tabel wirtualnych klas) albo pełny eksport `decompile-all` (duży, długi).

#### Ścieżka zapisu/odczytu gry (Ghidra, fakty z dekompilacji; pliki w out/ghidra/*.c)
- `FUN_140563920` = zapis slotu (NuSaveCore, vtable 0x1409378c0, slot +0x88). Kolejność: najpierw blok metadanych z obiektu `+0x220` (stride 0x18 na slot, 0x60 B, nazwa `LHP1MetaData`), potem bufor obrazu pliku z obiektu `+0x118` (`FUN_1405b7c90`, op 3).
- `FUN_140537c60` = odczyt slotu. Bufor z `+0x118` ma nagłówek 0x20 B; odczyt kopiuje dane od offsetu 0x20 i rozmiar = rozmiar − 0x20 (`memcpy` w tej funkcji). Zgodne z formatem Steam (nagłówek 0x20).
- `FUN_1405b78f0` (op 2) i `FUN_1405b7c90` (op 3) to opakowania; oba wywołują `FUN_1405b7da0`, które kopiuje żądanie (0x618 B) do kolejki wątku roboczego.
- `FUN_1404dc6b0` wypełnia żądanie: ścieżka `HP1Slot%d` w `+0x200`, callback `FUN_140541480` w `+0x408`, obiekt w `+0x410`, tekst `LegoHarry1-4` w `+0x418`.
- `FUN_140541480` = automat stanów po zakończeniu operacji (wynik, nie dane).
- Fakt: sumy wewnętrznej nie liczy żadna z powyższych funkcji. Musi ją wypełnić producent bufora `+0x118` (serializacja rekordów), którego jeszcze nie znaleziono.
- Odrzucone kandydaty (nie zapis): `FUN_1404dbac0` (matematyka/kamera), `FUN_1404e08b0`, `FUN_14056d610` (statystyki), `FUN_1405b8770` (adresy hosta).
- Hipoteza (niesprawdzona): producent bufora `+0x118` to funkcja wołana przez vtable NuSaveCore lub SaveDataManager. Z 72 wywołań `call [reg+0x88]` w .text nie zawężono jeszcze kandydata.

#### Autosave w grze, 16.12.2026 18:15:21 (fakty, zapisane z %APPDATA% do saves/)
- Plik: `saves/steam-HP1Slot0-after-autosave-1815`, `saves/steam-LHP1MetaData-after-autosave-1815`.
- Gra sama przepisała `HP1Slot0` (rozmiar 389196 B, bez zmiany rozmiaru) i `LHP1MetaData` (czas 18:15:21). Zapis nastąpił po przejściu do nowego obszaru (Herbologia -> dziedziniec), bez ręcznego zapisu w menu (menu pauzy nie ma opcji zapisu).
- Nagłówek: CRC32 w 0x04 (`0x76ec6a64`) zgadza się z CRC32 payloadu (od 0x20). Kontener jest poprawny.
- Ostatnie 4 B payloadu: `00 00 00 00` (w backupie `90 1d 79 22`). Zgodne z obserwacją w pamięci procesu (bufor zapisu kończy się zerami).
- Różnice względem backupu: 8124 B w zakresie 0x4..0x5f04b (zmiana stanu gry; nie porównywano jeszcze z E1).
- Hipoteza (niesprawdzona): zapis automatyczny nie wylicza wewnętrznej sumy (pole zostaje zerowe); suma może być liczona tylko przy zapisie ręcznym albo w innej ścieżce. Do sprawdzenia porównaniem z zapisem ręcznym.

#### Zapis przy wyjściu do menu głównego, 16.12.2026 18:25:27 (fakty)
- Sekwencja: wyjście z poziomu do hubu (bez zapisu plików), potem menu pauzy -> „Wyjdź z gry” -> „Tak”. Zapis plików nastąpił dopiero przy wyjściu do menu (18:25:27). Kopie: `saves/steam-HP1Slot0-after-exit-menu-1825`, `saves/steam-LHP1MetaData-after-exit-menu-1825`.
- Nagłówek CRC32 (`0x20824da0`) zgadza się z CRC32 payloadu; rozmiar 389196 B.
- Ostatnie 4 B: `00 00 00 00`. Różnice względem autosave z 18:15: 171 B w zakresie 0x4..0x27443.
- Porównanie: zapis z 16:34 (gra, zapis nr 2) miał ostatnie 4 B `90 1d 79 22` (niezerowe). Autosave 18:15 i zapis przy wyjściu 18:25 mają zera. Fakt: sumę zerują zapisy z dzisiejszej sesji, a 16:34 nie. Hipoteza (niesprawdzona): suma jest liczona tylko przy jednej ścieżce zapisu (np. zapis ręczny lub checkpoint); pozostałe ścieżki zostawiają zera.
