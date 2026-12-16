# lego-harry-potter-save-converter

Konwersja zapisu z LEGO Harry Potter: Years 1-4 (GOG, 2010) do LEGO Harry Potter Collection (Steam).

**Stan:** działa. Gra ze Steama wczytała skonwertowany zapis (31,5%, 1 535 470 monet) 16.12.2026.
Tylko Years 1-4 i tylko w kierunku GOG -> Steam. Years 5-7 i inne gry LEGO nie są obsługiwane.

## Użycie
    python tools/convert.py saves/gog-hp1.sav --template saves/steam-HP1Slot0 --meta saves/steam-LHP1MetaData --slot 1
    python -m unittest discover -s tests

- Wynik: `out/converted/HP1Slot1` i `out/converted/LHP1MetaData`. `--slot` liczy od 0, więc 1 to w grze Miejsce 2.
- `--template` i `--meta` powinny być kopiami **aktualnych** plików z `%APPDATA%\LegoHarry1-4`. Z szablonu pochodzą opcje i liczniki osiągnięć.

## Wgranie do gry
1. Wyłącz grę i zrób kopię `%APPDATA%\LegoHarry1-4`.
2. Skopiuj tam oba pliki z `out/converted`.
3. Uruchom grę i wczytaj Miejsce 2. Jeśli Steam zgłosi konflikt chmury, wybierz pliki lokalne.

Zapisy w `saves/` są prywatne i nie trafiają do gita. `docs/format.md` opisuje format.
`tools/lhpsave.py` czyta kontenery, `tools/explore/` to jednorazowe skrypty z analizy.
