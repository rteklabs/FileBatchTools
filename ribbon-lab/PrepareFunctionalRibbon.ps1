param([switch]$DisposableVm)
$ErrorActionPreference='Stop'
if(!$DisposableVm){throw 'Use only in a disposable Windows VM.'}
$out=Join-Path $PSScriptRoot 'build\research'
$project=Split-Path $PSScriptRoot -Parent
foreach($path in @('C:\Python314\pythonw.exe',(Join-Path $project 'filebatch.pyw'),(Join-Path $out 'FileBatchRibbonResources.dll'),(Join-Path $out 'vm-opt-in.txt'))){
    if(!(Test-Path -LiteralPath $path -PathType Leaf)){throw "Missing required file: $path"}
}
if($project -ne 'D:\Scripts\FileBatchTools'){throw 'This experimental mod currently requires D:\Scripts\FileBatchTools.'}
& powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'BuildRibbonIcons.ps1')
if($LASTEXITCODE -ne 0){throw 'Icon generation failed'}
foreach($id in 30002..30004){foreach($size in @(16,32)){
    $icon=Join-Path $out "icons\$id-$size.png"
    if(!(Test-Path -LiteralPath $icon -PathType Leaf)){throw "Missing icon: $icon"}
}}
Get-Content (Join-Path $PSScriptRoot 'windhawk\filebatch-native-ribbon.wh.cpp') -Raw | Set-Clipboard
Write-Host 'Functional native mod source copied. Existing resource DLL retained. Disable previous native mod and restart all Explorer processes before compiling this version. Test on disposable files only.'
