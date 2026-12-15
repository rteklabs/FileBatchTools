// ==WindhawkMod==
// @id filebatch-native-ribbon
// @name FileBatch Native Ribbon (experimental VM only)
// @description Custom Explorer ribbon and selected-file operation bridge
// @version 0.0.5
// @author rteklabs
// @include explorer.exe
// @architecture x86-64
// @compilerOptions -lole32 -luuid -lbcrypt -lpropsys -loleaut32 -lgdi32 -lwindowscodecs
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
#include <vector>
#include <string>
#include <exdisp.h>
#include <shldisp.h>
#include <wincodec.h>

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

// Obtain the selected filesystem items from the specific Explorer frame.
// ShellWindows is used on the originating STA; no foreground-window guessing.
static bool LaunchSelected(HWND hwnd, UINT32 id) {
    IShellWindows* windows=nullptr;
    HRESULT hr=CoCreateInstance(CLSID_ShellWindows,nullptr,CLSCTX_ALL,IID_IShellWindows,reinterpret_cast<void**>(&windows));
    if(FAILED(hr)||!windows)return false;
    std::vector<std::wstring> paths;
    long count=0; windows->get_Count(&count);
    unsigned matches=0;
    for(long i=0;i<count;++i){
        VARIANT index{};index.vt=VT_I4;index.lVal=i;
        IDispatch* dispatch=nullptr;
        if(FAILED(windows->Item(index,&dispatch))||!dispatch)continue;
        IWebBrowser2* browser=nullptr;
        if(SUCCEEDED(dispatch->QueryInterface(IID_IWebBrowser2,reinterpret_cast<void**>(&browser)))&&browser){
            SHANDLE_PTR candidate=0;
            if(SUCCEEDED(browser->get_HWND(&candidate))&&reinterpret_cast<HWND>(candidate)==GetAncestor(hwnd,GA_ROOT)){
                ++matches;
                IDispatch* document=nullptr;
                if(SUCCEEDED(browser->get_Document(&document))&&document){
                    IShellFolderViewDual* view=nullptr;
                    if(SUCCEEDED(document->QueryInterface(IID_IShellFolderViewDual,reinterpret_cast<void**>(&view)))&&view){
                        FolderItems* items=nullptr;
                        if(SUCCEEDED(view->SelectedItems(&items))&&items){
                            long n=0;items->get_Count(&n);
                            for(long j=0;j<n;++j){
                                VARIANT itemIndex{};itemIndex.vt=VT_I4;itemIndex.lVal=j;
                                FolderItem* item=nullptr;
                                if(SUCCEEDED(items->Item(itemIndex,&item))&&item){
                                    BSTR path=nullptr;
                                    VARIANT_BOOL filesystem=VARIANT_FALSE;
                                    if(SUCCEEDED(item->get_IsFileSystem(&filesystem))&&filesystem==VARIANT_TRUE&&SUCCEEDED(item->get_Path(&path))&&path){
                                        DWORD attr=GetFileAttributesW(path);
                                        if(attr!=INVALID_FILE_ATTRIBUTES&&!(attr&FILE_ATTRIBUTE_DIRECTORY)&&wcspbrk(path,L"\r\n")==nullptr)
                                            paths.emplace_back(path,SysStringLen(path));
                                        SysFreeString(path);
                                    }
                                    item->Release();
                                }
                            }
                            items->Release();
                        }
                        view->Release();
                    }
                    document->Release();
                }
            }
            browser->Release();
        }
        dispatch->Release();
    }
    windows->Release();
    if(matches!=1||paths.empty()){
        MessageBoxW(hwnd,L"Select one or more files in this Explorer window. Folders and ambiguous windows are not processed.",L"FileBatch Tools",MB_OK|MB_ICONINFORMATION);
        return true;
    }
    // Manifest has the same UTF-16 contract as the proven Classic Explorer toolbar.
    wchar_t temp[MAX_PATH]{}, manifest[MAX_PATH]{};
    DWORD n=GetTempPathW(MAX_PATH,temp);
    if(!n||n>=MAX_PATH||!GetTempFileNameW(temp,L"FBT",0,manifest))return false;
    HANDLE file=CreateFileW(manifest,GENERIC_WRITE,0,nullptr,TRUNCATE_EXISTING,FILE_ATTRIBUTE_TEMPORARY,nullptr);
    if(file==INVALID_HANDLE_VALUE){DeleteFileW(manifest);return false;}
    auto write=[&](const void* data,DWORD size){DWORD actual=0;return WriteFile(file,data,size,&actual,nullptr)&&actual==size;};
    const wchar_t bom=0xfeff;
    bool ok=write(&bom,sizeof(bom));
    for(const auto& path:paths){
        if(path.size()>32767){ok=false;break;}
        ok=ok&&write(path.data(),static_cast<DWORD>(path.size()*sizeof(wchar_t)))&&write(L"\r\n",4);
    }
    CloseHandle(file);
    if(!ok){DeleteFileW(manifest);return false;}
    const wchar_t* mode=id==30002?L"rename":id==30003?L"convert":L"jpeg";
    const wchar_t* python=L"C:\\Python314\\pythonw.exe";
    const wchar_t* script=L"D:\\Scripts\\FileBatchTools\\filebatch.pyw";
    std::wstring command=L"\""+std::wstring(python)+L"\" \""+script+L"\" --toolbar "+mode+L" \""+manifest+L"\"";
    STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION pi{};
    if(!CreateProcessW(python,&command[0],nullptr,nullptr,FALSE,0,nullptr,L"D:\\Scripts\\FileBatchTools",&si,&pi)){
        DeleteFileW(manifest);return false;
    }
    CloseHandle(pi.hThread);CloseHandle(pi.hProcess);
    Wh_Log(L"FileBatch launched mode=%ls files=%u",mode,static_cast<unsigned>(paths.size()));
    return true;
}


struct FbImage;
struct FbImageFactory : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE CreateImage(HBITMAP, INT32, FbImage**) = 0;
};
static constexpr GUID fbImageFactoryCLSID={0x0f7434b6,0x59b6,0x4250,{0x99,0x9e,0xd1,0x68,0xd6,0xae,0x42,0x93}};
static constexpr GUID fbImageFactoryIID={0x18aba7f3,0x4c1c,0x4ba2,{0xbf,0x6c,0xf5,0xc3,0x32,0x6f,0xa8,0x16}};
static constexpr GUID fbLargeImageFormat={7,0x7363,0x696e,{0x84,0x41,0x79,0x8a,0xcf,0x5a,0xeb,0xb7}};
static constexpr GUID fbSmallImageFormat={9,0x7363,0x696e,{0x84,0x41,0x79,0x8a,0xcf,0x5a,0xeb,0xb7}};


// Decode PNG into a top-down, 32-bit premultiplied BGRA DIB for UIRibbon.
// No WPF or managed runtime inside Explorer.
static HBITMAP LoadPngIcon(const wchar_t* path, UINT expectedSize) {
    IWICImagingFactory* wic=nullptr;
    IWICBitmapDecoder* decoder=nullptr;
    IWICBitmapFrameDecode* frame=nullptr;
    IWICFormatConverter* converter=nullptr;
    HBITMAP bitmap=nullptr;
    void* pixels=nullptr;
    UINT w=0,h=0;
    HRESULT hr=CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,
        IID_IWICImagingFactory,reinterpret_cast<void**>(&wic));
    if(SUCCEEDED(hr))hr=wic->CreateDecoderFromFilename(path,nullptr,GENERIC_READ,WICDecodeMetadataCacheOnLoad,&decoder);
    if(SUCCEEDED(hr))hr=decoder->GetFrame(0,&frame);
    if(SUCCEEDED(hr))hr=frame->GetSize(&w,&h);
    if(SUCCEEDED(hr)&&(w!=expectedSize||h!=expectedSize))hr=E_INVALIDARG;
    if(SUCCEEDED(hr))hr=wic->CreateFormatConverter(&converter);
    if(SUCCEEDED(hr))hr=converter->Initialize(frame,GUID_WICPixelFormat32bppPBGRA,
        WICBitmapDitherTypeNone,nullptr,0.0,WICBitmapPaletteTypeCustom);
    if(SUCCEEDED(hr)){
        BITMAPINFO info{};
        info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
        info.bmiHeader.biWidth=static_cast<LONG>(w);
        info.bmiHeader.biHeight=-static_cast<LONG>(h);
        info.bmiHeader.biPlanes=1;
        info.bmiHeader.biBitCount=32;
        info.bmiHeader.biCompression=BI_RGB;
        bitmap=CreateDIBSection(nullptr,&info,DIB_RGB_COLORS,&pixels,nullptr,0);
        if(!bitmap||!pixels)hr=E_OUTOFMEMORY;
    }
    if(SUCCEEDED(hr))hr=converter->CopyPixels(nullptr,w*4,w*h*4,static_cast<BYTE*>(pixels));
    if(SUCCEEDED(hr)){
        UINT visible=0,transparent=0;
        const BYTE* data=static_cast<const BYTE*>(pixels);
        for(UINT i=0;i<w*h;++i){
            if(data[i*4+3])++visible;else ++transparent;
        }
        Wh_Log(L"FileBatch PNG decoded %u x %u visible=%u transparent=%u",w,h,visible,transparent);
        if(!visible||!transparent)hr=E_FAIL;
    }
    if(converter)converter->Release();
    if(frame)frame->Release();
    if(decoder)decoder->Release();
    if(wic)wic->Release();
    if(FAILED(hr)){
        if(bitmap)DeleteObject(bitmap);
        Wh_Log(L"FileBatch PNG decode failed hr=0x%08lx",(unsigned long)hr);
        return nullptr;
    }
    return bitmap;
}

static HRESULT IconProperty(UINT32 id,bool large,PROPVARIANT* out){
    wchar_t path[MAX_PATH]{};
    swprintf(path,MAX_PATH,L"%lsicons\\%u-%u.png",root,id,large?32:16);
    HBITMAP bitmap=LoadPngIcon(path,large?32:16);
    if(!bitmap){Wh_Log(L"FileBatch icon load failed id=%u large=%d error=%lu",id,large,GetLastError());return E_NOTIMPL;}
    FbImageFactory* factory=nullptr;
    HRESULT hr=CoCreateInstance(fbImageFactoryCLSID,nullptr,CLSCTX_INPROC_SERVER,fbImageFactoryIID,reinterpret_cast<void**>(&factory));
    if(FAILED(hr)||!factory){Wh_Log(L"FileBatch icon factory failed hr=0x%08lx",(unsigned long)hr);DeleteObject(bitmap);return FAILED(hr)?hr:E_FAIL;}
    FbImage* image=nullptr;
    hr=factory->CreateImage(bitmap,1,&image); // UI_OWNERSHIP_COPY
    factory->Release();
    DeleteObject(bitmap);
    Wh_Log(L"FileBatch icon factory result id=%u large=%d hr=0x%08lx",id,large,(unsigned long)hr);
    if(FAILED(hr)||!image)return FAILED(hr)?hr:E_FAIL;
    *out={};out->vt=VT_UNKNOWN;out->punkVal=reinterpret_cast<IUnknown*>(image);
    return S_OK;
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
            bool launched=false;
            try { launched=LaunchSelected(hwnd,id); } catch(...) { Wh_Log(L"FileBatch selection bridge exception"); }
            if(!launched) MessageBoxW(hwnd,L"Unable to launch FileBatch Tools. Check the Python and application paths.",L"FileBatch Tools",MB_OK|MB_ICONERROR);
        }
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE UpdateProperty(UINT32 id,const PROPERTYKEY& key,const PROPVARIANT*,PROPVARIANT* out) override{
        if(!custom(id)||!out)return E_NOTIMPL;
        if(IsEqualGUID(key.fmtid,fbLabelFormat) && key.pid==VT_LPWSTR)return fbString(labels[id-30000],out);
        if(IsEqualGUID(key.fmtid,fbEnabledFormat) && key.pid==VT_BOOL)return fbEnabled(out);
        if(id>=30002 && key.pid==VT_UNKNOWN){
            Wh_Log(L"FileBatch image property request id=%u key=%lu",id,key.fmtid.Data1);
            if(IsEqualGUID(key.fmtid,fbLargeImageFormat))return IconProperty(id,true,out);
            if(IsEqualGUID(key.fmtid,fbSmallImageFormat))return IconProperty(id,false,out);
        }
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
    Wh_Log(L"FileBatch native v0.0.5 init");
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
