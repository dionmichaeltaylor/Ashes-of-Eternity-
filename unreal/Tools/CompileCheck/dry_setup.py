"""Runs stages of Tools/setup_project.py without Unreal: a stand-in answers every call, and each piece of shader code is put through a real compiler.
Finds misspelt names, missing files, broken joins and shader errors before they cost an import. It cannot tell how anything looks.
Each stage runs twice: the second time nothing may be made again.
   python3 dry_setup.py [stage ...]          Needs glslangValidator (package glslang-tools)."""
import sys, types, os, re, subprocess, tempfile, collections, runpy, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE+'/../..'); SH = []; BAD = []; ASSETS = {}; WANT = sys.argv[1:]
SIZE = dict(MaterialExpressionPerInstanceCustomData3Vector=3, MaterialExpressionWorldPosition=3, MaterialExpressionPreSkinnedPosition=3, MaterialExpressionVertexColor=3, MaterialExpressionTextureCoordinate=2, MaterialExpressionTime=1, MaterialExpressionScalarParameter=1, MaterialExpressionConstant=1, MaterialExpressionConstant3Vector=3, MaterialExpressionVectorParameter=3, MaterialExpressionVertexNormalWS=3, MaterialExpressionPixelNormalWS=3, MaterialExpressionCameraVectorWS=3, MaterialExpressionCameraPositionWS=3, MaterialExpressionPerInstanceRandom=1, MaterialExpressionPerInstanceCustomData=1, MaterialExpressionDecalColor=4, MaterialExpressionDepthFade=1, MaterialExpressionPixelDepth=1, MaterialExpressionTransform=3, MaterialExpressionShadowReplace=1, MaterialExpressionAppendVector=4)
class Thing: # answers to anything
    def __init__(s, kind='Thing', **k): s.__dict__['kind'], s.__dict__['p'] = kind, dict(k)
    def __getattr__(s, n):
        if n.startswith('__'): raise AttributeError(n)
        if n in s.p: return s.p[n]
        return Thing(n)
    def __call__(s, *a, **k): return Thing(s.kind)
    def __setattr__(s, n, v): s.p[n] = v
    def set_editor_property(s, n, v): s.p[n] = v
    def get_editor_property(s, n): return s.p.get(n, [] if n in ('materials', 'static_materials', 'vector_parameters', 'scalar_parameters', 'motions') else Thing(n))
    def get_name(s): return s.p.get('name', s.kind)
    def get_path_name(s): return s.p.get('path', '/Dry/'+s.get_name())
    def export_text(s): return s.kind+repr(sorted(s.p))
    def __iter__(s): return iter(())
    def __bool__(s): return True
    def __len__(s): return 0
    def __float__(s): return 1.
    def __int__(s): return 1
    __index__ = __int__
    def __str__(s): return '<%s>' % s.kind
    def _n(s, *a): return 1.
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __neg__ = _n
    __lt__ = lambda s, o: False; __gt__ = lambda s, o: False; __le__ = __ge__ = lambda s, o: True
    def get_component_by_class(s, k): return Thing('Component')
    def get_owner(s): return Thing('Actor')
class Kind(type):
    def __getattr__(c, n):
        if n.startswith('__'): raise AttributeError(n)
        return Thing(c.__name__+'.'+n) if n.isupper() or '_' in n and n.split('_')[0].isupper() else (lambda *a, **k: Thing(n))
def kind(n): return Kind(n, (Thing,), {'__init__': lambda s, *a, **k: Thing.__init__(s, n, **k)})
class Unreal(types.ModuleType):
    def __getattr__(s, n):
        if n.startswith('__'): raise AttributeError(n)
        setattr(s, n, kind(n)); return s.__dict__[n]
u = Unreal('unreal'); sys.modules['unreal'] = u
class EAL:
    does_asset_exist = staticmethod(lambda p: p.split('.')[0] in ASSETS or p.startswith(('/Engine', '/Game/Maps/Greyhaven_Lane'))); load_asset = staticmethod(lambda p: ASSETS.setdefault(p.split('.')[0], Thing('asset', name=p.rsplit('/', 1)[1], path=p.split('.')[0]))); save_loaded_asset = staticmethod(lambda a: isinstance(a, Thing) or BAD.append('saving nothing: %r' % (a,))); save_directory = staticmethod(lambda p: True); does_directory_exist = staticmethod(lambda p: False); list_assets = staticmethod(lambda *a: []); duplicate_asset = staticmethod(lambda a, b: ASSETS.setdefault(b, Thing('asset', name=b))); delete_asset = staticmethod(lambda a: True)
def size_of(n, pin):
    if n.kind == 'MaterialExpressionTextureObject': return 'T'
    if n.kind == 'MaterialExpressionCustom':
        if pin and pin not in ('', 'return'):
            q = [o for o in n.p.get('additional_outputs', []) if o.p['output_name'] == pin]
            if not q: BAD.append('%s has no output called %s' % (n.p.get('where'), pin)); return 1
            return int(str(q[0].p['output_type'])[-2])
        return int(str(n.p['output_type'])[-2])
    if n.kind == 'MaterialExpressionVertexInterpolator': return n.p.get('size', 3)
    if n.kind == 'MaterialExpressionCollectionParameter': return 4 if n.p.get('parameter_name') in ('Cutaway', 'Wind') else 1
    if n.kind == 'MaterialExpressionTextureSample': return {'': 3, 'RGB': 3, 'RGBA': 4}.get(pin, 1)
    if n.kind in ('MaterialExpressionVectorParameter', 'MaterialExpressionVertexColor', 'MaterialExpressionDecalColor') and len(pin) == 1 and pin in 'RGBA': return 1
    if n.kind == 'MaterialExpressionMultiply': return 3
    if n.kind not in SIZE: BAD.append('no size known for '+n.kind)
    return SIZE.get(n.kind, 3)
class MEL:
    @staticmethod
    def create_material_expression(m, k, x=0, y=0): n = Thing(k.__name__); n.p['where'] = m.get_name(); m.p.setdefault('nodes', []).append(n); return n
    @staticmethod
    def connect_material_expressions(a, out, b, pin):
        if b.kind == 'MaterialExpressionCustom':
            names = [i.p['input_name'] for i in b.p['inputs']]
            if pin not in names: BAD.append('%s: no input %s' % (b.p['where'], pin)); return False
            b.p.setdefault('from', {})[pin] = (a, out)
        elif b.kind == 'MaterialExpressionVertexInterpolator': b.p['size'] = size_of(a, out)
        size_of(a, out); return True
    @staticmethod
    def connect_material_property(n, pin, prop): size_of(n, pin); return True
    @staticmethod
    def delete_all_material_expressions(m): m.p['nodes'] = []
    @staticmethod
    def get_scalar_parameter_names(m): return [n.p['parameter_name'] for n in m.p.get('nodes', []) if n.kind == 'MaterialExpressionScalarParameter']
    get_material_expression_input_names = staticmethod(lambda n: ['Input']); set_base_material_usage = staticmethod(lambda *a: True); set_material_instance_parent = staticmethod(lambda i, p: isinstance(p, Thing) or BAD.append('instance without parent')); set_material_instance_scalar_parameter_value = staticmethod(lambda *a: True)
    @staticmethod
    def recompile_material(m): SH.extend((m.get_name(), n) for n in m.p.get('nodes', []) if n.kind == 'MaterialExpressionCustom'); return []
class TOOL:
    @staticmethod
    def create_asset(n, folder, k, f): a = Thing(k.__name__, name=n, path=folder+'/'+n); ASSETS[folder+'/'+n] = a; return a
    @staticmethod
    def import_asset_tasks(tasks):
        for t in tasks:
            f = str(t.p.get('filename', '')); os.path.exists(f) or BAD.append('missing file '+f); n = t.p.get('destination_name') or os.path.splitext(os.path.basename(f))[0]; a = ASSETS.setdefault(str(t.p.get('destination_path'))+'/'+n, Thing('imported', name=n, path=str(t.p.get('destination_path'))+'/'+n)); a.p.setdefault('file', f); t.p['imported_object_paths'] = [str(t.p.get('destination_path'))+'/'+n+'.'+n]
class Paths: project_dir = staticmethod(lambda: ROOT); convert_relative_path_to_full = staticmethod(lambda p: p)
class AH: get_asset_tools = staticmethod(lambda: TOOL)
def enum(name, **k): return type(name, (), k)
OT = type('CustomMaterialOutputType', (), {'CMOT_FLOAT%d' % i: Thing('CMOT_FLOAT%d' % i) for i in (1, 2, 3, 4)})
for k, v in dict(EditorAssetLibrary=EAL, MaterialEditingLibrary=MEL, Paths=Paths, AssetToolsHelpers=AH, CustomMaterialOutputType=OT, load_class=lambda a, p: kind(p.split('.')[-1]), load_asset=EAL.load_asset, log=lambda *a: None, log_warning=lambda *a: None, log_error=lambda *a: None).items(): setattr(u, k, v)
for n in ('AOESurface', 'AOEMovingAir', 'AOEFixtureKind', 'AOEResidentRole'): getattr(u, n)
HEAD = '''#define Texture2DSample(T, S, U) T.Sample(S, U)
#define Texture2DSampleLevel(T, S, U, L) T.SampleLevel(S, U, L)
#define Texture2DSampleBias(T, S, U, L) T.SampleBias(S, U, L)
#define MaterialFloat float
#define MaterialFloat3 float3
struct FView { float3 ViewForward; uint StateFrameIndexMod8; float3 PreViewTranslation; float GameTime; float RealTime; float3 WorldCameraOrigin; };
cbuffer C : register(b0) { FView View; };
struct FPar { float4 SvPosition; float2 TexCoords0; float3 WorldPosition; float3x3 TangentToWorld; };
'''
def check():
    tmp = tempfile.mkdtemp(); seen = set(); good = 0
    for where, n in SH:
        code = n.p['code']; key = (where, code)
        if key in seen: continue
        seen.add(key); T = lambda k: 'float' if k == 1 else 'float%d' % k; args, call, glob = [], [], ''; fr = n.p.get('from', {})
        for i in n.p['inputs']:
            nm = i.p['input_name']
            if nm not in fr: BAD.append('%s: input %s is not joined' % (where, nm)); continue
            k = size_of(*fr[nm])
            if k == 'T': glob += 'Texture2D %s : register(t%d); SamplerState %sSampler : register(s%d);\n' % (nm, len(args), nm, len(args)); args.append(''); continue
            args.append('%s %s' % (T(k), nm)); call.append('(%s)0.37' % T(k))
        outs = [(o.p['output_name'], int(str(o.p['output_type'])[-2])) for o in n.p.get('additional_outputs', [])]; res = int(str(n.p['output_type'])[-2]); lets = ''.join('%s o_%s = (%s)0; ' % (T(k), a, T(k)) for a, k in outs); sig = ', '.join([a for a in args if a]+['inout %s %s' % (T(k), a) for a, k in outs]); body = code if re.search(r'\breturn\b', code) else 'return '+code+';'
        m = re.search(r'^struct F \{.*?^\} fn;', body, re.S | re.M) # this compiler wrongly calls a struct inside a function recursive
        if m: glob += m.group(0).replace('} fn;', '};')+'\n'; body = body.replace(m.group(0), 'F fn;')
        src = HEAD+glob+'%s fn_(FPar Parameters%s) {\n%s\n}\nfloat4 main(float4 pos : SV_Position) : SV_Target { FPar P = (FPar)0; P.SvPosition = pos; %s %s r = fn_(%s); return (float4)(r%s)%s; }\n' % (T(res), ', '+sig if sig else '', body, lets, T(res), ', '.join(['P']+call+['o_'+a for a, _ in outs]), '' if res == 1 else '.x', ''.join('+(float4)(o_%s%s)' % (a, '' if k == 1 else '.x') for a, k in outs))
        f = tmp+'/%s.frag' % re.sub(r'\W', '_', where); open(f, 'w').write(src); r = subprocess.run(['glslangValidator', '-D', '-V', '-S', 'frag', '-e', 'main', '-o', '/dev/null', f], capture_output=True, text=True); err = [l for l in r.stdout.splitlines() if 'ERROR' in l and 'compilation errors' not in l and 'No code' not in l]
        if err: BAD.append('shader in %s: %s' % (where, ' | '.join(err[:2]).replace(tmp, '')[:300]))
        else: good += 1
    print(good, 'of', len(seen), 'pieces of shader code compile')
if __name__ == '__main__':
    s = open(ROOT+'/Tools/setup_project.py').read(); i = s.rindex('\nmain()'); ns = {'__name__': 'setup_project', '__file__': ROOT+'/Tools/setup_project.py'}; exec(compile(s[:i], 'setup_project.py', 'exec'), ns)
    import traceback
    for st in ns['STAGES']:
        if WANT and st.__name__ not in WANT: continue
        kept = ns['receipts']; kept.path = '/dev/null'
        try:
            st(); first = kept.made; kept.made = 0; st(); again = kept.made; kept.made = 0; print('ran', st.__name__, first, 'made, then', again)
            if again: BAD.append('%s makes %d things again though nothing changed' % (st.__name__, again))
        except Exception: BAD.append('%s stopped: %s' % (st.__name__, traceback.format_exc()[-700:])); print('STOPPED', st.__name__)
    check(); print('\n'.join('  - '+b for b in dict.fromkeys(BAD)) or 'nothing wrong found'); sys.exit(1 if BAD else 0)
