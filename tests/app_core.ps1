# Uruchamiany przez test_app.py: steruje logiką z LHP-Save-Converter.exe na fałszywym APPDATA i wypisuje wyniki jako JSON.
param([string]$Exe, [string]$Saves, [string]$Out)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ($env:APPDATA -notlike '*lhp-test*') { throw 'Test wymaga fałszywego APPDATA' }
[void][Reflection.Assembly]::LoadFrom($Exe)
$none = [LhpKonwerter.Character[]]@()
$now = [datetime]'2026-12-16T20:15:30.123'
$hp1 = [LhpKonwerter.Game]::Years14; $hp2 = [LhpKonwerter.Game]::Years57
function Load($p) { [LhpKonwerter.SaveFile]::Load($p) }
function Put($name, $bytes) { [IO.File]::WriteAllBytes((Join-Path $Out $name), $bytes) }
function Hash($p) { [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($p))) }
function Fails($code) { try { & $code; '' } catch { $_.Exception.GetBaseException().Message } }

$gog1 = Load "$Saves\gog-hp1.sav"; $gog2 = Load "$Saves\gog-hp2.sav"
$steam1 = Load "$Saves\steam-HP1Slot0"; $steam2 = Load "$Saves\steam-HP2Slot1-after-game-save-1933"
$chars = [LhpKonwerter.Character]::LoadAll()
$some = [LhpKonwerter.Character[]]@($chars | Where-Object { $_.Id -in 279, 364, 750 })

Put 'hp1-template' ([LhpKonwerter.SaveFormat]::Convert($gog1, $steam1))
Put 'hp1-default' ([LhpKonwerter.SaveFormat]::Convert($gog1, $null))
Put 'hp2-default' ([LhpKonwerter.SaveFormat]::Convert($gog2, $null))
Put 'hp2-template' ([LhpKonwerter.SaveFormat]::Convert($gog2, $steam2))
Put 'hp2-some' ([LhpKonwerter.SaveFormat]::Edit($hp2, $steam2.Payload, 1234567, $some))
Put 'hp2-all' ([LhpKonwerter.SaveFormat]::Edit($hp2, $steam2.Payload, $null, [LhpKonwerter.Character[]]$chars))
Put 'hp2-same' ([LhpKonwerter.SaveFormat]::Edit($hp2, $steam2.Payload, $null, $none))
Put 'hp1-coins' ([LhpKonwerter.SaveFormat]::Edit($hp1, $steam1.Payload, 999, $none))

$r = [ordered]@{}
$r.found = @([LhpKonwerter.GameFolder]::FindKnown() | ForEach-Object { "$($_.Game.SlotName) $($_.IsOld) $($_.Slot) $($_.Coins)" })
$r.badCoins = Fails { [LhpKonwerter.SaveFormat]::Edit($hp2, $steam2.Payload, 1000000000, $none) }
$r.notSave = Fails { Load $Exe }
$bad = [IO.File]::ReadAllBytes("$Saves\gog-hp2.sav"); $bad[0x5000] = $bad[0x5000] -bxor 1
[IO.File]::WriteAllBytes("$Out\bad", $bad)
$r.damaged = Fails { Load "$Out\bad" }

# Zapis w grze, kopia i cofanie
$dir = [LhpKonwerter.GameFolder]::PathOf($hp2)
function State { (Get-ChildItem $dir | Sort-Object Name | ForEach-Object { $_.Name + ' ' + (Hash $_.FullName) }) -join "`n" }
$before = State
$payload = [LhpKonwerter.GameFolder]::ToSteam($gog2)
$done = [LhpKonwerter.GameFolder]::Install($hp2, $payload, 2, $now)
$r.installed = (Load "$dir\HP2Slot2").Coins
$r.backupSame = ((Get-ChildItem $done.Backup | Sort-Object Name | ForEach-Object { $_.Name + ' ' + (Hash $_.FullName) }) -join "`n") -eq $before
Put 'meta' ([IO.File]::ReadAllBytes("$dir\LHP2MetaData"))
Put 'slot' ([IO.File]::ReadAllBytes("$dir\HP2Slot2"))
[LhpKonwerter.GameFolder]::Undo($done)
$r.undone = (State) -eq $before
$over = [LhpKonwerter.GameFolder]::Install($hp2, $payload, 1, $now)
$r.backupsDiffer = $over.Backup -ne $done.Backup
[LhpKonwerter.GameFolder]::Undo($over)
$r.undoneOverwrite = (State) -eq $before
$late = [LhpKonwerter.GameFolder]::Install($hp2, $payload, 2, $now)
[IO.File]::AppendAllText("$dir\HP2Slot2", 'x')
$r.undoAfterGame = Fails { [LhpKonwerter.GameFolder]::Undo($late) }
Remove-Item "$dir\HP2Slot2"; Copy-Item "$($late.Backup)\LHP2MetaData" "$dir\LHP2MetaData" -Force

# Pusty folder gry i brak listy zapisów
Remove-Item -Recurse -Force ([LhpKonwerter.GameFolder]::PathOf($hp1))
$first = [LhpKonwerter.GameFolder]::Install($hp1, [LhpKonwerter.GameFolder]::ToSteam($gog1), 0, $now)
$r.noBackup = $null -eq $first.Backup
$r.firstFiles = (Get-ChildItem $first.Folder).Name -join ' '
Remove-Item "$dir\LHP2MetaData"
$x = [LhpKonwerter.GameFolder]::Export($hp2, $payload, 3, $now, $Out)
Put 'rebuilt-meta' ([IO.File]::ReadAllBytes("$($x.Folder)\LHP2MetaData"))
$r | ConvertTo-Json
