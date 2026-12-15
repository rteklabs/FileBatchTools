$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot 'build\research'
Push-Location $PSScriptRoot
try {
    & python -c "from pathlib import Path; import json; from insert_explorer import build; p=Path('build'); o=p/'research'; b,r=build((o/'ExplorerRibbon.bml').read_bytes(),(p/'diff'/'ids.bml').read_bytes(),mode0_trial=True); (o/'Mode0Candidate.bml').write_bytes(b); (o/'mode0_candidate.json').write_text(json.dumps(r,indent=2),encoding='utf-8'); print(json.dumps(r,indent=2))"
    if ($LASTEXITCODE -ne 0) { throw 'Mode-zero trial generation failed' }
    & python .\insert_explorer.py
    if ($LASTEXITCODE -ne 0) { throw 'Revision 2 generation failed' }
    & python .\audit_labels.py
    if ($LASTEXITCODE -ne 0) { throw 'Label audit failed' }
    & python .\prepare_explorer_host.py
    if ($LASTEXITCODE -ne 0) { throw 'Resource preparation failed' }
} finally { Pop-Location }
$report = Get-Content (Join-Path $out 'mode0_candidate.json') -Raw | ConvertFrom-Json
$baseReport = Get-Content (Join-Path $out 'candidate.json') -Raw | ConvertFrom-Json
if (($report.labels | ConvertTo-Json -Compress) -ne ($baseReport.labels | ConvertTo-Json -Compress)) { throw 'Trial label mismatch' }
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (!$vs) { throw 'MSVC Build Tools not found' }
$vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    $name = 'Mode0Trial-' + [Guid]::NewGuid().ToString('N').Substring(0,8)
    (Get-Content CandidateHost.rc -Raw).Replace('ExplorerCandidate.bml','Mode0Candidate.bml') | Set-Content "$name.rc" -Encoding Unicode
    $line = 'call "' + $vc + '" && rc.exe /nologo /fo ' + $name + '.res ' + $name + '.rc && cl.exe /nologo /EHsc /std:c++17 /W4 /DFILEBATCH_EXPLORER /DFILEBATCH_MODE0_TRIAL "..\..\NativeHost.cpp" ' + $name + '.res /Fe:' + $name + '.exe /link /SUBSYSTEM:WINDOWS ole32.lib user32.lib gdi32.lib uuid.lib'
    & cmd.exe /d /c $line
    if ($LASTEXITCODE -ne 0) { throw 'Trial compilation failed' }
    Write-Host 'Select FileBatch Tools and click all three buttons, dismissing each confirmation. Close the window when done. Maximum session: 120 seconds.'
    $p = Start-Process -FilePath (Join-Path $out "$name.exe") -PassThru
    try {
        if (!$p.WaitForExit(120000)) { $p.Kill(); $p.WaitForExit(); Write-Warning 'Trial timeout' }
    } finally { $p.Dispose() }
    $log = "$name.exe.log"
    if (!(Test-Path $log)) { throw 'No trial log generated' }
    $events = @(Get-Content $log)
    $events | Where-Object { $_ -match '3000[0-4]|set-modes|LoadUI' }
    foreach ($id in 30002..30004) {
        Write-Host "Button $id callback: $([bool]($events -match "^execute id=$id\b"))"
    }
    Write-Host "Candidate SHA256: $($report.sha256)"
} finally { Pop-Location }
Get-Content (Join-Path $PSScriptRoot 'windhawk\filebatch-ribbon-probe.wh.cpp') -Raw | Set-Clipboard
Write-Host 'Windhawk identical-copy probe copied to clipboard; compile in existing mod editor to run the separate reversible pointer test.'
