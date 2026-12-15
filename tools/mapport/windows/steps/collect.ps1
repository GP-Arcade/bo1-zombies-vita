# COLLECT_FOR_CLAUDE.bat runs this: one zip with the reports, the game's log and the new Vita3K screenshots.
# Reads the paths from settings.bat (passed in as environment variables). Copies only; changes nothing.
$ErrorActionPreference = "Stop"
$tools = Split-Path -Parent $PSScriptRoot
$port = $env:PORT
if (-not $port -or -not (Test-Path -LiteralPath $port)) { Write-Host "Can't find PORT ($port): set PORT in settings.bat"; exit 1 }

$stamp = Get-Date -Format "yyyy-MM-dd_HHmm"
$outDir = Join-Path $port "for_claude"
$stage = Join-Path $outDir ("stage_" + $stamp)
$zip = Join-Path $outDir ("for_claude_" + $stamp + ".zip")
New-Item -ItemType Directory -Force -Path $stage | Out-Null
$found = New-Object System.Collections.Generic.List[string]
$missing = New-Object System.Collections.Generic.List[string]

function Add-One($src, $rel) {
    $dest = Join-Path $stage $rel
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    Copy-Item -LiteralPath $src -Destination $dest -Force
    $found.Add($rel) | Out-Null
}

# the tools version
$ver = Join-Path $tools "TOOLS_VERSION.txt"
if (Test-Path -LiteralPath $ver) { Add-One $ver "TOOLS_VERSION.txt" } else { $missing.Add("TOOLS_VERSION.txt (an old copy of the tools?)") | Out-Null }

# reports anywhere under PORT (small text files with counts, names and positions only)
$names = @("area_report.txt", "props_report.txt", "check_report.txt", "material_numbers.txt", "textures_report.txt",
           "report.txt", "survey.txt", "props_list.txt", "props_debug.txt", "top_view.png",
           "script_report.txt", "script_report_patch.txt", "patch_report.txt", "edited_scripts.txt", "edited_scripts_patch.txt")
$skip = [regex]::Escape($outDir)
Get-ChildItem -LiteralPath $port -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $names -contains $_.Name -and $_.FullName -notmatch "^$skip" } |
    ForEach-Object { Add-One $_.FullName ("reports\" + $_.FullName.Substring($port.TrimEnd('\').Length + 1)) }
foreach ($n in @("area_report.txt", "check_report.txt")) {
    if (-not ($found | Where-Object { $_ -like "*\$n" })) { $missing.Add("$n (run step 3)") | Out-Null }
}

# when the zone was last built: screenshots after that are the new ones
$zone = Join-Path $port "town\zombie_cod5_prototype.ff"
if (Test-Path -LiteralPath $zone) { $since = (Get-Item -LiteralPath $zone).LastWriteTime } else { $since = (Get-Date).AddHours(-24) }

# the game's log
$log = $env:GAME_LOG
if (-not $log -and $env:ZONE_DEST) { $log = Join-Path (Split-Path -Parent (Split-Path -Parent $env:ZONE_DEST)) "bo1_vita.log" }
if ($log -and (Test-Path -LiteralPath $log)) {
    Add-One $log "bo1_vita.log"
    if ((Get-Item -LiteralPath $log).LastWriteTime -lt $since) { $missing.Add("bo1_vita.log is older than the last build: was the game run after step 3?") | Out-Null }
} else { $missing.Add("bo1_vita.log (looked at $log; set GAME_LOG in settings.bat)") | Out-Null }

# Vita3K screenshots taken since the build
$dirs = @()
if ($env:VITA3K_SCREENSHOTS) { $dirs += $env:VITA3K_SCREENSHOTS }
if ($env:VITA3K_FOLDER) { $dirs += (Join-Path $env:VITA3K_FOLDER "screenshots") }
if ($env:APPDATA) { $dirs += (Join-Path $env:APPDATA "Vita3K\Vita3K\screenshots") }
$shots = @()
foreach ($d in $dirs) {
    if (Test-Path -LiteralPath $d) {
        $shots += Get-ChildItem -LiteralPath $d -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { @(".jpg", ".jpeg", ".png") -contains $_.Extension.ToLower() -and $_.LastWriteTime -gt $since }
    }
}
$shots = $shots | Sort-Object FullName -Unique | Sort-Object LastWriteTime | Select-Object -Last 40
$k = 0
foreach ($s in $shots) { $k++; Add-One $s.FullName ("screenshots\{0:D2}_{1}" -f $k, $s.Name) }
if ($k -eq 0) { $missing.Add("no Vita3K screenshots newer than the last build (looked in: " + ($dirs -join "; ") + "; set VITA3K_FOLDER in settings.bat)") | Out-Null }

# what went in
$sum = @("for_claude zip made $(Get-Date -Format 'yyyy-MM-dd HH:mm')", "zone built: $since", "", "in this zip:") +
       ($found | ForEach-Object { "  $_" }) + @("", "not found:") + ($missing | ForEach-Object { "  $_" })
Set-Content -LiteralPath (Join-Path $stage "summary.txt") -Value $sum -Encoding UTF8
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip -Force
Remove-Item -LiteralPath $stage -Recurse -Force
Write-Host ""
Write-Host ("Collected {0} files ({1} screenshots) into:" -f $found.Count, $k)
Write-Host "  $zip"
foreach ($m in $missing) { Write-Host "  not found: $m" }
Write-Host "Send me that zip."
Start-Process explorer.exe -ArgumentList "/select,`"$zip`""
exit 0
