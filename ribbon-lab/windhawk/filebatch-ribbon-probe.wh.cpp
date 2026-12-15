// ==WindhawkMod==
// @id              filebatch-ribbon-probe
// @name            FileBatch Ribbon Probe
// @description     Observe native Explorer ribbon resource lookup; no substitution.
// @version         0.0.1
// @author          rteklabs
// @include         explorer.exe
// @architecture    x86-64
// ==/WindhawkMod==

#include <windows.h>
#include <cwchar>

static bool IsRibbon(LPCWSTR name, LPCWSTR type) {
    return name && type && !IS_INTRESOURCE(name) && !IS_INTRESOURCE(type) &&
        _wcsicmp(name, L"EXPLORER_RIBBON") == 0 &&
        _wcsicmp(type, L"UIFILE") == 0;
}
using FindW = decltype(&FindResourceW);
using FindExW = decltype(&FindResourceExW);
static FindW originalFind;
static FindExW originalFindEx;
static void Report(HMODULE module, HRSRC resource) {
    DWORD saved = GetLastError();
    wchar_t path[MAX_PATH]{};
    GetModuleFileNameW(module, path, MAX_PATH);
    DWORD size = resource ? SizeofResource(module, resource) : 0;
    Wh_Log(L"FileBatch: EXPLORER_RIBBON module=%ls size=%lu found=%d", path, size, resource != nullptr);
    SetLastError(saved);
}
static HRSRC WINAPI FindHook(HMODULE module, LPCWSTR name, LPCWSTR type) {
    HRSRC result = originalFind(module, name, type);
    if (IsRibbon(name, type)) Report(module, result);
    return result;
}
static HRSRC WINAPI FindExHook(HMODULE module, LPCWSTR type, LPCWSTR name, WORD language) {
    HRSRC result = originalFindEx(module, type, name, language);
    if (IsRibbon(name, type)) Report(module, result);
    return result;
}
BOOL Wh_ModInit() {
    Wh_Log(L"FileBatch probe init: observation only");
    HMODULE kernel = GetModuleHandleW(L"kernelbase.dll");
    if (!kernel) return FALSE;
    auto find = GetProcAddress(kernel, "FindResourceW");
    auto findEx = GetProcAddress(kernel, "FindResourceExW");
    if (!find || !findEx) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(find), reinterpret_cast<void*>(FindHook), reinterpret_cast<void**>(&originalFind))) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(findEx), reinterpret_cast<void*>(FindExHook), reinterpret_cast<void**>(&originalFindEx))) return FALSE;
    return TRUE;
}
void Wh_ModUninit() {
    Wh_Log(L"FileBatch probe unloaded");
}
