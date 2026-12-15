$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot 'build\research'
$exe = Join-Path $out 'CandidateDiagnostic.exe'
$log = "$exe.log"
if (Test-Path $log) { Remove-Item -LiteralPath $log }
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    if (!(Test-Path 'CandidateHost.res')) { throw 'Run BuildExplorerHost.ps1 first' }
    $line = 'call "' + $vc + '" && cl.exe /nologo /EHsc /std:c++17 /W4 /DFILEBATCH_EXPLORER "..\..\NativeHost.cpp" CandidateHost.res /Fe:CandidateDiagnostic.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
    & cmd.exe /d /c $line
    if ($LASTEXITCODE -ne 0) { throw 'Diagnostic build failed' }
    Write-Host 'Maximize the test window, then close it to see the diagnostic report.'
    $p = Start-Process -FilePath $exe -PassThru -Wait
    Write-Host "Exit code: $($p.ExitCode)"
    if (!(Test-Path $log)) { throw 'No diagnostic log generated' }
    $lines = Get-Content -LiteralPath $log
    Write-Host "Total trace events: $($lines.Count)"
    $lines | Where-Object { $_ -match 'id=3000[0-4]\b|^LoadUI' } | Sort-Object -Unique
    foreach ($id in 30000..30004) {
        Write-Host "Command $id created: $([bool]($lines -match "^create id=$id\b"))"
    }
} finally { Pop-Location }
