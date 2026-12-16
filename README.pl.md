<div align="center">

[English](README.md) | **Polski**

<img src="docs/img/logo.png" width="120" alt="Logo: żółty klocek ze strzałką">

# Konwerter zapisów LEGO Harry Potter

**Przenieś swój postęp ze starej wersji gry do LEGO Harry Potter Collection na Steamie.**<br>
Lata 1–4 i lata 5–7. Bez terminala, bez instalacji, z automatyczną kopią zapasową.

[![Wersja](https://img.shields.io/github/v/release/arielkuzminski/lego-harry-potter-save-converter?label=wersja&color=F6BC25)](https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases/latest)
[![Pobrania](https://img.shields.io/github/downloads/arielkuzminski/lego-harry-potter-save-converter/total?label=pobrania&color=2B7549)](https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases)
![Windows 10 i 11](https://img.shields.io/badge/Windows-10%20i%2011-234A86)
![Rozmiar: ok. 105 KB](https://img.shields.io/badge/rozmiar-ok.%20105%20KB-8E1F2F)

<a href="https://github.com/arielkuzminski/lego-harry-potter-save-converter/releases/latest/download/LHP-Save-Converter.exe"><img src="docs/img/pl/download.png" width="400" alt="Pobierz program: Windows 10 i 11, plik .exe, bez instalacji"></a>

Kliknij żółty klocek, a plik `LHP-Save-Converter.exe` zacznie się pobierać.

</div>

## 🚀 Jak zacząć

1. **Pobierz** program żółtym przyciskiem powyżej.
2. **Zamknij grę**, jeśli jest włączona.
3. **Uruchom** pobrany plik `LHP-Save-Converter.exe` dwuklikiem.
4. **Kliknij swój zapis** i idź za wskazówkami na ekranie.

> [!NOTE]
> **Windows pokazuje niebieskie okno „System Windows ochronił ten komputer”?**
> Kliknij **Więcej informacji**, a potem **Uruchom mimo to**. Okno się pojawia, bo program nie ma płatnego podpisu cyfrowego. Cały kod możesz obejrzeć w tym repozytorium.

## 🧱 Trzy kroki i gotowe

| 1. Wybierz zapis | 2. Zmień, co chcesz | 3. Wskaż miejsce w grze |
|:---:|:---:|:---:|
| <img src="docs/img/pl/step-1.png" alt="Lista znalezionych zapisów w postaci klocków"> | <img src="docs/img/pl/step-2.png" alt="Ustawianie monet i wybór postaci"> | <img src="docs/img/pl/step-3.png" alt="Wybór jednego z czterech miejsc na zapis"> |
| Program sam znajduje zapisy. Możesz też przeciągnąć plik albo folder na okno. | Monety i postacie są opcjonalne. Jeśli tylko przenosisz zapis, kliknij „Dalej”. | Widzisz, co jest na każdym miejscu, więc nic nie nadpiszesz przez pomyłkę. |

## ✨ Co potrafi

| | Lata 1–4 | Lata 5–7 |
|---|:---:|:---:|
| Przenoszenie postępu do Collection | ✅ | ✅ |
| Zmiana liczby monet | 🧪 | ✅ |
| Odblokowanie postaci: wybranych albo wszystkich 223 | ➖ | ✅ |
| Kopia zapasowa przed każdą zmianą w grze | ✅ | ✅ |
| Cofnięcie zmiany jednym przyciskiem | ✅ | ✅ |

✅ działa, 🧪 gotowe, ale jeszcze niesprawdzone w grze, ➖ jeszcze nie ma

Lata 1–4 zostały sprawdzone u osoby, która miała już jakiś zapis w Collection. Jeśli nie masz żadnego, program też przeniesie postęp, ale tego wariantu nikt jeszcze nie sprawdził w grze.

> [!WARNING]
> **Odblokowanie postaci może od razu przyznać osiągnięcia na Steamie.** Cofnięcie zmiany ani skasowanie zapisu ich nie zabierze. Jeśli chcesz zdobyć je samodzielnie, zostaw postacie bez zmian.

## ❓ Pytania i odpowiedzi

<details>
<summary><b>W jakim języku jest program?</b></summary>

Po polsku i angielsku. Na polskim Windowsie startuje po polsku. Język zmienisz w prawym górnym rogu.
</details>

<details>
<summary><b>Czy mogę stracić swój zapis?</b></summary>

Przed każdą zmianą w grze program kopiuje wszystkie jej zapisy do folderu `Dokumenty\LEGO Harry Potter - kopie zapisów`. Stary zapis, z którego przenosisz postęp, zostaje nietknięty.

Żeby wrócić do poprzedniego stanu, kliknij „Cofnij tę zmianę” albo skopiuj pliki z kopii do folderu gry.
</details>

<details>
<summary><b>Program nie znalazł mojego zapisu. Co robić?</b></summary>

Przeciągnij plik lub cały folder na okno programu albo kliknij „Wybierz folder…”. Zapisy zwykle leżą tutaj (wklej ścieżkę w pasek adresu Eksploratora):

| Gra | Folder |
|---|---|
| Stara wersja (GOG) | `%APPDATA%\WB Games` |
| Collection, lata 1–4 | `%APPDATA%\LegoHarry1-4` |
| Collection, lata 5–7 | `%APPDATA%\LegoHarry5-7` |
</details>

<details>
<summary><b>Ustawiłem monety, a gra pokazuje mniej</b></summary>

W trakcie poziomu gra pokazuje tylko monety zebrane w tym poziomie. Cała suma jest liczona osobno i nie ginie.
</details>

<details>
<summary><b>Steam pyta o konflikt zapisów w chmurze</b></summary>

Wybierz pliki z tego komputera. Wersja z chmury jest starsza i nadpisałaby przeniesiony zapis.
</details>

<details>
<summary><b>Program pisze, że gra jest włączona</b></summary>

Zamknij grę całkowicie i spróbuj jeszcze raz. Włączona gra mogłaby nadpisać nowy zapis.
</details>

<details>
<summary><b>Z której starej wersji gry mogę przenieść zapis?</b></summary>

Sprawdzona jest wersja z GOG. Starsze wydania na PC (płyta, dawny Steam) mogą używać tego samego formatu, ale nie były testowane. Program sprawdza plik przed przeniesieniem i odrzuca taki, którego nie rozpoznaje.

Zapisy z konsol, inne gry LEGO i przenoszenie z Collection do starej wersji nie są obsługiwane.
</details>

<details>
<summary><b>Coś nie działa</b></summary>

[Zgłoś problem](https://github.com/arielkuzminski/lego-harry-potter-save-converter/issues/new). Napisz, która to gra (lata 1–4 czy 5–7), w którym kroku pojawił się kłopot i co pokazał program. Zrzut ekranu bardzo pomaga.
</details>

## 🛠️ Dla programistów

<details>
<summary><b>Co jest w repozytorium</b></summary>

| Folder | Zawartość |
|---|---|
| `app/` | program z okienkiem: C#, WPF, .NET Framework 4.7.2 (wbudowany w Windows 10 od wersji 1803 i w Windows 11) |
| `tools/` | konwerter i edytor w Pythonie, bez dodatkowych bibliotek |
| `tests/` | testy; sprawdzają też, że oba konwertery dają identyczny wynik |
| `docs/format.md` | opis formatu zapisów: co jest faktem, a co hipotezą |

`tools/explore/` to jednorazowe skrypty z analizy formatu.
</details>

<details>
<summary><b>Budowanie i testy</b></summary>

Potrzebny jest .NET SDK i Python 3.10 lub nowszy.

```
dotnet build app -c Release
python -m unittest discover -s tests
```

Program powstaje w `app/bin/Release/net472`. Większość testów potrzebuje prywatnych zapisów w `saves/`, których nie ma w repozytorium. Bez nich zostaną pominięte.
</details>

<details>
<summary><b>Użycie z terminala</b></summary>

```
python tools/convert.py saves/gog-hp1.sav --template saves/steam-HP1Slot0 --meta saves/steam-LHP1MetaData --slot 1
python tools/convert.py saves/gog-hp2.sav --slot 0
python tools/edit.py kopia/HP2Slot0 --list
python tools/edit.py kopia/HP2Slot0 --coins 1000000 --unlock DRACOMALFOY Dobby --meta kopia/LHP2MetaData --slot 0
```

- `--slot` liczy od 0, więc 1 to w grze Miejsce 2.
- `--meta` to kopia aktualnej listy zapisów gry. Bez niej znikną z listy opisy pozostałych miejsc.
- `--template` to dowolny zapis Steam tej samej gry. Pochodzą z niego opcje i (w latach 1–4) liczniki osiągnięć.
- `edit.py` działa tylko z latami 5–7. `--unlock all` odblokowuje wszystkie postacie.
- Narzędzia nie zapisują w folderach gry. Wynik trafia do `out/`.
</details>

---

<div align="center">
<sub>Kod na <a href="LICENSE">licencji MIT</a>.<br>
Nieoficjalny projekt fanowski, niezwiązany z LEGO Group, Warner Bros. Games ani TT Games.<br>
LEGO i Harry Potter to znaki towarowe swoich właścicieli. Repozytorium nie zawiera plików gry.</sub>
</div>
