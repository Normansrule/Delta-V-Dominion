param([string]$Map, [string]$Cmds, [string]$Name, [int]$Frames = 1, [int]$Fps = 0, [float]$Delay = 6, [int]$UI = 1, [float]$Interval = 0, [switch]$Sound)
# In-engine capture without touching saves: runs the editor in -game mode off-screen, executes console commands, and
# writes Saved/Screenshots/DVCapture/<Name>_NNNN.png via the DVCapture command. Fps > 0 = fixed-step clip.
# Example: .\Scripts\capture_shot.ps1 -Map "/Game/Maps/Outpost?mission=4" -Cmds "DVStorm 1," -Name storm -Delay 12
$root = Split-Path -Parent $PSScriptRoot
$ShotDir = "$root\Saved\Screenshots\DVCapture"
Get-ChildItem $ShotDir -Filter "${Name}_*.png" -ErrorAction SilentlyContinue | Remove-Item
$extra = if ($Fps -gt 0) { "-BENCHMARK -FPS=$Fps" } else { "" }
$audio = if ($Sound) { "" } else { "-nosound" }
$last = "{0}\{1}_{2:D4}.png" -f $ShotDir, $Name, ($Frames - 1)
$cmdline = "`"$root\DeltaVDominion.uproject`" $Map -game -RenderOffScreen -windowed -ResX=1280 -ResY=720 $audio -unattended -DVQuitAfterCapture $extra `"-ExecCmds=${Cmds}DVCapture $Name $Frames $Interval $Delay $UI`""
$p = Start-Process "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList $cmdline -PassThru
for ($i = 0; $i -lt 500 -and -not (Test-Path $last) -and -not $p.HasExited; $i++) { Start-Sleep 1 }
Start-Sleep 2
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
"$Name : " + (Get-ChildItem $ShotDir -Filter "${Name}_*.png" -ErrorAction SilentlyContinue).Count + " frames"
