$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'CompileSample.ps1')
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
if (!(Test-Path $vc)) { throw 'vcvars64.bat not found' }
$out = Join-Path $PSScriptRoot 'build'
Push-Location $out
try {
 $line = 'call "' + $vc + '" && rc.exe /nologo /fo Sample.res Sample.rc && cl.exe /nologo /EHsc /std:c++17 /W4 /I. "..\NativeHost.cpp" Sample.res /Fe:NativeHost.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
 & cmd.exe /d /c $line
 if ($LASTEXITCODE -ne 0) { throw "Native build failed: $LASTEXITCODE" }
 if (!(Test-Path '.\NativeHost.exe')) { throw 'NativeHost.exe missing' }
 Write-Host "Native host built successfully: $out\NativeHost.exe" -ForegroundColor Green
 Start-Process -FilePath (Join-Path $out 'NativeHost.exe')
} finally { Pop-Location }
