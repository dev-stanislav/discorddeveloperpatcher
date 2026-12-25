#!/usr/bin/env pwsh
# Patch the latest Discord Phoenix build via DiscordPhoenixPatcher, then bypass build expiry.
param(
    [string]$PatcherDir = (Split-Path -Parent $PSScriptRoot),
    [string]$BypassDir = $PSScriptRoot
)

Set-Location $PatcherDir
node scripts/patchDesktop.ts --force
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$latest = Get-ChildItem -Path $PatcherDir -Directory -Filter 'discord-phoenix-*' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $latest) { throw "No discord-phoenix-* output directory found in $PatcherDir" }

python (Join-Path $BypassDir 'bypass.py') $latest.FullName
