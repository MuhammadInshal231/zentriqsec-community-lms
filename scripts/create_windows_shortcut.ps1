$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TargetVbs = Join-Path $ProjectRoot "Launch_ZentriqSec_LMS.vbs"
$IconPath = Join-Path $ProjectRoot "logos\app_icon.ico"

$WshShell = New-Object -ComObject WScript.Shell

$DesktopPath = [Environment]::GetFolderPath("Desktop")
$DesktopShortcut = $WshShell.CreateShortcut((Join-Path $DesktopPath "ZentriqSec LMS.lnk"))
$DesktopShortcut.TargetPath = "wscript.exe"
$DesktopShortcut.Arguments = "`"$TargetVbs`""
$DesktopShortcut.WorkingDirectory = $ProjectRoot
$DesktopShortcut.IconLocation = $IconPath
$DesktopShortcut.Save()

$StartMenuPath = [Environment]::GetFolderPath("Programs")
$StartShortcut = $WshShell.CreateShortcut((Join-Path $StartMenuPath "ZentriqSec LMS.lnk"))
$StartShortcut.TargetPath = "wscript.exe"
$StartShortcut.Arguments = "`"$TargetVbs`""
$StartShortcut.WorkingDirectory = $ProjectRoot
$StartShortcut.IconLocation = $IconPath
$StartShortcut.Save()

Write-Host "Created ZentriqSec LMS shortcuts on Desktop and Start Menu."
