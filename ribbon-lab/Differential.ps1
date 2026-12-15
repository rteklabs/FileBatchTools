$ErrorActionPreference = 'Stop'
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$compiler = Get-ChildItem $sdk -Filter uicc.exe -Recurse | Sort-Object FullName -Descending | Select-Object -First 1
if (!$compiler) { throw 'UICC not found' }
$out = Join-Path $PSScriptRoot 'build\diff'
New-Item -ItemType Directory -Force $out | Out-Null
# Preserve the original three-button layout in every case except the intended change.
$base = Get-Content (Join-Path $PSScriptRoot 'Sample.xml') -Raw
$variants = [ordered]@{
 base = $base
 label = $base.Replace('LabelTitle="Quick JPEG"','LabelTitle="Quick JPG!"')
 order = $base.Replace('<Button CommandName="cmdRename" />','<Button CommandName="TEMP" />').Replace('<Button CommandName="cmdConvert" />','<Button CommandName="cmdRename" />').Replace('<Button CommandName="TEMP" />','<Button CommandName="cmdConvert" />')
 ids = $base.Replace('Name="cmdFileBatchTab" LabelTitle','Name="cmdFileBatchTab" Id="30000" LabelTitle').Replace('Name="cmdBatchGroup" LabelTitle','Name="cmdBatchGroup" Id="30001" LabelTitle').Replace('Name="cmdRename" LabelTitle','Name="cmdRename" Id="30002" LabelTitle').Replace('Name="cmdConvert" LabelTitle','Name="cmdConvert" Id="30003" LabelTitle').Replace('Name="cmdJpeg" LabelTitle','Name="cmdJpeg" Id="30004" LabelTitle')
 group = $base.Replace('</Application.Commands>','<Command Name="cmdExtraGroup" LabelTitle="Extra Group" /><Command Name="cmdExtra" LabelTitle="Extra" /></Application.Commands>').Replace('</Tab>','<Group CommandName="cmdExtraGroup" SizeDefinition="OneButton"><Button CommandName="cmdExtra" /></Group></Tab>')
 tab = $base.Replace('</Application.Commands>','<Command Name="cmdExtraTab" LabelTitle="Extra Tab" /><Command Name="cmdExtraGroup" LabelTitle="Extra Group" /><Command Name="cmdExtra" LabelTitle="Extra" /></Application.Commands>').Replace('</Ribbon.Tabs>','<Tab CommandName="cmdExtraTab"><Group CommandName="cmdExtraGroup" SizeDefinition="OneButton"><Button CommandName="cmdExtra" /></Group></Tab></Ribbon.Tabs>')
}
$failed = @()
Push-Location $out
try {
 foreach ($name in $variants.Keys) {
  Write-Host "=== Compile $name ==="
  $xml = "$name.xml"
  $variants[$name] | Set-Content -LiteralPath $xml -Encoding UTF8
  if (Test-Path "$name.bml") { Remove-Item -LiteralPath "$name.bml" }
  & $compiler.FullName $xml "$name.bml" "/header:$name.h" "/res:$name.rc" "/name:DIFF_$name"
  if ($LASTEXITCODE -ne 0 -or !(Test-Path "$name.bml")) { $failed += $name; Write-Warning "Compilation failed: $name" }
 }
 & python (Join-Path $PSScriptRoot 'compare_variants.py')
 if ($LASTEXITCODE -ne 0) { throw 'Comparison failed' }
 if ($failed.Count) { Write-Warning ("Failed variants: " + ($failed -join ', ')) }
} finally { Pop-Location }
