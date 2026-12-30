# Copies the reviewed tools to a fixed place, adds a "Studio Blender" desktop shortcut and connects Claude Code and Codex.
# Run again to update. Nothing is downloaded and your Blender settings are not changed.
param([string]$Root = 'C:\GameStudio', [string]$Claude, [switch]$NoShortcut)
$ErrorActionPreference = 'Stop'
$to = Join-Path $Root 'Tools\blender-live'
New-Item -ItemType Directory -Force $to, (Join-Path $Root 'Assets\Blender\recipes') | Out-Null
robocopy $PSScriptRoot $to /MIR /XD __pycache__ /NJH /NJS /NFL /NDL /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw 'Copy failed.' }
$python = (python -c 'import sys;print(sys.executable)').Trim()
$server = Join-Path $to 'mcp_server.py'
if (-not $Claude) { $c = Get-Command claude -ErrorAction SilentlyContinue; if ($c) { $Claude = $c.Source } }
$ErrorActionPreference = 'Continue'
if ($Claude) {
  & $Claude mcp get studio-blender *> $null
  if ($LASTEXITCODE) { & $Claude mcp add --scope user studio-blender -- $python $server --agent claude }
} else { 'Claude Code was not found on PATH. Pass -Claude <path to claude.exe>.' }
if (Get-Command codex -ErrorAction SilentlyContinue) {
  codex.cmd mcp get studio-blender *> $null
  if ($LASTEXITCODE) { codex.cmd mcp add studio-blender -- $python $server --agent codex }
} else { 'Codex was not found on PATH.' }
if (-not $NoShortcut) {
  $s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Studio Blender.lnk'))
  $s.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
  $s.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File `"$to\open-blender.ps1`""
  $s.Description = 'Blender with the Studio tab for Claude and Codex'
  $exe = Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" | Select-Object -Last 1
  if ($exe) { $s.IconLocation = $exe.FullName }
  $s.Save()
}
"Installed in $to"
