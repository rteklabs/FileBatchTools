$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot 'build\diff'
& python (Join-Path $PSScriptRoot 'insert_tab.py')
if ($LASTEXITCODE -ne 0) { throw 'Insertion verification failed' }
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    $rc = Get-Content -LiteralPath 'tab.rc' -Raw
    if ($rc -notmatch '(?i)\bDIFF_tab_RIBBON\b\s+UIFILE\s+"[^"]*tab\.bml"') {
        throw 'Unexpected ribbon resource declaration in tab.rc'
    }
    $rc = [regex]::Replace($rc, '(?i)(\bDIFF_tab_RIBBON\b\s+UIFILE\s+")[^"]*tab\.bml(")', '$1inserted_tab.bml$2')
    $rc | Set-Content -LiteralPath 'InsertedHost.rc' -Encoding Unicode
    $line = 'call "' + $vc + '" && rc.exe /nologo /fo InsertedHost.res InsertedHost.rc && cl.exe /nologo /EHsc /std:c++17 /W4 /DFILEBATCH_INSERTED /I. "..\..\NativeHost.cpp" InsertedHost.res /Fe:InsertedHost.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
    & cmd.exe /d /c $line
    if ($LASTEXITCODE -ne 0) { throw "Inserted host build failed: $LASTEXITCODE" }
    Write-Host 'Launching standalone host with independently inserted ribbon binary.' -ForegroundColor Green
    Start-Process -FilePath (Join-Path $out 'InsertedHost.exe')
} finally { Pop-Location }
