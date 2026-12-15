# Read-only Windows Explorer ribbon environment probe.
$ErrorActionPreference = 'Stop'
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
[pscustomobject]@{ Product=$cv.ProductName; Build=$cv.CurrentBuildNumber; UBR=$cv.UBR; Architecture=$env:PROCESSOR_ARCHITECTURE } | Format-List
$paths = @('explorer.exe','System32\ExplorerFrame.dll','System32\UIRibbon.dll','SystemResources\ExplorerFrame.dll.mun','System32\en-US\ExplorerFrame.dll.mui')
foreach($relative in $paths) {
 $p = Join-Path $env:windir $relative
 if(Test-Path -LiteralPath $p) {
  $f = Get-Item -LiteralPath $p
  [pscustomobject]@{Path=$p; Version=$f.VersionInfo.FileVersion; SHA256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash} | Format-List
 }
}
Get-Process explorer -ErrorAction SilentlyContinue | ForEach-Object {
 $proc = $_
 try { $proc.Modules | Where-Object {$_.ModuleName -match 'ExplorerFrame|UIRibbon|ClassicExplorer'} | Select-Object @{n='PID';e={$proc.Id}},ModuleName,FileName | Format-Table -AutoSize } catch { Write-Warning $_.Exception.Message }
}
Write-Host '=== SDK ribbon compiler ==='
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
if(Test-Path $sdk) { Get-ChildItem $sdk -Filter UICC.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName }
Write-Host '=== Windhawk ==='
Get-Process -Name windhawk* -ErrorAction SilentlyContinue | Select-Object ProcessName,Id,Path
