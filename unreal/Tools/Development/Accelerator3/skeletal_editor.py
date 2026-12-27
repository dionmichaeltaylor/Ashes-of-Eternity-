"""UE 5.9 editor only. Default dry run. No saves, deletion, reimport or production skeletons."""
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skeletal_plan import checked, digest, read, require


def options(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    for key, value in values.items():
        require(obj.get_editor_property(key) == value, f'unsupported setting {key}')
    return obj


def task_for(ue, plan, entry):
    ui = options(ue.FbxImportUI(), automated_import_should_detect_type=False,
                 mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH,
                 import_as_skeletal=True, import_mesh=True, import_rigid_mesh=False,
                 import_animations=False, import_materials=False, import_textures=False,
                 create_physics_asset=False, physics_asset=None, skeleton=None)
    options(ui.get_editor_property('skeletal_mesh_import_data'),
            import_content_type=ue.FBXImportContentType.FBXICT_ALL,
            import_mesh_lods=False, import_morph_targets=False, import_uniform_scale=1.0,
            update_skeleton_reference_pose=False, use_t0_as_ref_pose=False)
    return options(ue.AssetImportTask(), factory=ue.FbxFactory(), options=ui,
                   filename=entry['lods'][0]['source'], destination_path=plan['destination'],
                   destination_name=entry['name'], automated=True, async_=False,
                   save=False, replace_existing=False, replace_existing_settings=False)


def object_path(package):
    return package+'.'+package.rsplit('/', 1)[-1]


def inspect_mesh(ue, subsystem, mesh, entry, plan, full):
    require(isinstance(mesh, ue.SkeletalMesh), 'expected skeletal mesh')
    path = ue.SystemLibrary.get_path_name
    require(path(mesh) == object_path(entry['package']), 'unexpected mesh path')
    skeleton = mesh.get_editor_property('skeleton')
    require(isinstance(skeleton, ue.Skeleton) and
            path(skeleton) == object_path(entry['package']+'_Skeleton'),
            'unexpected skeleton, never accept a substitute')
    require(mesh.get_editor_property('physics_asset') is None, 'unexpected physics asset')
    bones = subsystem.list_bones(mesh)
    actual = {str(b.get_editor_property('name')):str(b.get_editor_property('parent_name')) or None
              for b in bones}
    require(len(actual) == len(bones) and actual == plan['hierarchy'], 'bone hierarchy mismatch')
    slots = mesh.get_editor_property('materials')
    names = [str(m.get_editor_property('imported_material_slot_name')) for m in slots]
    require(names == entry['materials'], 'imported slot order mismatch')
    for slot in slots:
        material = slot.get_editor_property('material_interface')
        require(material is None or path(material).startswith('/Engine/'),
                'unexpected material binding')
    count = subsystem.get_lod_count(mesh)
    require(count == (len(entry['lods']) if full else 1), 'unexpected LOD count')
    vertices = [subsystem.get_num_verts(mesh, i) for i in range(count)]
    require(all(n > 0 for n in vertices), 'empty LOD')
    return dict(mesh=path(mesh), skeleton=path(skeleton), slots=names,
                bones=len(bones), vertices=vertices)


def registry_check(ue, registry, plan):
    scope = plan['destination']
    expected = {e['package']+suffix for e in plan['meshes'] for suffix in ('','_Skeleton')}
    rows = registry.get_assets_by_path(scope, recursive=True)
    require(rows is not None and len(rows) == len(expected)
            and {str(a.package_name) for a in rows} == expected,
            'unexpected or missing asset, including possible animation or material')
    opts = options(ue.AssetRegistryDependencyOptions(), include_hard_package_references=True,
                   include_soft_package_references=True)
    for package in sorted(expected):
        dependencies = registry.get_dependencies(package, opts)
        references = registry.get_referencers(package, opts)
        require(dependencies is not None and references is not None, 'registry evidence unavailable')
        links = set(map(str, dependencies))
        if package in {e['package'] for e in plan['meshes']}:
            require(package+'_Skeleton' in links, 'missing mesh to skeleton reference')
        require(all(d in expected or d.startswith(('/Engine/','/Script/')) for d in links),
                'dependency outside isolated batch')
        require(all(str(ref) in expected for ref in references), 'external referencer')


def run(ue, env):
    mode = env.get('AOE_SK_MODE', 'dry')
    require(mode in ('dry', 'trial', 'verify'), 'invalid mode')
    version = ue.SystemLibrary.get_engine_version()
    require(re.match(r'^5\.9(?:\.|-|$)', version), 'UE 5.9 required')
    content = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir())).resolve()
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.get_project_file_path())).resolve()
    requested = Path(env['AOE_SK_PROJECT'])
    require(requested.is_absolute() and project == requested.resolve(strict=True) and
            project.suffix == '.uproject' and read(project)['EngineAssociation'] == '5.9'
            and content == project.parent/'Content', 'wrong project or engine association')
    locations = {}
    for key in ('PLAN','REPORT','ROOT','CACHE','RECEIPT'):
        value = Path(env['AOE_SK_'+key])
        require(value.is_absolute(), f'absolute path required for {key}')
        locations[key] = value.resolve()
        require(not locations[key].is_relative_to(content), f'keep {key} outside Content')
    receipt = locations['RECEIPT']
    require(not receipt.exists() and not Path(env['AOE_SK_RECEIPT']).is_symlink(),
            'choose a new receipt')
    plan_path = locations['PLAN']
    token = digest(plan_path)
    plan = checked(plan_path, locations['REPORT'], locations['ROOT'], locations['CACHE'])
    require(token == digest(plan_path), 'plan changed')
    if mode != 'dry':
        require(env.get('AOE_SK_SHA256') == token, 'expected reviewed plan digest')
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    subsystem = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
    lib = ue.EditorAssetLibrary
    require(subsystem is not None and all(callable(fn) for fn in (
        subsystem.list_bones, subsystem.get_lod_count, subsystem.get_num_verts,
        ue.SystemLibrary.get_path_name, registry.get_dependencies, registry.get_referencers,
        lib.load_asset, lib.does_asset_exist, lib.does_directory_exist)), 'missing editor capability')
    dest = plan['destination']
    disk = content/dest.removeprefix('/Game/')
    if mode != 'verify':
        existing = registry.get_assets_by_path(dest, recursive=True)
        require(not disk.parent.is_symlink() and existing is not None and not disk.exists() and not disk.is_symlink() and disk.resolve().is_relative_to(content)
                and not lib.does_directory_exist(dest)
                and not existing, 'occupied or unsafe batch or registry unavailable')
        tools = ue.AssetToolsHelpers.get_asset_tools()
        require(callable(tools.import_asset_tasks), 'import tools unavailable')
        tasks = [task_for(ue, plan, entry) for entry in plan['meshes']]
        for task in tasks:
            require(callable(task.get_objects), 'import result API unavailable')
        for entry in plan['meshes']:
            for suffix in ('','_Skeleton'):
                require(not lib.does_asset_exist(entry['package']+suffix), 'asset already exists')
    with receipt.open('x', encoding='utf-8') as log:
        def emit(**fields):
            log.write(json.dumps(fields, sort_keys=True)+'\n')
            log.flush()
        emit(project=str(project), mode=mode, engine=version, sha256=token, mapping=plan)
        try:
            if mode == 'verify':
                registry_check(ue, registry, plan)
            for index, entry in enumerate(plan['meshes']):
                if mode == 'dry':
                    continue
                if mode == 'trial':
                    lod = entry['lods'][0]
                    require(digest(Path(lod['source'])) == lod['sha256'], 'FBX drift')
                    for suffix in ('','_Skeleton'):
                        require(not lib.does_asset_exist(entry['package']+suffix), 'collision')
                    require(not (disk/(entry['name']+'.uasset')).exists() and
                            not (disk/(entry['name']+'_Skeleton.uasset')).exists(),
                            'on-disk collision')
                    emit(attempt=entry['package'])
                    task = tasks[index]
                    tools.import_asset_tasks([task])
                    objects = list(task.get_objects())
                    observed = set(map(str, task.get_editor_property('imported_object_paths')))
                    observed.update(ue.SystemLibrary.get_path_name(obj) for obj in objects)
                    emit(observed=sorted(observed))
                    path = object_path(entry['package'])
                    require(path in observed and observed <= {
                        path, object_path(entry['package']+'_Skeleton')}, 'unexpected importer output')
                    meshes = [obj for obj in objects if isinstance(obj, ue.SkeletalMesh)]
                    require(len(meshes) == 1, 'expected one skeletal mesh')
                    mesh = meshes[0]
                else:
                    mesh = lib.load_asset(object_path(entry['package']))
                emit(checked=inspect_mesh(ue, subsystem, mesh, entry, plan, mode=='verify'))
            status = {'dry':'preflight_only', 'trial':'unsaved_lod0_review_required',
                      'verify':'registry_and_mesh_checks_only'}[mode]
            emit(status=status)
            return status
        except Exception as exc:
            emit(status='stopped_inspect_partial_results', error=str(exc))
            raise


if __name__ == '__main__':
    import unreal
    unreal.log('Skeletal review: '+run(unreal, os.environ))
