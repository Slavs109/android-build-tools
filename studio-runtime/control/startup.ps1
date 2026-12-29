# Install an owner-reviewed snapshot. No registry, service, scheduled task or elevation.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$Revision,
 [switch]$NoLaunch)
$ErrorActionPreference='Stop'
if([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Run as a standard user'}
$base=Join-Path $env:LOCALAPPDATA 'Slavs109'
$target=Join-Path $base 'control'
$link=Join-Path ([Environment]::GetFolderPath('Startup')) 'Slavs109 Studio.lnk'
if((Test-Path $target) -or (Test-Path $link)){throw 'Existing deployment detected. Review and retain it before replacement.'}
$repository=Resolve-Path "$PSScriptRoot\..\.."
if((git -C $repository rev-parse HEAD) -ne $Revision){throw 'Unexpected tools revision'}
$node=(Get-Command node.exe).Source
if($node -ne "$env:ProgramFiles\nodejs\node.exe"){throw 'Review Node path'}
New-Item -ItemType Directory -Force $base|Out-Null
$archive=Join-Path $base "$Revision.zip"
git -C $repository archive --format=zip -o $archive $Revision studio-runtime/control studio-runtime/targets.json
if($LASTEXITCODE){throw 'Cannot archive revision'}
$stage=Join-Path $base $Revision
Expand-Archive -LiteralPath $archive -DestinationPath $stage
Copy-Item "$stage\studio-runtime\control" $target -Recurse
Copy-Item "$stage\studio-runtime\targets.json" $target
Set-Content "$target\revision.txt" -Value $Revision -Encoding ascii
foreach($name in 'server.cjs','service.cjs','actions.cjs','inventory.cjs','monitor.cjs','phone.cjs','app.js','actions.js','lab/lab.js'){
 & $node --check "$target\$name"
 if($LASTEXITCODE){throw "Check $name"}
}
$ws=New-Object -ComObject WScript.Shell
$sc=$ws.CreateShortcut($link)
$sc.TargetPath="$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe"
$sc.WorkingDirectory=$target
$sc.Arguments='-NoProfile -NonInteractive -WindowStyle Hidden -Command "Start-Process -FilePath (Join-Path $env:ProgramFiles ''nodejs\node.exe'') -ArgumentList ''service.cjs'' -WindowStyle Hidden"'
$sc.Description='Slavs109 loopback Studio Control Center'
$sc.Save()
if(!$NoLaunch){Start-Process -FilePath $link -WindowStyle Hidden}
Get-Item -LiteralPath $link|Select-Object FullName