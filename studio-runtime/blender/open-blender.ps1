# Opens a visible Blender with the Studio tab. Your normal Blender and its settings are not changed.
param([string]$File)
$exe = Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue |
  Sort-Object { [version]($_.VersionInfo.ProductVersion -replace '[^\d.].*$') } | Select-Object -Last 1
if (-not $exe) { Write-Error 'Blender is not installed in Program Files.'; exit 1 }
$list = @('--python', "`"$PSScriptRoot\startup.py`"")
if ($File) { $list = @("`"$((Resolve-Path $File).Path)`"") + $list }
Start-Process $exe.FullName -ArgumentList $list
