# Install an owner-reviewed snapshot. -Update adds a release beside the old one and a per-user sign-in task. No elevation.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$Revision,
 [switch]$NoLaunch,[switch]$Update)
$ErrorActionPreference='Stop'
if([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Run as a standard user'}
$base=Join-Path $env:LOCALAPPDATA 'Slavs109'
$target=Join-Path $base 'control'
$link=Join-Path ([Environment]::GetFolderPath('Startup')) 'Slavs109 Studio.lnk'
if(!$Update -and ((Test-Path $target) -or (Test-Path $link))){throw 'Existing deployment detected. Review and retain it before replacement.'}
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
if($Update){
 $previous=if(Test-Path "$base\current.txt"){(Get-Content "$base\current.txt" -Raw).Trim()}else{$target}
 $target="$stage\studio-runtime\control"
 if(Test-Path "$previous\phone-approval.json"){Copy-Item "$previous\phone-approval.json" $target}
}else{Copy-Item "$stage\studio-runtime\control" $target -Recurse}
Copy-Item "$stage\studio-runtime\targets.json" $target
Set-Content "$target\revision.txt" -Value $Revision -Encoding ascii
foreach($name in 'server.cjs','service.cjs','actions.cjs','inventory.cjs','monitor.cjs','phone.cjs','app.js','actions.js','lab/lab.js','agents.js','agents/store.cjs','agents/providers.cjs','agents/gitwork.cjs','agents/runner.cjs','agents/dispatcher.cjs','agents/cli.cjs'){
 & $node --check "$target\$name"
 if($LASTEXITCODE){throw "Check $name"}
}
Set-Content "$base\current.txt" -Value $target -Encoding ascii
$root=if($env:STUDIO_ROOT){$env:STUDIO_ROOT}else{'C:\GameStudio'}
Set-Content "$root\studio.cmd" -Encoding ascii -Value "@`"$node`" `"$target\agents\cli.cjs`" %*"
if($Update){
 # conhost --headless keeps the console hidden while the task still tracks the process.
 $user="$env:USERDOMAIN\$env:USERNAME"
 $action=New-ScheduledTaskAction -Execute "$env:WINDIR\System32\conhost.exe" -Argument "--headless `"$node`" service.cjs" -WorkingDirectory $target
 $trigger=New-ScheduledTaskTrigger -AtLogOn -User $user
 $who=New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
 $set=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
 Register-ScheduledTask -TaskName 'Slavs109 Studio' -Action $action -Trigger $trigger -Principal $who -Settings $set -Force|Out-Null
 if(Test-Path $link){Move-Item $link "$root\Backups\Slavs109 Studio.$(Get-Date -Format yyyyMMddHHmmss).lnk"} # the task replaces it
 if(!$NoLaunch){Start-ScheduledTask -TaskName 'Slavs109 Studio'}
 Get-ScheduledTask -TaskName 'Slavs109 Studio'|Select-Object TaskName,State
 return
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