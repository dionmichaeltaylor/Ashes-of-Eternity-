"""Runs Unreal's own header tool over the game and the engine modules it uses, then a real C++ compiler over the game's files.
   python3 check.py PROJECT_DIR [--gen] [--editor] [--shadow] [files...]"""
import os,re,sys,json,glob,subprocess,concurrent.futures as cf
E='/home/claude/unrealengine/unrealengine/Engine'; S=E+'/Source'; W='/home/claude/work/uecheck'; P=os.path.abspath(sys.argv[1]); ED='--editor' in sys.argv; OUT=W+('/gen_ed' if ED else '/gen'); NAME=os.path.basename(glob.glob(P+'/*.uproject')[0])[:-9]
SKIP={'IOS','Android','Mac','Apple','Windows','Win64','TVOS','VisionOS','Hololens','PS4','PS5','XboxOne','Switch','D3D','Web','Emscripten'}
ROOTS=[(S+'/Runtime','EngineRuntime')]+([(S+'/Developer','EngineDeveloper'),(S+'/Editor','EngineEditor')] if ED else [(S+'/Developer','EngineDeveloper')])
PLUG=['EnhancedInput','Runtime/GameplayAbilities','FX/Niagara','Runtime/StateTree','Runtime/GameplayStateTree','Runtime/PropertyBindingUtils','Runtime/DataRegistry','FX/Cascade']
def mods():
    r=[]
    for root,t in ROOTS+[(E+'/Plugins/'+p,'EngineRuntime') for p in PLUG]:
        for b in glob.glob(root+'/**/*.Build.cs',recursive=True):
            n=os.path.basename(b)[:-9]; d=os.path.dirname(b); 
            if any(k in d.split('/') for k in SKIP) or '/Tests/' in b: continue
            if t=='EngineRuntime' and '/Plugins/' in d and re.search('Editor$|Tests?$|TestSuite',n) and not ED: continue
            if not ED and re.search('EditorModule$|BlueprintNodes$|^ModelViewViewModel|UncookedOnly',n): continue
            if t=='EngineDeveloper' and not ED and n not in ('TraceBasedDebuggers','TraceBasedDebuggersRuntime','TargetPlatform','DesktopPlatform','DerivedDataCache','AnimationDataController','TextureCompressor','PhysicsUtilities','SkeletalMeshUtilitiesCommon','MaterialUtilities','ToolWidgets','CollectionManager','DirectoryWatcher','UncontrolledChangelists'): continue
            r.append((n,d,t))
    r.append((NAME,P+'/Source/'+NAME,'GameRuntime')); return r
M=mods(); names=[m[0] for m in M]
def heads(d,sub):
    o=[]
    for r,ds,fs in os.walk(d+'/'+sub if sub else d):
        ds[:]=[x for x in ds if x not in SKIP and x!='Tests']
        for f in fs:
            if f.endswith('.h'):
                p=r+'/'+f
                try: t=open(p,errors='ignore').read()
                except: continue
                if '.generated.h"' in t: o.append(p)
    return sorted(o)
def gen():
    ms=[]
    for n,d,t in M:
        game=t=='GameRuntime'; c,pu,i,pr=heads(d,'Classes'),heads(d,'Public'),heads(d,'Internal'),heads(d,'Private')
        if game: pu=heads(d,''); pr=[]
        if not(c or pu or i or pr): continue
        od=f'{OUT}/{n}'; os.makedirs(od,exist_ok=True); ms.append(dict(Name=n,ModuleType=t,BaseDirectory=d,IncludePaths=[S,d+'/Public',d+'/Classes',d+'/Internal',d+'/Private',d],OutputDirectory=od,ClassesHeaders=c,PublicHeaders=pu,InternalHeaders=i,PrivateHeaders=pr,PublicDefines=[],GeneratedCPPFilenameBase=f'{od}/{n}.gen',SaveExportedHeaders=True,UHTGeneratedCodeVersion='V1',ModuleDependencies=[],AllowUETypesInNamespaces=True,MinimizeGeneratedIncludes='bMinimizeGeneratedIncludes = true' in open(glob.glob(d+'/*.Build.cs')[0]).read()))
    pri=['CoreUObject','CoreOnline','InputCore','Engine']; ms.sort(key=lambda m:(pri.index(m['Name']) if m['Name'] in pri else 9))
    j=dict(IsGameTarget=not ED,RootLocalPath=os.path.dirname(E),TargetName=NAME+('Editor' if ED else ''),ExternalDependenciesFile=W+'/ext.deps',Modules=ms,TargetSettings=dict(CompiledInObjectFormat='Params')); json.dump(j,open(W+'/m.uhtmanifest','w'),indent=1); print(len(ms),'modules',sum(len(m['PublicHeaders'])+len(m['ClassesHeaders'])+len(m['PrivateHeaders'])+len(m['InternalHeaders']) for m in ms),'headers')
    r=subprocess.run(['/home/claude/work/uht/bin/Debug/net10.0/uht',P+f'/{NAME}.uproject',W+'/m.uhtmanifest','-NoGoWide'],env=dict(os.environ,UE_ENGINE=E),capture_output=True,text=True); t=r.stdout+r.stderr; open(W+'/uht.log','w').write(t); L=[l for l in t.splitlines() if re.search(r'rror|xception|files written',l)]; print('\n'.join(L[:int(os.environ.get('N','25'))])); print('header tool exit',r.returncode); return r.returncode
if '--gen' in sys.argv or not os.path.isdir(OUT): gen()
inc=[E+'/Shaders/Shared',E+'/Shaders/Public',E+'/Shaders',S,S+'/Runtime',S+'/Developer',S+'/Programs',S+'/Editor']
for n,d,t in M: inc+=[x for x in (d+'/Public',d+'/Classes',d+'/Internal',OUT+'/'+n) if os.path.isdir(x)]
inc+=[P+'/Source/'+NAME]
D=dict(UE_BUILD_DEVELOPMENT=1,UE_BUILD_MINIMAL=0,WITH_EDITOR=int(ED),WITH_EDITORONLY_DATA=int(ED),UE_EDITOR=int(ED),UE_GAME=int(not ED),IS_PROGRAM=0,IS_MONOLITHIC=int(not ED),WITH_ENGINE=1,WITH_UNREAL_DEVELOPER_TOOLS=int(ED),WITH_UNREAL_TARGET_DEVELOPER_TOOLS=int(ED),WITH_APPLICATION_CORE=1,WITH_COREUOBJECT=1,WITH_VERSE=0,WITH_VERSE_BPVM=1,WITH_VERSE_VM=0,WITH_VERSE_COMPILER=0,UE_USE_VERSE_PATHS=0,USE_STATS_WITHOUT_ENGINE=0,WITH_PLUGIN_SUPPORT=1,WITH_ACCESSIBILITY=1,WITH_PERFCOUNTERS=0,WITH_FIXED_TIME_STEP_SUPPORT=1,USE_LOGGING_IN_SHIPPING=0,WITH_LOGGING_TO_MEMORY=0,USE_CACHE_FREED_OS_ALLOCS=1,USE_CHECKS_IN_SHIPPING=0,USE_UTF8_TCHARS=0,USE_ESTIMATED_UTCNOW=0,UE_ALLOW_EXEC_COMMANDS_IN_SHIPPING=0,WITH_SERVER_CODE=1,WITH_PUSH_MODEL=0,WITH_CEF3=0,WITH_LIVE_CODING=0,WITH_CPP_MODULES=0,WITH_PROCESS_PRIORITY_CONTROL=0,USE_MALLOC_FILL_BYTES=1,WITH_STATE_STREAM_ACTOR=0,UE_WITH_DEBUG_INFO=1,ALLOW_CONSOLE_IN_SHIPPING=0,WITH_RELOAD=0,UBT_MODULE_MANIFEST='""',UBT_MODULE_MANIFEST_DEBUGGAME='""',UBT_COMPILED_PLATFORM='Linux',UBT_COMPILED_TARGET='Editor' if ED else 'Game',PLATFORM_LINUX=1,PLATFORM_UNIX=1,LINUX=1,__UNREAL__=1,OVERRIDE_PLATFORM_HEADER_NAME='Linux',UNICODE=1,_UNICODE=1,UE_PROJECT_NAME=NAME,UE_TARGET_NAME=NAME,UE_MODULE_NAME='"%s"'%NAME,UE_PLUGIN_NAME='""',IMPLEMENT_ENCRYPTION_KEY_REGISTRATION=None,IMPLEMENT_SIGNING_KEY_REGISTRATION=None,UE_DEPRECATED_FORGAME='UE_DEPRECATED',UE_DEPRECATED_FORENGINE='UE_DEPRECATED',UE_VALIDATE_FORMAT_STRINGS=1,UE_VALIDATE_INTERNAL_API=1,UE_VALIDATE_EXPERIMENTAL_API=1,UE_IS_ENGINE_MODULE=0,INCLUDE_CHAOS=1,WITH_CHAOS_VISUAL_DEBUGGER=0,CHAOS_DEBUG_NAME=1,PLATFORM_SUPPORTS_VULKAN=0,GPUPARTICLE_LOCAL_VF_ONLY=0,WITH_NAVMESH_CLUSTER_LINKS=0,WITH_NAVMESH_SEGMENT_LINKS=0,WITH_GAMEPLAY_DEBUGGER=0,WITH_GAMEPLAY_DEBUGGER_CORE=0,WITH_GAMEPLAY_DEBUGGER_MENU=0,WITH_GAMEPLAYTASK_DEBUGGER=0,WITH_FREETYPE=0,WITH_HARFBUZZ=0,WITH_RECAST=0,UE_WITH_IRIS=1,UE_NET_HAS_IRIS_FASTARRAY_BINDING=1,WITH_RIGLOGIC=0,UE_ENABLE_ICU=0,UE_ENABLE_ICU_TEST_FALLBACK=0,WITH_ADDITIONAL_CRASH_CONTEXTS=1,UE_WITH_OMNICAPTURE=0,GAMEPLAYABILITIES_BLUEPRINT_SYNC=0,UE_VFS_PATHS='""',UE_WITH_CONSTINIT_UOBJECT=0,UE_AUTORTFM=0,UE_AUTORTFM_ENABLED=0,AUTORTFM_BUILD_SHIPPING=0,WITH_ODSC=0,WITH_LOW_LEVEL_TESTS=0,WITH_TESTS=0,EXPLICIT_TESTS_TARGET=0,VECTORVM_SUPPORTS_EXPERIMENTAL=1,VECTORVM_SUPPORTS_LEGACY=1,UE_WITH_ZEN=0,UE_TRACE_ENABLED=1,UE_MERGED_MODULES=0,UE_WITH_CONSTINIT=0,WITH_HOT_RELOAD=0,UE_USE_COMPACT_SET_AS_DEFAULT=0,UE_USE_SPARSE_SET_STRICT_MODE=0,UE_DEFINE_FORCEINLINE_HINT_TO_INLINE=0,WITH_MULTI_VIEW_SLATE_WINDOW_SUPPORT=0,UE_TRACE_FORCE_ENABLED=0,UE_ALLOW_ENGINE_STDIO_OUTPUT=1,UE_WARNINGS_AS_ERRORS=0,ENABLE_PGO_PROFILE=0,WITH_EXTENDED_TLS=0,WITH_DEV_AUTOMATION_TESTS=1,WITH_PERF_AUTOMATION_TESTS=1,ALLOW_PROFILEGPU_IN_TEST=0,ALLOW_PROFILEGPU_IN_SHIPPING=0)
tp=[S+'/ThirdParty/'+x for x in ('GuidelinesSupportLibrary/GSL-1144/include','AtomicQueue','GSL','TBB/IntelTBB-2019u8/include','LibTiff/Source','rapidjson/include')]; lx=glob.glob(S+'/ThirdParty/Unix/LibCxx/include/c++/v1')
args=['clang++','-std=c++20','-fno-exceptions','-fno-rtti','-msse4.2','-ferror-limit=60','-w','-fms-extensions','-fdelayed-template-parsing' if 0 else '-fno-delayed-template-parsing','-include',OUT+'/defs.h']+(['-nostdinc++','-isystem',lx[0]] if lx else [])+['-I'+i for i in inc]+['-isystem'+t for t in tp if os.path.isdir(t)]
import io; old=open(OUT+'/defs.h').read() if os.path.exists(OUT+'/defs.h') else ''
with io.StringIO() as f:
    for k,v in D.items(): f.write(f'#define {k}{"()" if v is None else ""} {"" if v is None else v}\n')
    for n in names+['TRACELOG']: q=re.sub('[^A-Za-z0-9]','_',n).upper(); f.write(f'#define {q}_API\n#define {q}_NON_ATTRIBUTED_API\n')
    if f.getvalue()!=old: open(OUT+'/defs.h','w').write(f.getvalue())
PCH=OUT+'/pch.h'; import hashlib; key=hashlib.md5((open(OUT+'/defs.h').read()+' '.join(args)).encode()).hexdigest()
if not os.path.exists(PCH): open(PCH,'w').write('#include "EngineSharedPCH.h"\n')
if not os.path.exists(PCH+'.pch') or not os.path.exists(OUT+'/pch.key') or open(OUT+'/pch.key').read()!=key or '--pch' in sys.argv:
    r=subprocess.run(args+['-x','c++-header',PCH,'-o',PCH+'.pch'],capture_output=True,text=True); L=[l for l in r.stderr.splitlines() if ' error: ' in l]; print('shared header',r.returncode); print('\n'.join('   '+l.replace(E,'E')[:260] for l in L[:int(os.environ.get('N','25'))]))
    open(OUT+'/pch.log','w').write(r.stderr)
    if r.returncode: sys.exit(1)
    open(OUT+'/pch.key','w').write(key)
args+=['-fsyntax-only','-include-pch',PCH+'.pch']
HIDDEN = ('Role', 'RemoteRole', 'Owner', 'Instigator', 'OwnedComponents', 'ReplicatedMovement', 'AttachmentReplication', 'ComponentTags') # private in AActor: clang is silent about these, the compiler on the PC is not
if '--shadow' in sys.argv: args=[a for a in args if a!='-w']+['-Wno-everything','-Wshadow-all'] # Unreal's build stops at a name that hides another
def one(p): r=subprocess.run(args+[p],capture_output=True,text=True); return p,r.returncode,r.stderr
fs=[os.path.abspath(a) for a in sys.argv[2:] if not a.startswith('--')] or sorted(glob.glob(P+'/Source/**/*.cpp',recursive=True))+sorted(glob.glob(f'{OUT}/{NAME}/*.gen.cpp'))
bad=0
if '--nocc' not in sys.argv:
    with cf.ThreadPoolExecutor(2) as ex:
        for p,rc,err in ex.map(one,fs):
            L=[l for l in err.splitlines() if ' error: ' in l or ('--shadow' in sys.argv and 'warning:' in l and '/Source/'+NAME in l)]; rc=rc or int(any('-Wshadow' in l for l in L))  # there a hidden name is a failed build, so it is one here (27 December: it was only a line nobody read)
            (rc or '-v' in sys.argv) and print('ok  ' if rc==0 else 'FAIL',p.replace(P+'/Source/','').replace(OUT,'gen')); bad+=rc!=0
            for l in L[:int(os.environ.get('N','8'))]: print('     ',l.replace(E,'E').replace(P,'P')[:300])
    print(len(fs)-bad,'of',len(fs),'files compile')
if '--shadow' in sys.argv:
    import re
    for p in [f for f in sys.argv[1:] if f.endswith('.cpp') and os.path.exists(f)]:
        for n, l in enumerate(open(p, encoding='utf-8'), 1):
            m = re.search(r'\b[A-Z]\w*[\s*&>]+(%s)\s*(=|;|\{|:)' % '|'.join(HIDDEN), l)
            if m and not re.search(r'(->|\.|::|return)\s*%s' % m.group(1), l): print('HIDES a member of AActor:', os.path.basename(p), n, l.strip()[:120])
