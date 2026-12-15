// ==WindhawkMod==
// @id              filebatch-ribbon-probe
// @name            FileBatch Ribbon Probe
// @description     Test hash-gated, byte-identical ribbon buffer substitution.
// @version         0.0.3
// @compilerOptions -lbcrypt
// @author          rteklabs
// @include         explorer.exe
// @architecture    x86-64
// ==/WindhawkMod==

#include <windows.h>
#include <cwchar>
#include <bcrypt.h>
#include <cstring>

static bool IsRibbon(LPCWSTR name, LPCWSTR type) {
    return name && type && !IS_INTRESOURCE(name) && !IS_INTRESOURCE(type) &&
        _wcsicmp(name, L"EXPLORER_RIBBON") == 0 &&
        _wcsicmp(type, L"UIFILE") == 0;
}
using FindW = decltype(&FindResourceW);
using FindExW = decltype(&FindResourceExW);
static FindW originalFind;
static FindExW originalFindEx;
using LoadFn = decltype(&LoadResource);
using LockFn = decltype(&LockResource);
static LoadFn originalLoad;
static LockFn originalLock;
static SRWLOCK stateLock = SRWLOCK_INIT;
struct Entry { HMODULE module; HRSRC resource; HGLOBAL loaded; DWORD size; };
static Entry entries[16]{};
// Keep the returned resource buffer valid until process exit, including mod unload.
static void* identicalCopy = nullptr;

static void Remember(HMODULE module, HRSRC resource, DWORD size) {
    if (!resource || size != 39972) return;
    AcquireSRWLockExclusive(&stateLock);
    for (auto& e : entries) {
        if (e.module == module && e.resource == resource) break;
        if (!e.resource) { e = {module, resource, nullptr, size}; break; }
    }
    ReleaseSRWLockExclusive(&stateLock);
}
static bool HashRibbon(const void* bytes, DWORD size) {
    if (!bytes || size != 39972) return false;
    bool match = false;
    BCRYPT_ALG_HANDLE alg = nullptr;
    BCRYPT_HASH_HANDLE hash = nullptr;
    BYTE digest[32]{};
    NTSTATUS status = BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, nullptr, 0);
    if (status >= 0) status = BCryptCreateHash(alg, &hash, nullptr, 0, nullptr, 0, 0);
    if (status >= 0) status = BCryptHashData(hash, static_cast<PUCHAR>(const_cast<void*>(bytes)), size, 0);
    if (status >= 0) status = BCryptFinishHash(hash, digest, sizeof(digest), 0);
    if (status >= 0) {
        wchar_t hex[65]{};
        const wchar_t* alphabet = L"0123456789abcdef";
        for (unsigned i = 0; i < 32; ++i) {
            hex[i*2] = alphabet[digest[i] >> 4];
            hex[i*2+1] = alphabet[digest[i] & 15];
        }
        match = wcscmp(hex, L"00074509b646a96372b0d58a51b98d237e2702d4b83f3db22b1ea9e27e81fca0") == 0;
        Wh_Log(L"FileBatch: LockResource size=%lu SHA256=%ls match=%d", size, hex, match);
    } else Wh_Log(L"FileBatch: SHA256 failed status=0x%08lx", static_cast<unsigned long>(status));
    if (hash) BCryptDestroyHash(hash);
    if (alg) BCryptCloseAlgorithmProvider(alg, 0);
    return match;
}
static HGLOBAL WINAPI LoadHook(HMODULE module, HRSRC resource) {
    HGLOBAL result = originalLoad(module, resource);
    DWORD saved = GetLastError();
    bool tracked = false;
    AcquireSRWLockExclusive(&stateLock);
    for (auto& e : entries) {
        if (e.resource && e.module == module && e.resource == resource) {
            e.loaded = result; tracked = true; break;
        }
    }
    ReleaseSRWLockExclusive(&stateLock);
    if (tracked) Wh_Log(L"FileBatch: LoadResource tracked=%d success=%d", tracked, result != nullptr);
    SetLastError(saved);
    return result;
}
static LPVOID WINAPI LockHook(HGLOBAL resource) {
    LPVOID result = originalLock(resource);
    DWORD saved = GetLastError();
    DWORD size = 0;
    AcquireSRWLockShared(&stateLock);
    for (const auto& e : entries) {
        if (resource && e.loaded == resource) { size = e.size; break; }
    }
    ReleaseSRWLockShared(&stateLock);
    if (size && result && HashRibbon(result, size)) {
        AcquireSRWLockExclusive(&stateLock);
        if (!identicalCopy) {
            void* buffer = VirtualAlloc(nullptr, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
            if (buffer) {
                memcpy(buffer, result, size);
                DWORD oldProtection = 0;
                if (VirtualProtect(buffer, size, PAGE_READONLY, &oldProtection)) identicalCopy = buffer;
                else VirtualFree(buffer, 0, MEM_RELEASE);
            }
        }
        void* copy = identicalCopy;
        ReleaseSRWLockExclusive(&stateLock);
        if (copy) {
            result = copy;
            Wh_Log(L"FileBatch: identical-copy substitution=1 size=%lu", size);
        } else Wh_Log(L"FileBatch: identical-copy substitution=0; original returned");
    }
    SetLastError(saved);
    return result;
}
static void Report(HMODULE module, HRSRC resource) {
    DWORD saved = GetLastError();
    wchar_t path[MAX_PATH]{};
    GetModuleFileNameW(module, path, MAX_PATH);
    DWORD size = resource ? SizeofResource(module, resource) : 0;
    const wchar_t* base = wcsrchr(path, L'\\');
    if (base && _wcsicmp(base + 1, L"explorerframe.dll") == 0) Remember(module, resource, size);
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
    Wh_Log(L"FileBatch probe v0.0.3 init: identical-copy test");
    HMODULE kernel = GetModuleHandleW(L"kernelbase.dll");
    if (!kernel) return FALSE;
    auto find = GetProcAddress(kernel, "FindResourceW");
    auto findEx = GetProcAddress(kernel, "FindResourceExW");
    auto load = GetProcAddress(kernel, "LoadResource");
    auto lock = GetProcAddress(kernel, "LockResource");
    if (!find || !findEx || !load || !lock) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(find), reinterpret_cast<void*>(FindHook), reinterpret_cast<void**>(&originalFind))) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(findEx), reinterpret_cast<void*>(FindExHook), reinterpret_cast<void**>(&originalFindEx))) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(load), reinterpret_cast<void*>(LoadHook), reinterpret_cast<void**>(&originalLoad))) return FALSE;
    if (!Wh_SetFunctionHook(reinterpret_cast<void*>(lock), reinterpret_cast<void*>(LockHook), reinterpret_cast<void**>(&originalLock))) return FALSE;
    return TRUE;
}
void Wh_ModUninit() {
    Wh_Log(L"FileBatch probe unloaded; any returned copy retained until Explorer exits");
}
