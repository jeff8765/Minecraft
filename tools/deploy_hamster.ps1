# Copies the Hamster Habitat add-on into Minecraft's development folders so the game picks up changes.
# Usage:  .\tools\deploy_hamster.ps1            (install into the game)
#         .\tools\deploy_hamster.ps1 -Package   (also build HamsterHabitat.mcaddon to share)
param([switch]$Package)

$root = Split-Path $PSScriptRoot -Parent
$src = Join-Path $root "HamsterAddon"
$mojang = Join-Path $env:APPDATA "Minecraft Bedrock\Users\Shared\games\com.mojang"

robocopy (Join-Path $src "behavior_pack") (Join-Path $mojang "development_behavior_packs\HamsterHabitat_BP") /MIR /NJH /NJS /NDL /NFL | Out-Null
robocopy (Join-Path $src "resource_pack") (Join-Path $mojang "development_resource_packs\HamsterHabitat_RP") /MIR /NJH /NJS /NDL /NFL | Out-Null
Write-Host "Installed Hamster Habitat into Minecraft. Re-open your world to see changes."
# (the worlds' pack lists name a version; only possible while Minecraft is closed)
python (Join-Path $PSScriptRoot "pack_worlds.py") HamsterHabitat

if ($Package) {
    $tmp = Join-Path $env:TEMP "hamsterhabitat_pack"
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory $tmp | Out-Null
    Copy-Item (Join-Path $src "behavior_pack") (Join-Path $tmp "HamsterHabitat_BP") -Recurse
    Copy-Item (Join-Path $src "resource_pack") (Join-Path $tmp "HamsterHabitat_RP") -Recurse
    $zip = Join-Path $root "HamsterHabitat.zip"
    Compress-Archive -Path "$tmp\*" -DestinationPath $zip -Force
    Move-Item $zip (Join-Path $root "HamsterHabitat.mcaddon") -Force
    Remove-Item $tmp -Recurse -Force
    Write-Host "Built HamsterHabitat.mcaddon (double-click it to install on any PC)."
}
exit 0  # robocopy returns 1 for "files copied", which isn't an error
