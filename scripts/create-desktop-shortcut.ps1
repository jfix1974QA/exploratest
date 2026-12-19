<#
.SYNOPSIS
  Creates an "Exploratest" shortcut on the Windows desktop (and optionally the Start menu).

.DESCRIPTION
  The shortcut runs "python -m exploratest app" with the project's virtual environment (.venv): it starts the Exploratest
  web app if it is not already running and opens it in Google Chrome (or, with -Browser default,
  your default browser; if Chrome is not installed it falls back to the default browser). The app runs in
  a minimised window; close that window to stop Exploratest.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/create-desktop-shortcut.ps1
  powershell -ExecutionPolicy Bypass -File scripts/create-desktop-shortcut.ps1 -StartMenu
  powershell -ExecutionPolicy Bypass -File scripts/create-desktop-shortcut.ps1 -Remove
#>
[CmdletBinding()]
param(
  [ValidateRange(1, 65535)][int]$Port = 4500,
  [ValidateSet('chrome', 'default')][string]$Browser = 'chrome',
  [switch]$StartMenu,
  [switch]$Remove
)
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$icon = Join-Path $root 'assets\exploratest.ico'
if (-not (Test-Path (Join-Path $root 'src\exploratest\cli.py'))) { throw "Run this script from the Exploratest project." }
if (-not (Test-Path $icon)) { throw "Cannot find $icon." }

$folders = @([Environment]::GetFolderPath('Desktop'))
if ($StartMenu) { $folders += [Environment]::GetFolderPath('Programs') }

if ($Remove) {
  foreach ($folder in $folders) {
    $lnk = Join-Path $folder 'Exploratest.lnk'
    if (Test-Path $lnk) { Remove-Item $lnk; Write-Output "Removed $lnk" }
  }
  return
}

if (-not (Test-Path $python)) {
  throw "The Python environment is missing. Install uv (https://docs.astral.sh/uv/), run 'uv sync' in $root, then run this again."
}

$shell = New-Object -ComObject WScript.Shell
foreach ($folder in $folders) {
  $lnk = Join-Path $folder 'Exploratest.lnk'
  $shortcut = $shell.CreateShortcut($lnk)
  $shortcut.TargetPath = $python
  $shortcut.Arguments = "-m exploratest app --port $Port --browser $Browser"
  $shortcut.WorkingDirectory = $root
  $shortcut.IconLocation = "$icon,0"
  $shortcut.WindowStyle = 7  # minimised
  $shortcut.Description = $(if ($Browser -eq 'chrome') { 'Start Exploratest and open it in Google Chrome' } else { 'Start Exploratest and open it in your browser' })
  $shortcut.Save()
  Write-Output "Created $lnk"
}
