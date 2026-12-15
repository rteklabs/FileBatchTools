param([switch]$DisposableVm)
$ErrorActionPreference='Stop'
if (!$DisposableVm) { throw 'Experimental integration requires a disposable Windows VM. Use -DisposableVm only inside that VM.' }
$out=Join-Path $PSScriptRoot 'build\research'
$marker=Join-Path $out 'vm-opt-in.txt'
if(Test-Path $marker){Remove-Item $marker}
Push-Location $PSScriptRoot
try {
    & python -c "from pathlib import Path; import json; from insert_explorer import build; p=Path('build'); o=p/'research'; b,r=build((o/'ExplorerRibbon.bml').read_bytes(),(p/'diff'/'ids.bml').read_bytes(),mode0_trial=True); (o/'Mode0Candidate.bml').write_bytes(b); (o/'mode0_candidate.json').write_text(json.dumps(r,indent=2),encoding='utf-8'); print(json.dumps(r,indent=2))"
    if($LASTEXITCODE -ne 0){throw 'Candidate generation failed'}
    & python .\insert_explorer.py
    if($LASTEXITCODE -ne 0){throw 'Reference generation failed'}
    & python .\audit_labels.py
    if($LASTEXITCODE -ne 0){throw 'Label audit failed'}
    & python .\prepare_explorer_host.py
    if($LASTEXITCODE -ne 0){throw 'Resource preparation failed'}
}finally{Pop-Location}
$vswhere=Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if(!$vs){throw 'MSVC Build Tools not found'}
$vc=Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
Push-Location $out
try {
    (Get-Content CandidateHost.rc -Raw).Replace('ExplorerCandidate.bml','Mode0Candidate.bml') | Set-Content FileBatchRibbonResources.rc -Encoding Unicode
    $line='call "'+$vc+'" && rc.exe /nologo /fo FileBatchRibbonResources.res FileBatchRibbonResources.rc && link.exe /NOLOGO /DLL /NOENTRY /MACHINE:X64 /OUT:FileBatchRibbonResources.dll FileBatchRibbonResources.res'
    & cmd.exe /d /c $line
    if($LASTEXITCODE -ne 0){throw 'Resource DLL build failed'}
    Get-FileHash FileBatchRibbonResources.dll -Algorithm SHA256
}finally{Pop-Location}
Set-Content $marker 'Disposable VM experiment only' -Encoding ASCII
Get-Content (Join-Path $PSScriptRoot 'windhawk\filebatch-native-ribbon.wh.cpp') -Raw | Set-Clipboard
Write-Host 'VM resource DLL generated. Native mod source copied. Disable the old probe before compiling the new mod. Restart Explorer after enabling or disabling this experimental mod.'
