# Run only reviewed, trusted, single-module Groovy Android projects.
param([string]$Root='C:\GameStudio',[string]$Project='Sodoku',[string]$Package='com.example.sudoku',
 [string]$Serial='emulator-5554',[switch]$BuildOnly)
$ErrorActionPreference='Stop'
if($Project -notmatch '^[\w-]+$' -or $Package -notmatch '^[\w.]+$' -or $Serial -notmatch '^emulator-\d+$'){throw 'Invalid target'}
$repo="$Root\Repositories\$Project"
$id="$Project-$(Get-Date -Format yyyyMMddHHmmssfff)-device"
$work="$Root\Cache\$id"
$out="$Root\Logs\$id"
$run=[ordered]@{id=$id;project=$Project;commit=(git -C $repo rev-parse HEAD);branch=(git -C $repo branch --show-current);date=(Get-Date).ToUniversalTime().ToString('o');action='device';status='running'}
function Save-Result {$run|ConvertTo-Json|Set-Content "$out.json" -Encoding UTF8}
New-Item -ItemType Directory $out,$work|Out-Null
Save-Result
Push-Location $work
try {
 git -C $repo archive --format=zip -o "$work\source.zip" $run.commit
 if($LASTEXITCODE){throw 'Archive failed'}
 tar -xf source.zip
 if($LASTEXITCODE){throw 'Extraction failed'}
 $qa="$Package.studioqa"
 Add-Content app/build.gradle ([Environment]::NewLine+"android.buildTypes.debug.applicationIdSuffix = '.studioqa'")
 $flows=Get-ChildItem .maestro -File -Filter *.yaml
 if(!$flows){throw 'No test flows'}
 New-Item -ItemType Directory "$out\flows"|Out-Null
 foreach($flow in $flows){
  $text=[IO.File]::ReadAllText($flow.FullName)
  if(($text -split '\r?\n')[0] -ne "appId: $Package" -or ([regex]::Matches($text,'appId:')).Count -ne 1 -or $text.Substring(7+$Package.Length).Contains($Package) -or $text -match '(?m)^\s*-\s*(runScript|evalScript|openLink):'){throw 'Review flow scope'}
  [IO.File]::WriteAllText("$out\flows\$($flow.Name)",$text.Replace("appId: $Package","appId: $qa"))
 }
 gradle assembleDebug --max-workers=2 | Out-File "$out\compile.log"
 if($LASTEXITCODE){throw 'Isolated build failed'}
 $apk=Get-ChildItem app/build/outputs/apk/debug/*.apk
 $meta=Get-Content app/build/outputs/apk/debug/output-metadata.json -Raw|ConvertFrom-Json
 if($meta.applicationId -ne $qa -or @($apk).Count -ne 1){throw 'Isolation check failed'}
 if($BuildOnly){$run.action='deviceBuild';$run.status='passed';return}
 $avd=adb -s $Serial emu avd name
 if($avd[0] -ne 'Studio_API35'){throw 'Wrong AVD'}
 adb -s $Serial install -r $apk.FullName
 if($LASTEXITCODE){throw 'QA install failed'}
 $env:MAESTRO_CLI_NO_ANALYTICS='1'
 $env:MAESTRO_CLI_ANALYSIS_NOTIFICATION_DISABLED='true'
 $env:MAESTRO_DRIVER_STARTUP_TIMEOUT='180000'
 & "$Root\Tools\maestro\bin\maestro.bat" --device $Serial test "$out\flows" --format junit --output "$out\results.xml" --test-output-dir $out | Out-File "$out\maestro.log"
 if($LASTEXITCODE -or !(Test-Path "$out\results.xml")){throw 'Inspect Maestro report'}
 $run.status='passed'
}catch{$run.status='failed';$_.Exception.Message|Out-File "$out.log";throw}
finally{
 Save-Result
 Pop-Location
 Get-ChildItem $out -Recurse -Filter *.png|ForEach-Object{Copy-Item -LiteralPath $_.FullName -Destination "$Root\Previews\$id-$($_.Name)"}
}