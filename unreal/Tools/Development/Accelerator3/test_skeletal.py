"""Actual Blender/A3 inputs. All editor interactions below are simulated."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import unittest

from skeletal_plan import build, checked, digest, hierarchy, read
from skeletal_editor import run

HERE = Path(__file__).resolve().parent
BLENDER = os.environ.get('BLENDER','blender')


class Props:
    def __init__(self, **fields):
        self.fields = fields

    def set_editor_property(self, key, value):
        self.fields[key] = value

    def get_editor_property(self, key):
        return self.fields[key]

    def get_objects(self):
        return self.fields['objects']


class Mesh(Props):
    pass


class Skeleton(Props):
    pass


class Editor:
    def __init__(self, project, plan):
        self.calls = []
        self.occupied = False
        self.extra = False
        self.external = False
        self.n = 1
        self.entry = plan['meshes'][0]
        self.package = self.entry['package']
        self.parents = plan['hierarchy'].copy()
        self.skeleton = Skeleton()
        self.skeleton.path = self.package+'_Skeleton.'+self.entry['name']+'_Skeleton'
        self.mesh = Mesh(physics_asset=None, skeleton=self.skeleton,
                         materials=[Props(imported_material_slot_name='Swatch',
                                          material_interface=None)])
        self.mesh.path = self.package+'.'+self.entry['name']
        self.api = SimpleNamespace(
            SystemLibrary=SimpleNamespace(get_engine_version=lambda:'5.9.0-test',
                                         get_path_name=lambda obj:obj.path),
            Paths=SimpleNamespace(convert_relative_path_to_full=str,
                                  get_project_file_path=lambda:str(project),
                                  project_content_dir=lambda:str(project.parent/'Content')),
            AssetRegistryHelpers=SimpleNamespace(get_asset_registry=lambda:self),
            AssetToolsHelpers=SimpleNamespace(get_asset_tools=lambda:self),
            EditorAssetLibrary=self, SkeletalMeshEditorSubsystem=object,
            get_editor_subsystem=lambda _:self, AssetRegistryDependencyOptions=Props,
            FbxFactory=Props, AssetImportTask=Props, SkeletalMesh=Mesh, Skeleton=Skeleton,
            FbxImportUI=lambda:Props(skeletal_mesh_import_data=Props()),
            FBXImportType=SimpleNamespace(FBXIT_SKELETAL_MESH='skeletal'),
            FBXImportContentType=SimpleNamespace(FBXICT_ALL='all'))

    def wait_for_completion(self):
        pass

    def does_directory_exist(self, path):
        return self.occupied

    def does_asset_exist(self, path):
        return self.occupied

    def get_assets_by_path(self, path, recursive):
        return [SimpleNamespace(package_name=self.package+s) for s in ('','_Skeleton')] if self.occupied else []

    def get_dependencies(self, package, options):
        return [self.package+'_Skeleton'] if package == self.package else []

    def get_referencers(self, package, options):
        return ['/Game/External'] if self.external else []

    def list_bones(self, mesh):
        return [Props(name=k,parent_name=v or '') for k,v in self.parents.items()]

    def get_lod_count(self, mesh):
        return self.n

    def get_num_verts(self, mesh, i):
        return 100

    def load_asset(self, path):
        return self.mesh

    def import_asset_tasks(self, tasks):
        self.calls.extend(tasks)
        task, = tasks
        task.fields.update(objects=[self.mesh], imported_object_paths=[self.mesh.path])
        if self.extra:
            task.fields['imported_object_paths'].append('/Game/Wrong.Animation')
        self.occupied = True


class SkeletalBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        folder = Path(tmp.name).resolve()
        root = folder/'private'
        worker = HERE.parents[1]/'Creatures'/'CreatureAccelerator'/'smoke.py'
        def command(*args):
            result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout[-1800:])
        flags = ['--disable-autoexec','--python-exit-code','1','-t','2']
        command(BLENDER,'-b','--factory-startup',*flags,'--python',worker,'--',root)
        # Rotate the flat swatch upright on a fresh copy to exercise physical height checks.
        command(BLENDER,'-b','--factory-startup','--disable-autoexec',root/'fixture.blend',
                '--python-exit-code','1','--python-expr',
                "import bpy; bpy.data.objects['Low'].rotation_euler.x=1.57079632679; "
                "bpy.data.objects['High'].rotation_euler.x=1.57079632679; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(root/'upright.blend')!r},copy=True)")
        cls.root = root
        cls.cache = folder/'cache'
        cls.report = folder/'review'/'report.json'
        cls.plan = folder/'trial.json'
        cls.project = folder/'Project'/'Review.uproject'
        (cls.project.parent/'Content').mkdir(parents=True)
        cls.project.write_text('{"EngineAssociation":"5.9"}')
        job = read(HERE/'example.json')
        job['scene'] = 'upright.blend'
        (root/'revision.txt').write_text('first')
        (root/'job.json').write_text(json.dumps(job))
        command(sys.executable, HERE/'creature.py',root/'job.json','--cache',cls.cache,
                '--out',cls.report.parent,'--blender',BLENDER)
        command(sys.executable,HERE/'skeletal_plan.py',cls.report,root,cls.cache,'Study01',cls.plan)

    def setUp(self):
        self.data = read(self.plan)
        self.mock = Editor(self.project,self.data)
        self.env = {'AOE_SK_'+k:str(v) for k,v in dict(
            PROJECT=self.project, PLAN=self.plan, REPORT=self.report, ROOT=self.root,
            CACHE=self.cache, RECEIPT=self.root/self._testMethodName).items()}

    def execute(self, mode='trial'):
        self.env.update(AOE_SK_MODE=mode, AOE_SK_SHA256=digest(self.plan))
        return run(self.mock.api,self.env)

    def test_preflight(self):
        self.assertEqual(run(self.mock.api,self.env),'preflight_only')
        self.assertEqual(self.mock.calls, [])
        self.assertEqual(len(self.data['meshes'][0]['lods']),2)
        with self.assertRaises(ValueError):
            run(self.mock.api,self.env)

    def test_reject_inputs(self):
        other = self.root/'changed.json'
        other.write_text('{"batch":"Test","batch":"Again"}')
        with self.assertRaises(ValueError):
            read(other)
        for invalid in [{'X':None,'x':'X'},{'X':None,'Y':'Y'},{'X':'Missing'}]:
            with self.assertRaises(ValueError):
                hierarchy(invalid)
        for batch in ('../bad','A/B',''):
            with self.assertRaises(ValueError):
                build(self.report,self.root,self.cache,batch)
        self.data['meshes'] *= 2
        other.write_text(json.dumps(self.data))
        with self.assertRaises(ValueError):
            checked(other,self.report,self.root,self.cache)
        dep = self.root/'revision.txt'
        try:
            dep.write_text('drift')
            with self.assertRaises(ValueError):
                self.execute()
        finally:
            dep.write_text('first')
        self.assertFalse(self.mock.calls)

    def test_gates(self):
        self.env['AOE_SK_MODE'] = 'trial'
        with self.assertRaises(ValueError):
            run(self.mock.api,self.env)
        self.mock.occupied = True
        with self.assertRaises(ValueError):
            self.execute()
        self.mock.occupied = False
        self.mock.api.SystemLibrary.get_engine_version = lambda:'5.10.0'
        with self.assertRaises(ValueError):
            self.execute()
        self.mock.api.SystemLibrary.get_engine_version = lambda:'5.9.1'
        self.mock.api.get_editor_subsystem = lambda _:None
        with self.assertRaises(ValueError):
            self.execute()
        self.assertFalse(self.mock.calls)

    def test_trial(self):
        self.assertEqual(self.execute(),'unsaved_lod0_review_required')
        task, = self.mock.calls
        self.assertFalse(task.fields['save'] or task.fields['replace_existing'])
        options = task.fields['options'].fields
        self.assertTrue(options['import_as_skeletal'])
        self.assertIsNone(options['skeleton'])
        self.assertFalse(options['import_animations'] or options['import_materials'])
        self.assertEqual(task.fields['filename'],self.data['meshes'][0]['lods'][0]['source'])

    def test_reject_substitutions(self):
        for i, case in enumerate(('static','shared','changed','slot','unexpected','lod')):
            self.setUp()
            self.env['AOE_SK_RECEIPT'] += str(i)
            if case == 'static':
                self.mock.api.SkeletalMesh = Skeleton
            elif case == 'shared':
                self.mock.skeleton.path = '/Game/Live.Rig'
            elif case == 'changed':
                self.mock.parents['Tip'] = None
            elif case == 'slot':
                self.mock.mesh.fields['materials'] = []
            elif case == 'unexpected':
                self.mock.extra = True
            else:
                self.mock.n = 2
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.execute()
            self.assertIn('stopped_inspect_partial_results',Path(self.env['AOE_SK_RECEIPT']).read_text())

    def test_verify(self):
        self.mock.occupied = True
        self.mock.n = 2
        self.assertEqual(self.execute('verify'),'registry_and_mesh_checks_only')
        self.env['AOE_SK_RECEIPT'] += '_external'
        self.mock.external = True
        with self.assertRaises(ValueError):
            self.execute('verify')
        self.assertFalse(self.mock.calls)

    def test_no_overwrite_or_misrouting(self):
        self.env['AOE_SK_PROJECT'] = str(self.plan)
        with self.assertRaises(ValueError):
            self.execute()
        self.env['AOE_SK_PROJECT'] = str(self.project)
        content = self.project.parent/'Content'
        dest = content/'AOE_SkeletalReview'/'Study01'
        dest.mkdir(parents=True)
        try:
            with self.assertRaises(ValueError):
                self.execute()
        finally:
            dest.rmdir()
        self.env['AOE_SK_RECEIPT'] = str(content/'bad.json')
        with self.assertRaises(ValueError):
            self.execute()
        self.assertFalse(self.mock.calls)
