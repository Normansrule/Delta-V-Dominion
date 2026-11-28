# Captures the v0.40 README media: the title screen, the pause menu and settings, the new HUD, and the worlds in the
# new look (generated surfaces, grass, world coat, grade). Writes JPEGs and a GIF into docs\media\v040.
#
#   powershell -ExecutionPolicy Bypass -File Scripts\capture_v040.ps1
#   powershell -ExecutionPolicy Bypass -File Scripts\capture_v040.ps1 -Only title,mars_fp
param([string[]]$Only = @())

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Shots = Join-Path $Root "Saved\Screenshots\DVCapture"
$Out = Join-Path $Root "docs\media\v040"
New-Item -ItemType Directory -Force $Out | Out-Null

function Shot([string]$Name, [string]$Map, [string]$Cmds, [float]$Delay, [int]$UI) {
    if ($Only.Count -gt 0 -and $Only -notcontains $Name) { return }
    & (Join-Path $PSScriptRoot "capture_shot.ps1") -Map $Map -Cmds $Cmds -Name "v040_$Name" -Delay $Delay -UI $UI | Out-Host
    $png = Join-Path $Shots "v040_${Name}_0000.png"
    if (Test-Path $png) {
        ffmpeg -y -loglevel error -i $png -q:v 3 (Join-Path $Out "$Name.jpg")
    }
}

function Clip([string]$Name, [string]$Map, [string]$Cmds, [float]$Delay, [int]$Frames, [int]$Fps = 15) {
    if ($Only.Count -gt 0 -and $Only -notcontains $Name) { return }
    & (Join-Path $PSScriptRoot "capture_shot.ps1") -Map $Map -Cmds $Cmds -Name "v040_$Name" -Delay $Delay -UI 0 -Frames $Frames -Fps $Fps | Out-Host
    $filter = "scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
    ffmpeg -y -loglevel error -framerate $Fps -i (Join-Path $Shots "v040_${Name}_%04d.png") -vf $filter -loop 0 (Join-Path $Out "$Name.gif")
}

# The front end.
Shot "title" "/Game/Maps/Galaxy" "" 7 1
Shot "pause" "/Game/Maps/Outpost" "DVMenu 1," 14 1
Shot "settings" "/Game/Maps/Outpost" "DVMenu 2," 14 1

# The HUD, in the field.
Shot "hud_mars" "/Game/Maps/Outpost" "" 16 1
Shot "hud_jungle" "/Game/Maps/Jungle" "" 16 1

# The worlds in the new look (first person, no HUD, and the maps' own showcase cameras).
foreach ($w in @(@("mars", "/Game/Maps/Outpost"), @("jungle", "/Game/Maps/Jungle"), @("glacier", "/Game/Maps/Glacier"),
                 @("kepler", "/Game/Maps/Kepler"), @("ocean", "/Game/Maps/Ocean"), @("proxima", "/Game/Maps/Proxima"),
                 @("crystal", "/Game/Maps/Crystal"), @("barnard", "/Game/Maps/Barnard"), @("gaia", "/Game/Maps/Gaia"),
                 @("hollyhock", "/Game/Maps/Hollyhock"), @("verge", "/Game/Maps/NeonVerge"), @("brass", "/Game/Maps/Brasshaven"))) {
    Shot "$($w[0])_fp" $w[1] "" 16 0
    Shot "$($w[0])_wide" $w[1] "DVShowcase 0," 16 0
}

# Grass in the wind.
Clip "meadow" "/Game/Maps/Kepler" "" 14 45
