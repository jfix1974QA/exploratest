<#
.SYNOPSIS
  Creates an "Exploratest" shortcut on the Windows desktop (and optionally the Start menu).

.DESCRIPTION
  The shortcut runs "node src/cli.ts app" in this project folder: it starts the Exploratest
  web app if it is not already running and opens it in Google Chrome (or, with -Browser default,
  your default browser; if Chrome is not installed it falls back to the default browser). The app runs in
  a minimised window; close that window to stop Exploratest.

.EXAMPLE
  npm run desktop-shortcut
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
$cli = Join-Path $root 'src\cli.ts'
$icon = Join-Path $root 'assets\exploratest.ico'
if (-not (Test-Path $cli)) { throw "Cannot find $cli. Run this script from the Exploratest project." }
if (-not (Test-Path $icon)) { throw "Cannot find $icon. Run 'node scripts/make-icon.ts' first." }

$folders = @([Environment]::GetFolderPath('Desktop'))
if ($StartMenu) { $folders += [Environment]::GetFolderPath('Programs') }

if ($Remove) {
  foreach ($folder in $folders) {
    $lnk = Join-Path $folder 'Exploratest.lnk'
    if (Test-Path $lnk) { Remove-Item $lnk; Write-Output "Removed $lnk" }
  }
  return
}

$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $node) { throw 'Node.js was not found on PATH. Install Node.js 24.2 or later, then run this again.' }
$version = (& $node --version).TrimStart('v').Split('.')
if ([int]$version[0] -lt 24 -or ([int]$version[0] -eq 24 -and [int]$version[1] -lt 2)) {
  throw "Exploratest needs Node.js 24.2 or later (found $(& $node --version))."
}

$shell = New-Object -ComObject WScript.Shell
foreach ($folder in $folders) {
  $lnk = Join-Path $folder 'Exploratest.lnk'
  $shortcut = $shell.CreateShortcut($lnk)
  $shortcut.TargetPath = $node
  $shortcut.Arguments = "`"$cli`" app --port $Port --browser $Browser"
  $shortcut.WorkingDirectory = $root
  $shortcut.IconLocation = "$icon,0"
  $shortcut.WindowStyle = 7  # minimised
  $shortcut.Description = $(if ($Browser -eq 'chrome') { 'Start Exploratest and open it in Google Chrome' } else { 'Start Exploratest and open it in your browser' })
  $shortcut.Save()
  Write-Output "Created $lnk"
}
