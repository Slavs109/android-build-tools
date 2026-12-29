param(
 [ValidateSet('list','sync','branch','doctor','android','godot','start','stop','install','inspect','verify','qa','audit','prepare')]
 [string]$Action='list',[string]$Project='Sodoku',[string]$Branch,[string]$Apk,
 [string]$Package='com.example.sudoku',[string]$Serial='emulator-5554',
 [string]$Preset,[string]$Signer,[string]$Root='C:\GameStudio'
)
$ErrorActionPreference='Stop'
if($Project -notmatch '^[\w.-]+$' -or $Project -match '^\.' -or $Package -notmatch '^[\w.]+$' -or $Serial -notmatch '^emulator-\d+$'){throw 'Invalid project, package or serial'}
$repo="$Root\Repositories\$Project"
$sdk=if($env:ANDROID_HOME){$env:ANDROID_HOME}else{"$env:LOCALAPPDATA\Android\Sdk"}
$adb="$sdk\platform-tools\adb.exe"
$emu="$sdk\emulator\emulator.exe"
$bt=(Get-ChildItem "$sdk\build-tools" -Directory|Where-Object Name -Match '^\d+\.\d+\.\d+$'|Sort-Object {[version]$_.Name} -Descending|Select-Object -First 1).FullName
$godot=(Get-Command godot -ErrorAction Ignore).Source
if(!$godot){$godot=(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Godot*\*console.exe" -ErrorAction Ignore|Select-Object -First 1).FullName}
$id="$Project-$(Get-Date -Format yyyyMMddHHmmssfff)-$Action"
$log="$Root\Logs\$id.log"
function Invoke-Checked($program,[string[]]$arguments){
 $ErrorActionPreference="Continue"
 & $program @arguments 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log -Append
 if($LASTEXITCODE){throw "$program exited $LASTEXITCODE"}
 if($program -eq $adb -and (Test-Path $log) -and (Select-String -Path $log -Pattern '^Error:|^Failure \[')){throw 'Android command reported an error'}
}
function Confirm-Device {
 $name=& $adb -s $Serial emu avd name
 if($name[0] -ne 'Studio_API35' -or (& $adb -s $Serial shell getprop sys.boot_completed) -ne '1'){throw 'Expected booted Studio_API35'}
}
function Test-Package {
 if(!$Apk){$script:Apk=(Get-ChildItem app\build\outputs\apk\debug\*.apk|Sort-Object LastWriteTime -Descending|Select-Object -First 1).FullName}
 if(!$Apk -or !(Test-Path -LiteralPath $Apk)){throw 'Provide -Apk'}
 Invoke-Checked "$bt\apksigner.bat" @('verify','--verbose','--print-certs',$Apk)
 Invoke-Checked "$bt\zipalign.exe" @('-c','4',$Apk)
 Invoke-Checked "$bt\aapt.exe" @('dump','permissions',$Apk)
 $script:meta=& "$bt\aapt.exe" dump badging $Apk
 if($LASTEXITCODE -or !$meta[0].StartsWith("package: name='$Package'")){throw 'Check package ID'}
 $meta[0]|Tee-Object -FilePath $log -Append
 (Get-FileHash -LiteralPath $Apk).Hash|Tee-Object -FilePath $log -Append
}
if($Action -eq 'list'){
 Get-ChildItem "$Root\Repositories" -Directory|ForEach-Object{if(Test-Path "$($_.FullName)\.git"){ $_.Name;git -C $_.FullName status -sb }}
 return
}
Push-Location -LiteralPath $repo
$run=[ordered]@{id=$id;project=$Project;action=$Action;date=(Get-Date).ToUniversalTime().ToString('o');branch=(git branch --show-current);commit=(git rev-parse HEAD);dirty=[bool](git status --porcelain --untracked-files=no);status='running'}
function Write-Run {$run|ConvertTo-Json|Set-Content "$Root\Logs\$id.json" -Encoding UTF8}
Write-Run
try {
 switch($Action){
 'doctor' {
  foreach($cmd in 'git','java','javac','gradle','node','gh'){(Get-Command $cmd).Source|Tee-Object -FilePath $log -Append}
  foreach($item in $emu,$adb,"$bt\apksigner.bat","$sdk\platforms\android-35\android.jar",$godot){if(!$item -or !(Test-Path $item)){throw "Missing dependency $item"}}
  Invoke-Checked $godot @('--version')
  Invoke-Checked 'java' @('--version')
 }
 'sync' {
  if(!$run.branch -or $run.branch -in 'main','master' -or (git status --porcelain --untracked-files=no)){throw 'Requires a clean development branch'}
  Invoke-Checked git @('fetch','origin')
  Invoke-Checked git @('merge','--ff-only',"origin/$($run.branch)")
 }
 'branch' {
  if(!$Branch -or $Branch -in 'main','master' -or $Branch.StartsWith('-')){throw 'Specify a development branch'}
  Invoke-Checked git @('check-ref-format','--branch',$Branch)
  git show-ref --verify --quiet "refs/heads/$Branch"
  if($LASTEXITCODE){Invoke-Checked git @('switch','-c',$Branch)}else{Invoke-Checked git @('switch',$Branch)}
 }
 'android' {
  $tasks=@('--max-workers=2','testDebugUnitTest','lintDebug','assembleDebug')
  try {Invoke-Checked gradle $tasks}
  catch {
   if(!(Select-String -LiteralPath $log -Pattern 'daemon disappeared|Could not connect to the Gradle daemon')){throw}
   $run.recovery='Retry once without daemon, one worker'
   Invoke-Checked gradle @('--no-daemon','--max-workers=1','testDebugUnitTest','lintDebug','assembleDebug')
  }
 }
 'qa' {Invoke-Checked node @('tests/local-qa.cjs',"$Root\Logs\$id")}
 'godot' {
  if(!(Test-Path project.godot)){throw 'No project.godot'}
  Invoke-Checked $godot @('--headless','--path','.','--import')
  if($Preset){Invoke-Checked $godot @('--headless','--path','.','--export-debug',$Preset,"$Root\Builds\$id.apk")}
 }
 'start' {
  if(!(& $adb devices|Select-String "^$Serial\s")){
   $port=$Serial.Split('-')[1]
   Start-Process $emu "-avd Studio_API35 -port $port -no-window -no-audio -no-snapshot-save -cores 2" -WindowStyle Hidden
  }
  for($i=0;$i -lt 90;$i++){
   if((& $adb devices|Select-String "^$Serial\s+device") -and (& $adb -s $Serial shell getprop sys.boot_completed) -eq '1'){break}
   if($i -eq 45){& $adb -s $Serial reconnect offline}
   Start-Sleep 4
  }
  Confirm-Device
 }
 'stop' {Confirm-Device;Invoke-Checked $adb @('-s',$Serial,'emu','kill')}
 'verify' {Test-Package}
 'install' {
  Confirm-Device
  Test-Package
  Invoke-Checked $adb @('-s',$Serial,'install','-r',$Apk)
  $launch=($meta|Where-Object {$_ -like 'launchable-activity:*'}|Select-Object -First 1)
  if($launch -notmatch "^launchable-activity: name='([a-zA-Z0-9_.]+)'"){throw 'Missing launcher activity'}
  Invoke-Checked $adb @('-s',$Serial,'shell','am','start','-W','-n',"$Package/$($Matches[1])")
  Start-Sleep -Seconds 8
  $appPid=& $adb -s $Serial shell pidof -s $Package
  if(!$appPid -or !(& $adb -s $Serial shell dumpsys window|Select-String "mCurrentFocus=.* $([regex]::Escape($Package))/")){
   throw 'Application did not remain in foreground. Inspect logcat crash buffer.'
  }
  Invoke-Checked $adb @('-s',$Serial,'logcat','-d',"--pid=$appPid",'*:E')
 }
 'inspect' {
  Confirm-Device
  $appPid=& $adb -s $Serial shell pidof -s $Package
  if(!$appPid -or !(& $adb -s $Serial shell dumpsys window|Select-String "mCurrentFocus=.* $([regex]::Escape($Package))/")){throw 'App not foreground'}
  $shot="$Root\Previews\$id.png"
  Invoke-Checked $adb @('-s',$Serial,'shell','screencap','-p',"/data/local/tmp/$id.png")
  Invoke-Checked $adb @('-s',$Serial,'pull',"/data/local/tmp/$id.png",$shot)
  Invoke-Checked $adb @('-s',$Serial,'shell','rm',"/data/local/tmp/$id.png")
  foreach($kind in 'gfxinfo','meminfo'){Invoke-Checked $adb @('-s',$Serial,'shell','dumpsys',$kind,$Package)}
  Invoke-Checked $adb @('-s',$Serial,'logcat','-d',"--pid=$appPid",'*:E')
  if(Select-String -Path $log -Pattern 'FATAL EXCEPTION|Fatal signal'){throw 'Fatal event in process log'}
 }
 'audit' {
  Test-Package
  Invoke-Checked git @('diff','--check')
  if(git ls-files '*.jks' '*.keystore' '*.p12' '*.pem' 'local.properties' '.env'){throw 'Review tracked sensitive files'}
  if(Test-Path package-lock.json){Invoke-Checked npm.cmd @('audit','--offline')}
 }
 'prepare' {
  Test-Package
  if($Signer -notmatch '^[a-f0-9]{64}$' -or !(Select-String -Path $log -Pattern "Signer #1 certificate SHA-256 digest: $Signer$") -or ($meta -match 'application-debuggable|Android Debug') -or (Select-String -Path $log -Pattern 'Android Debug')){throw 'Expected production digest and non-debug APK'}
  Copy-Item -LiteralPath $Apk -Destination "$Root\Builds\$id-candidate.apk"
 }
 }
 if(Test-Path $log){
  $run.signals=@(Select-String -LiteralPath $log -Pattern 'FATAL EXCEPTION|^FAILURE:|^ERROR| E [a-zA-Z0-9_.]+ *:|deprecated API|testDebugUnitTest NO-SOURCE' | ForEach-Object LineNumber)
 }
 $run.status='passed'
}catch{$run.status='failed';$_.Exception.Message|Out-File $log -Append;throw}
finally{Write-Run;Pop-Location}