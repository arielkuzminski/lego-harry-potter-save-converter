# Przechodzi przez wszystkie kroki okna poza ekranem i zapisuje obrazki. Wymaga fałszywego APPDATA.
param([string]$Exe, [string]$Saves, [string]$Out)
$ErrorActionPreference = 'Stop'
if ($env:APPDATA -notlike '*lhp-test*') { throw 'Test wymaga fałszywego APPDATA' }
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
[void][Reflection.Assembly]::LoadFrom($Exe)
[Threading.SynchronizationContext]::SetSynchronizationContext((New-Object Windows.Threading.DispatcherSynchronizationContext))
$w = New-Object LhpKonwerter.MainWindow
$w.WindowStartupLocation = 'Manual'; $w.Left = -4000; $w.Top = -4000; $w.ShowActivated = $false; $w.ShowInTaskbar = $false
$w.Show()
function Pump { $w.Dispatcher.Invoke([action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle) }
function Wait($task) { while (-not $task.IsCompleted) { Pump; Start-Sleep -Milliseconds 10 }; if ($task.IsFaulted) { throw $task.Exception }; Pump }
function Shot($name) {
    Pump
    $root = $w.Content
    $v = New-Object Windows.Media.DrawingVisual; $dc = $v.RenderOpen()
    $rect = New-Object Windows.Rect 0, 0, $root.ActualWidth, $root.ActualHeight
    $dc.DrawRectangle([Windows.Media.Brushes]::White, $null, $rect)
    $brush = New-Object Windows.Media.VisualBrush $root; $brush.ViewboxUnits = 'Absolute'; $brush.Viewbox = $rect
    $dc.DrawRectangle($brush, $null, $rect); $dc.Close()
    $b = New-Object Windows.Media.Imaging.RenderTargetBitmap ([int]($root.ActualWidth * 1.5)), ([int]($root.ActualHeight * 1.5)), 144, 144, ([Windows.Media.PixelFormats]::Pbgra32)
    $b.Render($v)
    $e = New-Object Windows.Media.Imaging.PngBitmapEncoder; $e.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($b))
    $f = [IO.File]::Create("$Out\$name.png"); $e.Save($f); $f.Close()
}
function El($n) { $w.FindName($n) }
Wait $w.FindSaves(); Shot '1-wybor'
Wait $w.OpenPaths(@($Exe)); Shot '1-blad'
Wait $w.OpenPaths(@("$Saves\gog-hp1.sav")); Shot '2-lata14'
Wait $w.OpenPaths(@("$Saves\gog-hp2.sav")); Shot '2-zmiany'
(El 'CoinsCheck').IsChecked = $true; (El 'CoinsBox').Text = '5 000 000'; (El 'CharacterList').ItemsSource | Where-Object { $_.Character.Id -in 443, 543 } | ForEach-Object { $_.Picked = $true }
(El 'SomeCharacters').IsChecked = $true; (El 'SearchBox').Text = 'luna'
Shot '2-postacie'
(El 'CoinsBox').Text = 'abc'; Wait $w.Next(); Shot '2-zle-monety'
(El 'CoinsBox').Text = '5000000'; (El 'CharacterList').Items[1].Picked = $true; Wait $w.Next(); (El 'EditPage').ScrollToEnd(); Shot '2-zgoda'
if ((El 'SlotPage').IsVisible) { throw 'Krok 3 bez zgody' }
(El 'AchievementsOk').IsChecked = $true; Wait $w.Next(); Shot '3-miejsce'
(El 'SlotList').ItemsSource[0].Chosen = $false; (El 'SlotList').ItemsSource[1].Chosen = $true
Wait $w.SaveToGame(); Shot '4-gotowe'
Wait $w.UndoLast(); Shot '4-cofniete'
Wait $w.OpenPaths(@("$env:APPDATA\LegoHarry5-7\HP2Slot1")); Wait $w.Next(); Shot '3-zastap'
Wait $w.ExportTo($Out); Shot '4-folder'
$w.Close()
