# Copies the add-on into Minecraft's development folders so the game picks up changes.
# Usage:  .\tools\deploy.ps1            (install into the game)
#         .\tools\deploy.ps1 -Package   (also build EndAdventures.mcaddon to share)
param([switch]$Package)

$root = Split-Path $PSScriptRoot -Parent
$src = Join-Path $root "EndAddon"
$mojang = Join-Path $env:APPDATA "Minecraft Bedrock\Users\Shared\games\com.mojang"

robocopy (Join-Path $src "behavior_pack") (Join-Path $mojang "development_behavior_packs\EndAdventures_BP") /MIR /NJH /NJS /NDL /NFL | Out-Null
robocopy (Join-Path $src "resource_pack") (Join-Path $mojang "development_resource_packs\EndAdventures_RP") /MIR /NJH /NJS /NDL /NFL | Out-Null
Write-Host "Installed into Minecraft. Re-open your world to see changes."

if ($Package) {
    $tmp = Join-Path $env:TEMP "endadv_pack"
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory $tmp | Out-Null
    Copy-Item (Join-Path $src "behavior_pack") (Join-Path $tmp "EndAdventures_BP") -Recurse
    Copy-Item (Join-Path $src "resource_pack") (Join-Path $tmp "EndAdventures_RP") -Recurse
    $zip = Join-Path $root "EndAdventures.zip"
    Compress-Archive -Path "$tmp\*" -DestinationPath $zip -Force
    Move-Item $zip (Join-Path $root "EndAdventures.mcaddon") -Force
    Remove-Item $tmp -Recurse -Force
    Write-Host "Built EndAdventures.mcaddon (double-click it to install on any PC)."
}
exit 0  # robocopy returns 1 for "files copied", which isn't an error
