#define UNICODE
#define _UNICODE
#include <windows.h>
#include <uiribbon.h>
#include <uiribbonpropertyhelpers.h>
#include <new>
#include <cstdio>
#include <cwchar>
#include <vector>

#ifdef FILEBATCH_EXPLORER
static std::vector<UINT32> contextGroups;
static bool customTabCreated = false;
static void trace(const wchar_t* event, UINT32 id, unsigned value) {
    wchar_t path[MAX_PATH]{};
    DWORD n = GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (!n || n >= MAX_PATH || n + 4 >= MAX_PATH) return;
    wcscat_s(path, L".log");
    FILE* file = nullptr;
    if (_wfopen_s(&file, path, L"a") == 0 && file) {
        fwprintf(file, L"%ls id=%u value=%u\n", event, id, value);
        fclose(file);
    }
}
#endif
#if defined(FILEBATCH_EXPLORER)
#define cmdRename 30002
#define cmdConvert 30003
#define cmdJpeg 30004
#elif defined(FILEBATCH_INSERTED)
#include "tab.h"
#else
#include "Sample.h"
#endif

static IUIFramework* framework = nullptr;
static HWND window = nullptr;

class RibbonApp final : public IUIApplication, public IUICommandHandler {
    LONG refs = 1;
public:
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid, void** out) override {
        if (!out) return E_POINTER;
        *out = nullptr;
        if (iid == IID_IUnknown || iid == __uuidof(IUIApplication))
            *out = static_cast<IUIApplication*>(this);
        else if (iid == __uuidof(IUICommandHandler))
            *out = static_cast<IUICommandHandler*>(this);
        else return E_NOINTERFACE;
        AddRef(); return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return InterlockedIncrement(&refs); }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG n = InterlockedDecrement(&refs);
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE OnViewChanged(UINT32, UI_VIEWTYPE, IUnknown*, UI_VIEWVERB, INT32) override {
        if (window) InvalidateRect(window, nullptr, TRUE);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE OnCreateUICommand(UINT32 id, UI_COMMANDTYPE type, IUICommandHandler** handler) override {
#ifdef FILEBATCH_EXPLORER
        trace(L"create", id, static_cast<unsigned>(type));
        if (type == UI_COMMANDTYPE_CONTEXT) contextGroups.push_back(id);
        if (id == 30000) customTabCreated = true;
#else
        (void)id; (void)type;
#endif
        if (!handler) return E_POINTER;
        *handler = static_cast<IUICommandHandler*>(this);
        AddRef(); return S_OK;
    }
    HRESULT STDMETHODCALLTYPE OnDestroyUICommand(UINT32, UI_COMMANDTYPE, IUICommandHandler*) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE Execute(UINT32 id, UI_EXECUTIONVERB verb, const PROPERTYKEY*, const PROPVARIANT*, IUISimplePropertySet*) override {
        if (verb != UI_EXECUTIONVERB_EXECUTE) return S_OK;
#ifdef FILEBATCH_EXPLORER
        if (id >= 30000 && id <= 30004) trace(L"execute", id, static_cast<unsigned>(verb));
#endif
        const wchar_t* label = nullptr;
        switch (id) {
            case cmdRename: label = L"Batch Rename command received"; break;
            case cmdConvert: label = L"Convert Image command received"; break;
            case cmdJpeg: label = L"Quick JPEG command received"; break;
#ifdef FILEBATCH_INSERTED
            case cmdExtra: label = L"Inserted tab command received"; break;
#endif
            default: return S_OK;
        }
        MessageBoxW(window, label, L"Ribbon Lab - command test only", MB_OK | MB_ICONINFORMATION);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE UpdateProperty(UINT32 id, REFPROPERTYKEY key, const PROPVARIANT*, PROPVARIANT* value) override {
#ifdef FILEBATCH_EXPLORER
        if (IsEqualPropertyKey(key, UI_PKEY_ContextAvailable))
            return UIInitPropertyFromUInt32(key, UI_CONTEXTAVAILABILITY_NOTAVAILABLE, value);
        if (id >= 30000 && id <= 30004) {
            trace(L"property", id, key.pid);
            static const wchar_t* labels[] = {L"FileBatch Tools", L"Batch Tools", L"Batch Rename", L"Convert Image", L"Quick JPEG"};
            if (IsEqualPropertyKey(key, UI_PKEY_Label)) {
                HRESULT result = UIInitPropertyFromString(key, labels[id - 30000], value);
                trace(L"label-result", id, static_cast<unsigned>(result));
                return result;
            }
        }
#else
        (void)id; (void)key; (void)value;
#endif
        return E_NOTIMPL;
    }
};
static LRESULT CALLBACK WindowProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
        case WM_PAINT: {
            PAINTSTRUCT ps{};
            HDC dc = BeginPaint(hwnd, &ps);
            RECT r{}; GetClientRect(hwnd, &r);
            UINT32 height = 0;
            if (framework) {
                IUIRibbon* ribbon = nullptr;
                if (SUCCEEDED(framework->GetView(0, __uuidof(IUIRibbon), reinterpret_cast<void**>(&ribbon)))) {
                    ribbon->GetHeight(&height);
                    ribbon->Release();
                }
            }
            r.top = static_cast<LONG>(height) + 20;
            DrawTextW(dc, L"Native Windows Ribbon prototype\nClick any FileBatch command to test its callback.\nNo files are changed. This is not File Explorer.", -1, &r, DT_CENTER | DT_WORDBREAK);
            EndPaint(hwnd, &ps); return 0;
        }
        case WM_CLOSE:
            if (framework) {
                framework->Destroy();
                framework->Release();
                framework = nullptr;
            }
            DestroyWindow(hwnd); return 0;
        case WM_DESTROY: PostQuitMessage(0); return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}
int WINAPI wWinMain(HINSTANCE instance, HINSTANCE, PWSTR, int show) {
    #ifdef FILEBATCH_EXPLORER
    trace(L"startup", 0, 0);
    #endif
    HRESULT hr = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
#ifdef FILEBATCH_EXPLORER
    trace(L"CoInitializeEx", 0, static_cast<unsigned>(hr));
#endif
    if (FAILED(hr)) return 1;
    WNDCLASSW cls{};
    cls.lpfnWndProc = WindowProc; cls.hInstance = instance;
    cls.lpszClassName = L"FileBatchNativeRibbonLab";
    cls.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    cls.hbrBackground = reinterpret_cast<HBRUSH>(COLOR_WINDOW + 1);
    if (!RegisterClassW(&cls)) { CoUninitialize(); return 2; }
    window = CreateWindowExW(0, cls.lpszClassName, L"FileBatch Tools - Native Ribbon Lab", WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT, CW_USEDEFAULT, 900, 450, nullptr, nullptr, instance, nullptr);
    if (!window) { CoUninitialize(); return 3; }
    RibbonApp* app = new (std::nothrow) RibbonApp();
    if (!app) { DestroyWindow(window); CoUninitialize(); return 4; }
    bool initialized = false;
    #ifdef FILEBATCH_EXPLORER
    trace(L"before-CoCreateInstance", 0, 0);
    #endif
    hr = CoCreateInstance(CLSID_UIRibbonFramework, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&framework));
    if (SUCCEEDED(hr)) {
        #ifdef FILEBATCH_EXPLORER
        trace(L"before-Initialize", 0, 0);
        #endif
        hr = framework->Initialize(window, app);
        initialized = SUCCEEDED(hr);
        #if defined(FILEBATCH_EXPLORER)
        trace(L"Initialize", 0, static_cast<unsigned>(hr));
        if (initialized) {
            trace(L"before-LoadUI", 0, 0);
            hr = framework->LoadUI(instance, L"EXPLORER_RIBBON");
        }
#elif defined(FILEBATCH_INSERTED)
        if (initialized) hr = framework->LoadUI(instance, L"DIFF_tab_RIBBON");
#else
        if (initialized) hr = framework->LoadUI(instance, L"FILEBATCH_RIBBON_RIBBON");
#endif
    }
    app->Release();
#ifdef FILEBATCH_EXPLORER
    trace(L"LoadUI", 0, static_cast<unsigned>(hr));
#endif
    if (FAILED(hr)) {
        wchar_t error[128]{};
        wsprintfW(error, L"Ribbon initialization failed: 0x%08X", static_cast<unsigned int>(hr));
        MessageBoxW(window, error, L"Ribbon Lab", MB_OK | MB_ICONERROR);
        if (framework) {
            if (initialized) framework->Destroy();
            framework->Release(); framework = nullptr;
        }
        DestroyWindow(window); CoUninitialize(); return 5;
    }
    #ifdef FILEBATCH_EXPLORER
    trace(L"before-ShowWindow", 0, 0);
    #endif
    #ifdef FILEBATCH_EXPLORER
    (void)show;
    // Hide contextual groups in the isolated host, using the documented state property.
    PROPVARIANT unavailable{};
    HRESULT contextInit = UIInitPropertyFromUInt32(UI_PKEY_ContextAvailable,
        UI_CONTEXTAVAILABILITY_NOTAVAILABLE, &unavailable);
    trace(L"context-init", 0, static_cast<unsigned>(contextInit));
    if (SUCCEEDED(contextInit)) {
        for (UINT32 id : contextGroups) {
            HRESULT result = framework->SetUICommandProperty(id, UI_PKEY_ContextAvailable, unavailable);
            trace(L"context-hide", id, static_cast<unsigned>(result));
        }
    }
    #ifdef FILEBATCH_MODE0_TRIAL
    HRESULT modes = framework->SetModes(UI_MAKEAPPMODE(0));
#else
    HRESULT modes = framework->SetModes(customTabCreated ? 0x7fffffff : UI_MAKEAPPMODE(0));
#endif
    trace(L"set-modes", 0, static_cast<unsigned>(modes));
    // Runtime-only label override: isolates resource lookup from layout parsing.
    for (UINT32 id = 30000; id <= 30004; ++id) {
        HRESULT result = framework->InvalidateUICommand(id, UI_INVALIDATIONS_PROPERTY, &UI_PKEY_Label);
        trace(L"invalidate-label", id, static_cast<unsigned>(result));
    }
    HRESULT flushed = framework->FlushPendingInvalidations();
    trace(L"flush-labels", 0, static_cast<unsigned>(flushed));
#ifdef FILEBATCH_MODE0_TRIAL
    SetWindowTextW(window, L"FileBatch Tools - MODE 0 TRIAL");
#else
    SetWindowTextW(window, customTabCreated ? L"FileBatch Tools - CANDIDATE (all modes)" : L"FileBatch Tools - BASELINE (mode 0)");
#endif
    ShowWindow(window, SW_MAXIMIZE); UpdateWindow(window);
#else
    ShowWindow(window, show); UpdateWindow(window);
#endif
#ifdef FILEBATCH_EXPLORER
    trace(L"after-ShowWindow", 0, 0);
#endif
    MSG msg{}; BOOL result;
    while ((result = GetMessageW(&msg, nullptr, 0, 0)) > 0) { TranslateMessage(&msg); DispatchMessageW(&msg); }
    if (framework) { framework->Destroy(); framework->Release(); framework = nullptr; }
    CoUninitialize();
    return result == -1 ? 6 : static_cast<int>(msg.wParam);
}
