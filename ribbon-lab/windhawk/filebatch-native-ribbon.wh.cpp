// ==WindhawkMod==
// @id filebatch-native-ribbon
// @name FileBatch Native Ribbon (experimental VM only)
// @description Custom Explorer ribbon and test command callbacks
// @version 0.0.2
// @author rteklabs
// @include explorer.exe
// @architecture x86-64
// @compilerOptions -lole32 -luuid -lbcrypt -lpropsys
// ==/WindhawkMod==
#include <windows.h>
#include <objbase.h>
#include <propidl.h>
#include <wchar.h>
#include <string.h>

// Minimal Windows Ribbon COM ABI, matching the published SDK interface order.
// Keep this self-contained for Windhawk's MinGW-based compiler.
using UI_VIEWTYPE = INT32;
using UI_VIEWVERB = INT32;
using UI_COMMANDTYPE = INT32;
using UI_EXECUTIONVERB = INT32;
using UI_INVALIDATIONS = INT32;
static constexpr UI_EXECUTIONVERB UI_EXECUTIONVERB_EXECUTE = 0;
struct IUISimplePropertySet;
struct IUICommandHandler : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE Execute(UINT32, UI_EXECUTIONVERB, const PROPERTYKEY*, const PROPVARIANT*, IUISimplePropertySet*) = 0;
    virtual HRESULT STDMETHODCALLTYPE UpdateProperty(UINT32, const PROPERTYKEY&, const PROPVARIANT*, PROPVARIANT*) = 0;
};
struct IUIApplication : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE OnViewChanged(UINT32, UI_VIEWTYPE, IUnknown*, UI_VIEWVERB, INT32) = 0;
    virtual HRESULT STDMETHODCALLTYPE OnCreateUICommand(UINT32, UI_COMMANDTYPE, IUICommandHandler**) = 0;
    virtual HRESULT STDMETHODCALLTYPE OnDestroyUICommand(UINT32, UI_COMMANDTYPE, IUICommandHandler*) = 0;
};
struct IUIFramework : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE Initialize(HWND, IUIApplication*) = 0;
    virtual HRESULT STDMETHODCALLTYPE Destroy() = 0;
    virtual HRESULT STDMETHODCALLTYPE LoadUI(HINSTANCE, LPCWSTR) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetView(UINT32, REFIID, void**) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetUICommandProperty(UINT32, const PROPERTYKEY&, PROPVARIANT*) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetUICommandProperty(UINT32, const PROPERTYKEY&, const PROPVARIANT&) = 0;
    virtual HRESULT STDMETHODCALLTYPE InvalidateUICommand(UINT32, UI_INVALIDATIONS, const PROPERTYKEY*) = 0;
    virtual HRESULT STDMETHODCALLTYPE FlushPendingInvalidations() = 0;
    virtual HRESULT STDMETHODCALLTYPE SetModes(INT32) = 0;
};
static constexpr GUID fbHandlerIID = {0x75ae0a2d,0xdc03,0x4c9f,{0x88,0x83,0x06,0x96,0x60,0xd0,0xbe,0xb6}};
static constexpr GUID fbAppIID = {0xd428903c,0x729a,0x491d,{0x91,0x0d,0x68,0x2a,0x08,0xff,0x25,0x22}};
static constexpr GUID fbFrameworkIID = {0xf4f0385d,0x6872,0x43a8,{0xad,0x09,0x4c,0x33,0x9c,0xb3,0xf5,0xc5}};
static constexpr GUID fbLabelFormat = {4,0x7363,0x696e,{0x84,0x41,0x79,0x8a,0xcf,0x5a,0xeb,0xb7}};
static constexpr GUID fbEnabledFormat = {1,0x7363,0x696e,{0x84,0x41,0x79,0x8a,0xcf,0x5a,0xeb,0xb7}};
static HRESULT fbString(const wchar_t* str, PROPVARIANT* out) {
    const size_t bytes = (wcslen(str)+1)*sizeof(wchar_t);
    auto p = static_cast<wchar_t*>(CoTaskMemAlloc(bytes));
    if(!p) return E_OUTOFMEMORY;
    memcpy(p,str,bytes);
    *out = {};
    out->vt = VT_LPWSTR;
    out->pwszVal = p;
    return S_OK;
}
static HRESULT fbEnabled(PROPVARIANT* out) {
    *out = {};
    out->vt = VT_BOOL;
    out->boolVal = VARIANT_TRUE;
    return S_OK;
}

#include <bcrypt.h>
#include <atomic>
#include <new>
#include <cwchar>

// The locally prepared resource DLL is never distributed with this source.
// Explicit VM opt-in: create vm-opt-in.txt alongside the DLL.
static const wchar_t* root = L"D:\\Scripts\\FileBatchTools\\ribbon-lab\\build\\research\\";
static HMODULE resources;
static HMODULE selfPin;
static const CLSID ribbonClass = {0x926749fa,0x2615,0x4987,{0x88,0x45,0xc3,0x3e,0x65,0xf2,0xb9,0x57}};
static bool custom(UINT32 id) { return id >= 30000 && id <= 30004; }
static const wchar_t* labels[] = {L"FileBatch Tools",L"Batch Tools",L"Batch Rename",L"Convert Image",L"Quick JPEG"};
static bool OriginalMatches(HINSTANCE module, LPCWSTR name) {
    if (!module || !name || IS_INTRESOURCE(name) || _wcsicmp(name,L"EXPLORER_RIBBON")) return false;
    wchar_t path[MAX_PATH]{};
    if (!GetModuleFileNameW(module,path,MAX_PATH)) return false;
    auto base=wcsrchr(path,L'\\');
    if (!base || _wcsicmp(base+1,L"explorerframe.dll")) return false;
    auto r=FindResourceW(module,name,L"UIFILE");
    if (!r || SizeofResource(module,r)!=39972) return false;
    auto h=LoadResource(module,r);
    auto bytes=h?LockResource(h):nullptr;
    if (!bytes) return false;
    BCRYPT_ALG_HANDLE alg=nullptr; BCRYPT_HASH_HANDLE hash=nullptr;
    BYTE digest[32]{};
    NTSTATUS st=BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0);
    if(st>=0) st=BCryptCreateHash(alg,&hash,nullptr,0,nullptr,0,0);
    if(st>=0) st=BCryptHashData(hash,static_cast<PUCHAR>(bytes),39972,0);
    if(st>=0) st=BCryptFinishHash(hash,digest,32,0);
    if(hash) BCryptDestroyHash(hash);
    if(alg) BCryptCloseAlgorithmProvider(alg,0);
    if(st<0) return false;
    wchar_t hex[65]{};
    for(unsigned i=0;i<32;++i){hex[i*2]=L"0123456789abcdef"[digest[i]>>4];hex[i*2+1]=L"0123456789abcdef"[digest[i]&15];}
    return wcscmp(hex,L"00074509b646a96372b0d58a51b98d237e2702d4b83f3db22b1ea9e27e81fca0")==0;
}
class Handler final: public IUICommandHandler {
    std::atomic<ULONG> refs{1};
    HWND hwnd;
public:
    explicit Handler(HWND w):hwnd(w){}
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** out) override {
        if(!out)return E_POINTER; *out=nullptr;
        if(iid!=IID_IUnknown && iid!=fbHandlerIID)return E_NOINTERFACE;
        *out=static_cast<IUICommandHandler*>(this);AddRef();return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override{return ++refs;}
    ULONG STDMETHODCALLTYPE Release() override{auto n=--refs;if(!n)delete this;return n;}
    HRESULT STDMETHODCALLTYPE Execute(UINT32 id,UI_EXECUTIONVERB verb,const PROPERTYKEY*,const PROPVARIANT*,IUISimplePropertySet*) override{
        if(custom(id)&&id>=30002&&verb==UI_EXECUTIONVERB_EXECUTE){
            Wh_Log(L"FileBatch execute %u",id);
            MessageBoxW(hwnd,labels[id-30000],L"FileBatch native callback (test only)",MB_OK);
        }
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE UpdateProperty(UINT32 id,const PROPERTYKEY& key,const PROPVARIANT*,PROPVARIANT* out) override{
        if(!custom(id)||!out)return E_NOTIMPL;
        if(IsEqualGUID(key.fmtid,fbLabelFormat) && key.pid==VT_LPWSTR)return fbString(labels[id-30000],out);
        if(IsEqualGUID(key.fmtid,fbEnabledFormat) && key.pid==VT_BOOL)return fbEnabled(out);
        return E_NOTIMPL;
    }
};
class App final: public IUIApplication {
    std::atomic<ULONG> refs{1};
    IUIApplication* inner;
    Handler* handler;
public:
    bool active=false;
    App(IUIApplication* a,HWND w):inner(a),handler(new(std::nothrow) Handler(w)){inner->AddRef();}
    ~App(){if(handler)handler->Release();inner->Release();}
    bool valid()const{return handler!=nullptr;}
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** out)override{
        if(!out)return E_POINTER;*out=nullptr;
        if(iid==IID_IUnknown||iid==fbAppIID){*out=static_cast<IUIApplication*>(this);AddRef();return S_OK;}
        return E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef()override{return ++refs;}
    ULONG STDMETHODCALLTYPE Release()override{auto n=--refs;if(!n)delete this;return n;}
    HRESULT STDMETHODCALLTYPE OnViewChanged(UINT32 id,UI_VIEWTYPE type,IUnknown* v,UI_VIEWVERB verb,INT32 reason)override{
        return inner->OnViewChanged(id,type,v,verb,reason);
    }
    HRESULT STDMETHODCALLTYPE OnCreateUICommand(UINT32 id,UI_COMMANDTYPE type,IUICommandHandler** out)override{
        if(active&&custom(id)&&handler){if(!out)return E_POINTER;*out=handler;handler->AddRef();Wh_Log(L"FileBatch create %u",id);return S_OK;}
        return inner->OnCreateUICommand(id,type,out);
    }
    HRESULT STDMETHODCALLTYPE OnDestroyUICommand(UINT32 id,UI_COMMANDTYPE type,IUICommandHandler* h)override{
        if(custom(id)&&h==handler)return S_OK;
        return inner->OnDestroyUICommand(id,type,h);
    }
};
// Wrap only framework instances returned directly for IUIFramework.
// No global vtable writes; all ordinary calls delegate to the real framework.
class Framework final: public IUIFramework {
    std::atomic<ULONG> refs{1};
    IUIFramework* inner;
    App* app=nullptr;
public:
    explicit Framework(IUIFramework* p):inner(p){}
    ~Framework(){inner->Release();if(app)app->Release();}
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** out)override{
        if(!out)return E_POINTER;*out=nullptr;
        if(iid==IID_IUnknown||iid==fbFrameworkIID){*out=static_cast<IUIFramework*>(this);AddRef();return S_OK;}
        return E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef()override{return ++refs;}
    ULONG STDMETHODCALLTYPE Release()override{auto n=--refs;if(!n)delete this;return n;}
    HRESULT STDMETHODCALLTYPE Initialize(HWND w,IUIApplication* a)override{
        if(!a||app)return inner->Initialize(w,a);
        auto p=new(std::nothrow) App(a,w);
        if(!p||!p->valid()){if(p)p->Release();return inner->Initialize(w,a);}
        auto hr=inner->Initialize(w,p);
        if(SUCCEEDED(hr))app=p;else p->Release();
        return hr;
    }
    HRESULT STDMETHODCALLTYPE Destroy()override{auto hr=inner->Destroy();if(app){app->Release();app=nullptr;}return hr;}
    HRESULT STDMETHODCALLTYPE LoadUI(HINSTANCE module,LPCWSTR name)override{
        if(app&&resources&&OriginalMatches(module,name)){
            app->active=true;
            Wh_Log(L"FileBatch loading VM candidate");
            auto hr=inner->LoadUI(resources,L"EXPLORER_RIBBON");
            Wh_Log(L"FileBatch candidate LoadUI HRESULT=0x%08lx",(unsigned long)hr);
            // Do not retry a partially initialized framework in place.
            return hr;
        }
        return inner->LoadUI(module,name);
    }
    HRESULT STDMETHODCALLTYPE GetView(UINT32 id,REFIID iid,void** out)override{return inner->GetView(id,iid,out);}
    HRESULT STDMETHODCALLTYPE GetUICommandProperty(UINT32 id,const PROPERTYKEY& key,PROPVARIANT* out)override{return inner->GetUICommandProperty(id,key,out);}
    HRESULT STDMETHODCALLTYPE SetUICommandProperty(UINT32 id,const PROPERTYKEY& key,const PROPVARIANT& value)override{return inner->SetUICommandProperty(id,key,value);}
    HRESULT STDMETHODCALLTYPE InvalidateUICommand(UINT32 id,UI_INVALIDATIONS flags,const PROPERTYKEY* key)override{return inner->InvalidateUICommand(id,flags,key);}
    HRESULT STDMETHODCALLTYPE FlushPendingInvalidations()override{return inner->FlushPendingInvalidations();}
    HRESULT STDMETHODCALLTYPE SetModes(INT32 modes)override{return inner->SetModes(modes);}
};
using CreateFn=decltype(&CoCreateInstance);
static CreateFn originalCreate;
static HRESULT WINAPI CreateHook(REFCLSID cls,IUnknown* outer,DWORD ctx,REFIID iid,LPVOID* out){
    auto hr=originalCreate(cls,outer,ctx,iid,out);
    if(SUCCEEDED(hr)&&out&&*out&&!outer&&cls==ribbonClass&&iid==fbFrameworkIID){
        auto p=new(std::nothrow) Framework(static_cast<IUIFramework*>(*out));
        if(p){*out=static_cast<IUIFramework*>(p);Wh_Log(L"FileBatch framework wrapped");}
    }
    return hr;
}
BOOL Wh_ModInit(){
    wchar_t path[MAX_PATH]{};
    swprintf(path,MAX_PATH,L"%lsvm-opt-in.txt",root);
    if(GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES){Wh_Log(L"VM opt-in absent; inactive");return FALSE;}
    swprintf(path,MAX_PATH,L"%lsFileBatchRibbonResources.dll",root);
    resources=LoadLibraryExW(path,nullptr,LOAD_LIBRARY_AS_DATAFILE|LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    if(!resources)return FALSE;
    if(!FindResourceW(resources,L"EXPLORER_RIBBON",L"UIFILE"))return FALSE;
    // Existing COM objects may outlive mod disable. Pin code and resource mapping until process exit.
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,
        reinterpret_cast<LPCWSTR>(&Wh_ModInit),&selfPin))return FALSE;
    auto address=GetProcAddress(GetModuleHandleW(L"ole32.dll"),"CoCreateInstance");
    if(!address)return FALSE;
    return Wh_SetFunctionHook(reinterpret_cast<void*>(address),reinterpret_cast<void*>(CreateHook),reinterpret_cast<void**>(&originalCreate));
}
void Wh_ModUninit(){Wh_Log(L"FileBatch disabled; restart Explorer to release existing wrappers");}
