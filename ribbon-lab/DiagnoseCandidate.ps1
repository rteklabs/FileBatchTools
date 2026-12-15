$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot 'build\research'
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    foreach ($kind in @('Baseline','Candidate')) {
        $name = $kind + 'Diagnostic-' + [Guid]::NewGuid().ToString('N').Substring(0,8)
        $exe = Join-Path $out "$name.exe"
        $log = "$exe.log"
        $res = $kind + 'Host.res'
        if (!(Test-Path $res)) { throw "Missing $res; build resources first" }
        $line = 'call "' + $vc + '" && cl.exe /nologo /EHsc /std:c++17 /W4 /DFILEBATCH_EXPLORER "..\..\NativeHost.cpp" ' + $res + ' /Fe:' + $name + '.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
        & cmd.exe /d /c $line
        if ($LASTEXITCODE -ne 0) { throw "$kind diagnostic build failed" }
        Write-Host "=== $kind diagnostic ==="
        Write-Host 'Close the window if responsive. Automatic timeout: 20 seconds.'
        $p = Start-Process -FilePath $exe -WorkingDirectory $out -PassThru
        try {
            if (!$p.WaitForExit(20000)) {
                Write-Warning "$kind diagnostic timed out; terminating only PID $($p.Id)"
                $p.Kill()
                $p.WaitForExit()
            }
            Write-Host "Exit code: $($p.ExitCode)"
        } finally { $p.Dispose() }
        if (!(Test-Path $log)) { Write-Warning "No log: $log"; continue }
        $lines = @(Get-Content -LiteralPath $log)
        Write-Host "Log: $log"
        Write-Host "Total trace events: $($lines.Count)"
        $lines | Where-Object { $_ -notmatch '^(create|property) ' -or $_ -match 'id=3000[0-4]\b' } | Select-Object -First 80
        Write-Host 'Last 10 events:'
        $lines | Select-Object -Last 10
    }
} finally { Pop-Location }
