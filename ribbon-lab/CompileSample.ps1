$ErrorActionPreference = 'Stop'
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$compiler = Get-ChildItem $sdk -Filter uicc.exe -Recurse | Sort-Object FullName -Descending | Select-Object -First 1
if (!$compiler) { throw 'Windows SDK UICC not found' }
$out = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Push-Location $out
try {
 & $compiler.FullName (Join-Path $PSScriptRoot 'Sample.xml') 'Sample.bml' '/header:Sample.h' '/res:Sample.rc' '/name:FILEBATCH_RIBBON'
 if ($LASTEXITCODE -ne 0) { throw "UICC exited with $LASTEXITCODE" }
 $bytes = [IO.File]::ReadAllBytes((Join-Path $out 'Sample.bml'))
 Write-Host "Size: $($bytes.Length)"
 Write-Host "Header: $([BitConverter]::ToString($bytes,0,[Math]::Min(64,$bytes.Length)))"
 Write-Host "SCBin at offset 9: $($bytes.Length -ge 14 -and [Text.Encoding]::ASCII.GetString($bytes,9,5) -ceq 'SCBin')"
 Get-Content Sample.h
 Get-Content Sample.rc
} finally { Pop-Location }
