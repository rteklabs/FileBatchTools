# Enumerate resource types and names without executing target DLL code.
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class RibbonResources {
 delegate bool TypeProc(IntPtr h, IntPtr t, IntPtr p);
 delegate bool NameProc(IntPtr h, IntPtr t, IntPtr n, IntPtr p);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr LoadLibraryEx(string path, IntPtr file, uint flags);
 [DllImport("kernel32.dll", SetLastError=true)] static extern bool FreeLibrary(IntPtr h);
 [DllImport("kernel32.dll", EntryPoint="EnumResourceTypesW", SetLastError=true)] static extern bool EnumResourceTypes(IntPtr h, TypeProc cb, IntPtr p);
 [DllImport("kernel32.dll", EntryPoint="EnumResourceNamesW", SetLastError=true)] static extern bool EnumResourceNames(IntPtr h, IntPtr t, NameProc cb, IntPtr p);
 static string Name(IntPtr p) { return ((ulong)p.ToInt64() <= 65535) ? "#" + p.ToInt64() : Marshal.PtrToStringUni(p); }
 public static string[] Inspect(string path) {
  IntPtr h=LoadLibraryEx(path,IntPtr.Zero,0x22);
  if(h==IntPtr.Zero) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
  var rows=new List<string>();
  try {
   TypeProc tc=delegate(IntPtr m,IntPtr t,IntPtr p) {
    var names=new List<string>();
    NameProc nc=delegate(IntPtr mm,IntPtr tt,IntPtr n,IntPtr pp) { names.Add(Name(n)); return true; };
    if(!EnumResourceNames(m,t,nc,IntPtr.Zero)) rows.Add("Enumeration error: "+Marshal.GetLastWin32Error());
    rows.Add(Name(t)+" count="+names.Count+" names="+String.Join(", ",names.ToArray()));
    return true;
   };
   if(!EnumResourceTypes(h,tc,IntPtr.Zero)) rows.Add("Type enumeration error: "+Marshal.GetLastWin32Error());
   return rows.ToArray();
  } finally { FreeLibrary(h); }
 }
}
'@
$paths = @('explorer.exe','System32\ExplorerFrame.dll','SystemResources\ExplorerFrame.dll.mun','System32\en-US\ExplorerFrame.dll.mui','System32\UIRibbon.dll','System32\shell32.dll','SystemResources\shell32.dll.mun')
foreach($relative in $paths) {
 $p=Join-Path $env:windir $relative
 if(Test-Path -LiteralPath $p) {
  Write-Host "`n=== $relative ===" -ForegroundColor Cyan
  try { [RibbonResources]::Inspect($p) | ForEach-Object { if($_.Length -gt 1600) { $_.Substring(0,1600)+' ... (truncated)' } else { $_ } } } catch { Write-Warning $_.Exception.Message }
 }
}
