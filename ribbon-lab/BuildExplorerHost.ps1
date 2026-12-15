$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot 'build\research'
& python (Join-Path $PSScriptRoot 'insert_explorer.py')
if ($LASTEXITCODE -ne 0) { throw 'Candidate generation failed' }
& python (Join-Path $PSScriptRoot 'audit_labels.py')
if ($LASTEXITCODE -ne 0) { throw 'Label audit failed' }
& python (Join-Path $PSScriptRoot 'prepare_explorer_host.py')
if ($LASTEXITCODE -ne 0) { throw 'Resource preparation failed' }
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    foreach ($name in @('BaselineHost','CandidateHost')) {
        $line = 'call "' + $vc + '" && rc.exe /nologo /fo ' + $name + '.res ' + $name + '.rc && cl.exe /nologo /EHsc /std:c++17 /W4 /DFILEBATCH_EXPLORER "..\..\NativeHost.cpp" ' + $name + '.res /Fe:' + $name + '.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
        & cmd.exe /d /c $line
        if ($LASTEXITCODE -ne 0) { throw "$name build failed: $LASTEXITCODE" }
    }
    Write-Host 'Launching baseline first. Close it before candidate starts.' -ForegroundColor Cyan
    $baseline = Start-Process -FilePath (Join-Path $out 'BaselineHost.exe') -PassThru -Wait
    Write-Host "Baseline exit code: $($baseline.ExitCode)"
    Write-Host 'Launching candidate for comparison.' -ForegroundColor Cyan
    $candidate = Start-Process -FilePath (Join-Path $out 'CandidateHost.exe') -PassThru -Wait
    Write-Host "Candidate exit code: $($candidate.ExitCode)"
} finally { Pop-Location }
