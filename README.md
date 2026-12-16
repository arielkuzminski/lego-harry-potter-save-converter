# lego-harry-potter-save-converter

Konwersja zapisów z LEGO Harry Potter: Years 1-4 i Years 5-7 (GOG) do LEGO Harry Potter Collection (Steam).

| Gra | Stan |
|---|---|
| Years 1-4 | działa: gra ze Steama wczytała skonwertowany zapis (31,5%, 1 535 470 monet) 16.12.2026 |
| Years 5-7 | działa: gra wczytała i zapisała skonwertowany zapis (7,6%, 506 760 monet) 16.12.2026; własne postacie złożone z części niesprawdzone |

Tylko w kierunku GOG -> Steam. Inne gry LEGO nie są obsługiwane.

## Użycie
    python tools/convert.py saves/gog-hp1.sav --template saves/steam-HP1Slot0 --meta saves/steam-LHP1MetaData --slot 1
    python tools/convert.py saves/gog-hp2.sav --slot 0
    python -m unittest discover -s tests

- Grę konwerter rozpoznaje sam. Wynik trafia do `out/converted`: `HP1Slot<N>` i `LHP1MetaData` albo `HP2Slot<N>` i `LHP2MetaData`. `--slot` liczy od 0, więc 1 to w grze Miejsce 2.
- Years 1-4: `--template` i `--meta` są wymagane i powinny być kopiami **aktualnych** plików z `%APPDATA%\LegoHarry1-4`. Z szablonu pochodzą opcje i liczniki osiągnięć.
- Years 5-7: oba są opcjonalne. Jeśli gra ze Steama ma już zapisy, podaj `--meta`, inaczej znikną ich opisy na liście.

## Wgranie do gry
1. Wyłącz grę i zrób kopię `%APPDATA%\LegoHarry1-4` albo `%APPDATA%\LegoHarry5-7`.
2. Skopiuj tam oba pliki z `out/converted`.
3. Uruchom grę i wczytaj wybrane miejsce. Jeśli Steam zgłosi konflikt chmury, wybierz pliki lokalne.

Zapisy w `saves/` są prywatne i nie trafiają do gita. `docs/format.md` opisuje format.
`tools/lhpsave.py` czyta kontenery, `tools/explore/` to jednorazowe skrypty z analizy.
