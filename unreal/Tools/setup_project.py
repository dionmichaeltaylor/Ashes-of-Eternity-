"""Brings the art into Unreal: textures, models, movements, sounds, materials and the Greyhaven map.

Build and Open.bat runs this by itself. By hand: Tools > Execute Python Script.
Named stages only: put their names in Tools/run_setup.txt, for example: knight effects. With no name, or "all", nothing is run, so that
nothing approved is laid over by accident. What a stage makes it replaces. What happened is written to SetupResult.json.
"""
import hashlib
import json
import math
import os
import shutil
import sys
import time
import traceback

import unreal

ROOT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ART = os.path.join(ROOT, "SourceArt")
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
notes = []


def note(text):
    notes.append(text)
    unreal.log("AOE setup: " + text)


# ---------------------------------------------------------------- what is already there

class Receipts:
    """What every asset was made from. Nothing is imported or compiled a second time from the same source with the same settings.

    A receipt is written only after the asset has been made and saved. In Tools/run_setup.txt, --fresh ignores them all, and --adopt writes them for
    assets imported from files that are there already, without importing them again. Materials are never taken on trust."""
    VERSION = 1

    def __init__(self):
        self.path = os.path.join(ROOT, "Saved", "DevelopmentBenchmarks", "receipts.json")
        self.fresh = self.adopt = False
        self.made, self.kept, self.new = 0, 0, set()
        try:
            with open(self.path, encoding="utf-8") as f:
                self.known = json.load(f)
        except (OSError, ValueError):
            self.known = {}

    def digest(self, recipe, file=None):
        h = hashlib.sha256(("%d|%s|" % (self.VERSION, recipe)).encode())
        if file:
            with open(file, "rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
        return h.hexdigest()

    def holds(self, asset, digest, files=False):
        """True when it can stay as it is."""
        if self.fresh or not EAL.does_asset_exist(asset):
            return False
        if self.adopt and files:
            self.known[asset] = digest
        if self.known.get(asset) != digest:
            return False
        self.kept += 1
        self.new.discard(asset)
        return True

    def write(self, asset, digest):
        self.known[asset] = digest
        self.made += 1
        self.new.add(asset)

    def is_new(self, asset):
        return asset.get_path_name().split(".")[0] in self.new

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + ".part", "w", encoding="utf-8") as f:
            json.dump(self.known, f, indent=0, sort_keys=True)
        os.replace(self.path + ".part", self.path)


receipts = Receipts()


def said(value):
    """The same words for the same value, every time: Unreal prints the address of some things."""
    if isinstance(value, dict):
        return "{%s}" % ",".join("%s:%s" % (k, said(v)) for k, v in sorted(value.items(), key=lambda i: str(i[0])))
    if isinstance(value, (list, tuple)):
        return "[%s]" % ",".join(said(v) for v in value)
    if isinstance(value, type):
        return value.__name__
    if hasattr(value, "get_path_name"):
        return value.get_path_name()
    if hasattr(value, "export_text"):
        return value.export_text()
    return str(value)


# ---------------------------------------------------------------- importing

def run_import(file, folder, name, options=None, factory=None, recipe=""):
    if not os.path.exists(file):
        raise RuntimeError("missing file " + file)
    digest = receipts.digest(recipe, file)
    if receipts.holds(folder + "/" + name, digest, files=True):
        return EAL.load_asset(folder + "/" + name)
    task = unreal.AssetImportTask()
    task.filename = file
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = False
    if options:
        task.options = options
    if factory:
        task.factory = factory
    TOOLS.import_asset_tasks([task])
    asset = EAL.load_asset(folder + "/" + name)
    if not asset:
        raise RuntimeError("nothing arrived at %s/%s; got %s" % (folder, name, list(task.imported_object_paths)))
    receipts.write(folder + "/" + name, digest)
    return asset


def texture(file, folder, kind="color", size=0, name=None, whole=False):
    """kind: color, normal, data (several greys in one picture), grey, or film (light and cover, kept with care)."""
    name = name or os.path.splitext(os.path.basename(file))[0]
    asset = run_import(file, folder, name, recipe="texture %s %s %s" % (kind, size, whole))
    if not receipts.is_new(asset):
        return asset
    settings = unreal.TextureCompressionSettings
    asset.set_editor_property("srgb", kind == "color")
    asset.set_editor_property("compression_settings", {"color": settings.TC_DEFAULT, "normal": settings.TC_NORMALMAP, "data": settings.TC_MASKS, "grey": settings.TC_GRAYSCALE, "film": settings.TC_BC7}[kind])
    if kind == "normal":
        asset.set_editor_property("flip_green_channel", False)
    if size:
        asset.set_editor_property("max_texture_size", size)
    if whole:  # particles and decals are not counted when Unreal decides what to load, so it would keep only the blurred copy
        asset.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(asset)
    return asset


def fbx_options(skeletal=False, skeleton=None, animation=False):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_as_skeletal", skeletal or animation)
    if animation:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("import_mesh", False)
        ui.set_editor_property("import_animations", True)
        ui.set_editor_property("skeleton", skeleton)
        data = ui.get_editor_property("anim_sequence_import_data")
        data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        data.set_editor_property("use_default_sample_rate", False)
        data.set_editor_property("remove_redundant_keys", False)
    elif skeletal:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("create_physics_asset", True)
        if skeleton:
            ui.set_editor_property("skeleton", skeleton)
        data = ui.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("import_morph_targets", False)
    else:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_animations", False)
        data = ui.get_editor_property("static_mesh_import_data")
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("auto_generate_collision", False)
        data.set_editor_property("generate_lightmap_u_vs", False)
        data.set_editor_property("build_nanite", False)
    return ui


def fbx(file, folder, name, **kind):
    # The older importer, on purpose: it knows that a Blender armature is not a bone.
    return run_import(file, folder, name, fbx_options(**kind), unreal.FbxFactory(), recipe="fbx " + said(kind))


def assign(mesh, materials):
    """materials: a map from the start of a slot's name to a material. True when a slot got another material than it had."""
    changed = False
    skeletal = isinstance(mesh, unreal.SkeletalMesh)
    slots = list(mesh.get_editor_property("materials" if skeletal else "static_materials"))
    for index, slot in enumerate(slots):
        label = str(slot.get_editor_property("imported_material_slot_name")) or str(slot.get_editor_property("material_slot_name"))
        found = next((materials[key] for key in sorted(materials, key=len, reverse=True) if label.lower().startswith(key.lower())), None)
        if not found:
            note("no material for slot %s of %s" % (label[:40], mesh.get_name()))
            continue
        if slot.get_editor_property("material_interface") == found:
            continue
        changed = True
        if skeletal:
            slot.set_editor_property("material_interface", found)
            slots[index] = slot
        else:
            mesh.set_material(index, found)
    if skeletal and changed:
        mesh.set_editor_property("materials", slots)
    return changed


# ---------------------------------------------------------------- materials

class Later:
    """Stands for a material, or one of its nodes, until it is certain that it has to be made."""

    def __init__(self, index=None):
        self.index, self.kind, self.props = index, None, []

    def set_editor_property(self, name, value):
        self.props.append((name, value))


class Graph:
    """A material written as code: textures and parameters in, one piece of HLSL, results out.

    It is only written down at first. When it is complete it is compared with what the asset was last made from, and made only if something changed."""
    FIRST = "(first input)"

    def __init__(self, path, blend=None, unlit=False, two_sided=False, usage=()):
        self.path = path
        self.m = Later()
        self.m.set_editor_property("blend_mode", blend or unreal.BlendMode.BLEND_OPAQUE)
        self.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        self.m.set_editor_property("two_sided", two_sided)
        self.usage = list(usage)
        self.nodes, self.steps = [], []

    def node(self, kind, **props):
        n = Later(len(self.nodes))
        n.kind = kind
        n.props = list(props.items())
        self.nodes.append(n)
        return n

    def link(self, a, b, pin, out=""):
        self.steps.append(("link", a.index, b.index, pin, out))

    def out(self, node, prop, pin=""):
        self.steps.append(("out", node.index, prop, pin))

    def tex(self, asset, kind="color"):
        kinds = unreal.MaterialSamplerType
        return self.node(unreal.MaterialExpressionTextureObject, texture=asset, sampler_type={"color": kinds.SAMPLERTYPE_COLOR, "normal": kinds.SAMPLERTYPE_NORMAL, "data": kinds.SAMPLERTYPE_MASKS, "grey": kinds.SAMPLERTYPE_LINEAR_GRAYSCALE, "film": kinds.SAMPLERTYPE_LINEAR_COLOR}[kind])

    def number(self, name, value):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)

    def code(self, text, result, inputs, extra=()):
        """inputs: (name, node) or (name, node, output pin). extra: further outputs as (name, type)."""
        c = self.node(unreal.MaterialExpressionCustom)
        c.text, c.result, c.pins, c.extra = text, result, [i[0] for i in inputs], list(extra)
        for item in inputs:
            self.link(item[1], c, item[0], item[2] if len(item) > 2 else "")
        return c

    def to_pixel(self, node, out=""):
        """Some things are only known at the corners of a triangle; this carries them across it."""
        v = self.node(unreal.MaterialExpressionVertexInterpolator)
        self.link(node, v, Graph.FIRST, out)
        return v

    def recipe(self):
        nodes = [(said(n.kind), said(n.props), getattr(n, "text", ""), getattr(n, "result", ""), getattr(n, "pins", ""), getattr(n, "extra", "")) for n in self.nodes]
        return "material " + repr((said(self.m.props), said(self.usage), nodes, [said(s) for s in self.steps]))

    def done(self):
        digest = receipts.digest(self.recipe())
        if receipts.holds(self.path, digest):
            self.m = EAL.load_asset(self.path)
            return self.m
        folder, name = self.path.rsplit("/", 1)
        asset = EAL.load_asset(self.path) if EAL.does_asset_exist(self.path) else TOOLS.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(asset)
        for key, value in self.m.props:
            asset.set_editor_property(key, value)
        for use in self.usage:
            MEL.set_base_material_usage(asset, use, True)
        real = [self._make(asset, n) for n in self.nodes]
        for step in self.steps:
            if step[0] == "link":
                _, a, b, pin, out = step
                if pin == Graph.FIRST:
                    names = list(MEL.get_material_expression_input_names(real[b]))
                    pin = str(names[0]) if names else ""
                if not MEL.connect_material_expressions(real[a], out, real[b], pin):
                    raise RuntimeError("%s: could not join %s.%s to %s.%s, which has %s" % (self.path, real[a].get_name(), out, real[b].get_name(), pin, list(MEL.get_material_expression_input_names(real[b]))))
            else:
                _, a, prop, pin = step
                if not MEL.connect_material_property(real[a], pin, prop):
                    raise RuntimeError("%s: could not reach %s from %s" % (self.path, prop, real[a].get_name()))
        errors = [str(e) for e in (MEL.recompile_material(asset) or [])]
        EAL.save_loaded_asset(asset)
        if errors:
            raise RuntimeError("%s: %s" % (self.path, " | ".join(errors)[:900]))
        receipts.write(self.path, digest)
        self.m = asset
        return asset

    @staticmethod
    def _make(asset, n):
        custom = n.kind is unreal.MaterialExpressionCustom
        e = MEL.create_material_expression(asset, n.kind, -350 if custom else -900, n.index * (57 if custom else 170))
        for key, value in n.props:
            e.set_editor_property(key, value)
        if custom:
            types = {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 2: unreal.CustomMaterialOutputType.CMOT_FLOAT2, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3, 4: unreal.CustomMaterialOutputType.CMOT_FLOAT4}
            pins = []
            for name in n.pins:
                pin = unreal.CustomInput()
                pin.set_editor_property("input_name", name)
                pins.append(pin)
            e.set_editor_property("inputs", pins)
            more = []
            for name, size in n.extra:
                o = unreal.CustomOutput()
                o.set_editor_property("output_name", name)
                o.set_editor_property("output_type", types[size])
                more.append(o)
            e.set_editor_property("additional_outputs", more)
            e.set_editor_property("output_type", types[n.result])
            e.set_editor_property("code", n.text)
        return e


NOISE = """
struct F {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float b(float3 p) { return n(p) * 0.5 + n(p * 2.03 + 7.1) * 0.27 + n(p * 4.1 + 3.7) * 0.15 + n(p * 8.3) * 0.08; }
} fn;
"""
# Walls between the isometric camera and the knight open in a soft, dithered circle. Their shadows stay whole.
CUTAWAY = """
float3 a = Eye, ab = Cut.xyz + float3(0, 0, 30) - a; float far_ = length(ab); ab /= far_; float along = dot(World - a, ab); float r = length(World - a - ab * along);
float open_ = smoothstep(WIDE, NARROW, r) * smoothstep(far_ - 90.0, far_ - 170.0, along) * smoothstep(-30.0, 40.0, World.z - Cut.z) * WHEN;
float2 px = Parameters.SvPosition.xy + 5.588238 * float(View.StateFrameIndexMod8); return (open_ > 0.001 && frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))) < open_ * 1.02) ? 0.0 : Solid;
"""


def view_parameters():
    """What every surface is told each frame: where to open for the camera, and what the weather is doing (UAOEWeatherSubsystem)."""
    path = "/Game/World/MPC_View"
    asset = EAL.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset("MPC_View", "/Game/World", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    vectors, scalars = list(asset.get_editor_property("vector_parameters")), list(asset.get_editor_property("scalar_parameters"))
    changed = False
    for name, value in (("Cutaway", unreal.LinearColor(0, 0, 0, 0)), ("Wind", unreal.LinearColor(27, -20, 1, 0))):
        if name not in [str(v.get_editor_property("parameter_name")) for v in vectors]:
            one = unreal.CollectionVectorParameter()
            one.set_editor_property("parameter_name", name)
            one.set_editor_property("default_value", value)
            vectors.append(one)
            changed = True
    for name in ("Rain", "Wet", "Pool", "Forge", "Homely"):
        if name not in [str(v.get_editor_property("parameter_name")) for v in scalars]:
            one = unreal.CollectionScalarParameter()
            one.set_editor_property("parameter_name", name)
            one.set_editor_property("default_value", 1.0 if name == "Homely" else 0.0)  # lit, wherever nobody says otherwise
            scalars.append(one)
            changed = True
    if changed:
        asset.set_editor_property("vector_parameters", vectors)
        asset.set_editor_property("scalar_parameters", scalars)
        EAL.save_loaded_asset(asset)
    return asset


def told(g, name):
    n = g.node(unreal.MaterialExpressionCollectionParameter)
    n.set_editor_property("collection", view_parameters())
    n.set_editor_property("parameter_name", name)
    return n


HOME, REACH = (910.0, 230.0), 2600.0  # the tavern's door, and how far the last house is: AAOEHomecoming stands on the one and is told the other


def homely(g):
    """0 while the village is taken, 1 once this very place has its light back. It comes outwards from the tavern: AOEHomecoming.cpp has the same sum for the lamps."""
    return g.code("float share = saturate(length(World.xy - float2(%f, %f)) / %f) * 0.88; return smoothstep(share, share + 0.10, Homely);" % (*HOME, REACH), 1, [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Homely", told(g, "Homely"))])


def outdoors(g, name="Wet"):
    """The weather as it reaches this surface. Weather is 1 outside; the copies used under a roof have 0 and stay dry."""
    return g.code("return Told * Weather;", 1, [("Told", told(g, name)), ("Weather", g.number("Weather", 1.0))])


def cutaway(g, solid=None, pin="", clip=0.02, always=False):
    """solid: what the mask was before, for leaves; nothing for walls."""
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    g.m.set_editor_property("opacity_mask_clip_value", clip)
    solid = solid or g.node(unreal.MaterialExpressionConstant, r=1.0)
    where = g.node(unreal.MaterialExpressionCollectionParameter)
    where.set_editor_property("collection", view_parameters())
    where.set_editor_property("parameter_name", "Cutaway")
    # Roofs open only when they hide him. Trees never cross the middle of the picture at all: he is not the only one to be seen.
    text = CUTAWAY.replace("WIDE", "900.0" if always else "360.0").replace("NARROW", "520.0" if always else "210.0").replace("WHEN", "1.0" if always else "Cut.w")
    hole = g.code(text, 1, [("Eye", g.node(unreal.MaterialExpressionCameraPositionWS)), ("Cut", where), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Solid", solid, pin)])
    both = g.node(unreal.MaterialExpressionShadowReplace)
    g.link(hole, both, "Default")
    g.link(solid, both, "Shadow", pin)
    g.out(both, P.MP_OPACITY_MASK)


SKIN = [unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH]
INSTANCED = [unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES]


def painted(path, base, normal, orm, usage=SKIN, glow=None, two_sided=True, body="", extra=(), more=None):
    """Colour, relief, and shade-roughness-metal from pictures. body may change c, orm or e."""
    g = Graph(path, two_sided=two_sided, usage=usage)
    uv = g.node(unreal.MaterialExpressionTextureCoordinate)
    inputs = [("Uv", uv), ("Base", g.tex(base)), ("Orm", g.tex(orm, "data"))]
    if glow:
        inputs.append(("Glow", g.tex(glow, "grey")))
    inputs += [(name, g.number(name, value)) for name, value in extra] + (more(g) if more else [])
    c = g.code(NOISE + "float3 c = Texture2DSample(Base, BaseSampler, Uv).rgb; float3 orm = Texture2DSample(Orm, OrmSampler, Uv).rgb; float3 e = 0;\n"
               + ("float gl = Texture2DSample(Glow, GlowSampler, Uv).r;\n" if glow else "") + body + "\nEmit = e; Rough = orm.g; Metal = orm.b; Shade = orm.r; return c;", 3, inputs,
               [("Emit", 3), ("Rough", 1), ("Metal", 1), ("Shade", 1)])
    g.out(c, P.MP_BASE_COLOR)
    g.out(c, P.MP_EMISSIVE_COLOR, "Emit")
    g.out(c, P.MP_ROUGHNESS, "Rough")
    g.out(c, P.MP_METALLIC, "Metal")
    g.out(c, P.MP_AMBIENT_OCCLUSION, "Shade")
    n = g.node(unreal.MaterialExpressionTextureSample, texture=normal, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    g.link(uv, n, "UVs")
    g.out(n, P.MP_NORMAL, "RGB")
    return g.done()


# ---------------------------------------------------------------- stages

def knight():
    src, to = os.path.join(ART, "Characters", "VoidKnight"), "/Game/Characters/VoidKnight"
    t = {k: texture(os.path.join(src, "T_VoidKnight_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"), ("Glow", "grey"))}
    steel = painted(to + "/M_VoidKnight", t["BaseColor"], t["Normal"], t["ORM"], glow=t["Glow"], extra=[("Pulse", 0.0), ("Rim", 0.05)],
                    more=lambda g: [("Eye", g.node(unreal.MaterialExpressionCameraVectorWS)), ("Out", g.node(unreal.MaterialExpressionPixelNormalWS))],
                    # Sky light grazing the upper edges, so his outline holds against dark ground. The cape is lifted a little.
                    body="float cape = saturate(1.0 - orm.b * 2.0); orm.g = max(orm.g, lerp(orm.g, 0.52, orm.b)); /* old steel: a broad dull sheen, not white lines */ c *= lerp(1.0, 1.30, cape); float graze = pow(1.0 - saturate(abs(dot(normalize(Eye), normalize(Out)))), 3.0); e = float3(0.30, 0.06, 1.0) * gl * gl * (1.3 + 6.0 * Pulse) + float3(0.42, 0.50, 0.72) * graze * saturate(normalize(Out).z * 0.6 + 0.5) * orm.r * Rim;")

    # The wound: a night sky with real depth. Each pixel looks along its own line into the chest.
    g = Graph(to + "/M_VoidCore", usage=SKIN, two_sided=True)
    place = g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))
    look = g.node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    g.link(g.node(unreal.MaterialExpressionCameraVectorWS), look, Graph.FIRST)
    c = g.code(NOISE + """
float3 p = Place * 0.11; float3 d = -normalize(Look); float3 sum = 0; float left = 1; float jit = fn.h(Place * 9.7);
for (int i = 0; i < 9; ++i) {
  float3 q = p + d * (float(i) + jit) * 0.42; q.xy += 0.35 * sin(q.zx * 0.8 + T * 0.13);
  float a = fn.b(q * 0.9 + float3(0, 0, T * 0.05)); float wisp = pow(saturate(1.0 - abs(a - 0.5) * 7.5), 3.0) * smoothstep(0.36, 0.62, fn.n(q * 0.55 + 4.0));
  sum += left * wisp * lerp(float3(0.16, 0.03, 0.75), float3(0.80, 0.30, 1.0), saturate(a * 1.6 - 0.35)) * 0.95; left *= 0.86; }
for (int k = 0; k < 3; ++k) { float3 q = (p + d * (1.2 + k * 1.3)) * (3.6 + k); float3 c0 = floor(q); float r = fn.h(c0 + k * 13.0); float3 o = frac(q) - 0.5 - 0.3 * (float3(fn.h(c0 + 3.1), fn.h(c0 + 5.7), fn.h(c0 + 9.2)) - 0.5);
  sum += step(0.80, r) * smoothstep(0.13, 0.0, length(o)) * (2.0 + 5.0 * frac(r * 57.0)) * (0.75 + 0.25 * sin(T * 2.0 + r * 90.0)) * float3(0.75, 0.66, 1.0); }
float eyes = Shade.r; return sum * (1.0 + 2.2 * Pulse) + eyes * float3(5.5, 1.5, 17.0) * (1.0 + Pulse);""", 3,
               [("Place", place), ("Look", look), ("T", g.node(unreal.MaterialExpressionTime)), ("Pulse", g.number("Pulse", 0.0)), ("Shade", g.node(unreal.MaterialExpressionVertexColor))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_BASE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_SPECULAR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_ROUGHNESS)
    core = g.done()

    g = Graph(to + "/M_Obsidian", usage=INSTANCED)
    g.out(g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0.012, 0.009, 0.02, 1)), P.MP_BASE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.22), P.MP_ROUGHNESS)
    g.done()

    mesh = fbx(os.path.join(src, "SK_VoidKnight.fbx"), to, "SK_VoidKnight", skeletal=True)
    assign(mesh, {"M_VoidKnight": steel, "M_VoidCore": core})
    EAL.save_loaded_asset(mesh)
    box = mesh.get_bounds().box_extent
    note("knight is %.0f cm tall and %.0f cm wide" % (box.z * 2, max(box.x, box.y) * 2))
    if not 150 < box.z * 2 < 280:
        raise RuntimeError("the knight arrived at the wrong size")
    moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
    EAL.save_directory(to)


def rig():
    """Only the knight's model and joints again, with the materials he already has."""
    to = "/Game/Characters/VoidKnight"
    skeleton = EAL.load_asset(to + "/SK_VoidKnight").get_editor_property("skeleton")
    mesh = fbx(os.path.join(ART, "Characters", "VoidKnight", "SK_VoidKnight.fbx"), to, "SK_VoidKnight", skeletal=True, skeleton=skeleton)
    assign(mesh, {"M_VoidKnight": EAL.load_asset(to + "/M_VoidKnight"), "M_VoidCore": EAL.load_asset(to + "/M_VoidCore")})
    EAL.save_loaded_asset(skeleton)
    EAL.save_loaded_asset(mesh)
    pose = unreal.AnimPoseExtensions.get_reference_pose(skeleton)
    joints = [str(b) for b in unreal.AnimPoseExtensions.get_bone_names(pose)]
    note("rig: %d joints, new ones %s" % (len(joints), [b for b in joints if b.startswith(("cape_l", "cape_r", "ball"))]))


def moves(mesh, src, to):
    skeleton = mesh.get_editor_property("skeleton")
    EAL.save_loaded_asset(skeleton)
    lengths = []
    for file in sorted(os.listdir(src)):
        if file.endswith(".fbx"):
            name = file[:-4]
            clip = fbx(os.path.join(src, file), to, name, animation=True, skeleton=skeleton)
            lengths.append("%s %.2fs" % (name, clip.get_play_length()))
            if receipts.is_new(clip):
                EAL.save_loaded_asset(clip)
    note("movements: " + ", ".join(lengths))


def staff():
    src, to = os.path.join(ART, "Weapons"), "/Game/Weapons/Staff"
    t = {k: texture(os.path.join(src, "T_Staff_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"), ("Glow", "grey"))}
    m = painted(to + "/M_Staff", t["BaseColor"], t["Normal"], t["ORM"], usage=[], glow=t["Glow"], two_sided=False, extra=[("Heat", 0.35)], body="e = float3(1.0, 0.24, 0.035) * gl * (0.6 + 13.0 * Heat);")
    mesh = fbx(os.path.join(src, "SM_Staff.fbx"), to, "SM_Staff")
    assign(mesh, {"M_Staff": m})
    EAL.save_loaded_asset(mesh)
    size = mesh.get_bounding_box()
    note("staff runs from %.0f to %.0f cm" % (size.min.z, size.max.z))


def husk():
    src, to = os.path.join(ART, "Characters", "Husk"), "/Game/Characters/Husk"
    t = {k: texture(os.path.join(src, "T_Husk_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
    m = painted(to + "/M_Husk", t["BaseColor"], t["Normal"], t["ORM"], extra=[("Burn", 0.0), ("HitFlash", 0.0)], body="""
float a = fn.b(float3(Uv * 26.0, 1.0)); float edge = smoothstep(Burn * 1.25 - 0.20, Burn * 1.25, a); c = lerp(c * 0.05, c, Burn > 0.001 ? edge : 1.0);
e = Burn > 0.001 ? float3(1.0, 0.20, 0.02) * 22.0 * smoothstep(0.10, 0.0, abs(a - Burn * 1.25 + 0.06)) * (1.0 - 0.6 * Burn) : 0; e += float3(1.0, 0.35, 0.12) * HitFlash * 1.6;""")
    mesh = fbx(os.path.join(src, "SK_Husk.fbx"), to, "SK_Husk", skeletal=True)
    assign(mesh, {"M_Husk": m})
    EAL.save_loaded_asset(mesh)
    note("husk is %.0f cm tall" % (mesh.get_bounds().box_extent.z * 2))
    moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
    EAL.save_directory(to)


def hollow3():
    """The third sculpt of the Hollow, a candidate. It has a folder of its own and moves on the skeleton of the one that is used; nothing of that one is touched. Seen with -AOEHollow=3."""
    hollow("3")


def hollow4():
    """The Hollow made out of the owner's approved sheet itself, a candidate. Its own proportions, so its own skeleton, and the same eleven movements carried over to it. Seen with -AOEHollow=4."""
    hollow("4")


def hollow(version=""):
    """The Ashen Hollow: three materials of its own (skin, bone, torn cloth), its body, lighter copies for a distance, its movements."""
    src, to = os.path.join(ART, "Characters", "AshenHollow" + version), "/Game/Characters/AshenHollow" + version
    # The third sculpt has its light and dark in its colours already (material_review.json of R2, "game_readability"), so nothing is lifted here to make it seen.
    lift, rim, ashen = (dict(Skin=1.12, Bone=1.05, Cloth=1.08), 0.05, dict(Skin="0.12)", Bone="0.05)", Cloth="0.15)")) if version else (dict(Skin=1.70, Bone=1.55, Cloth=1.35), 0.12, dict(Skin="0.55)", Bone="0.15)", Cloth="0.30)"))
    if version == "4":  # seen in the game on 27 December: a dark blot from above, lost beside the hero. Skin and cloth lighter, and an edge of night sky round him
        lift, rim = dict(Skin=1.25, Bone=1.35, Cloth=1.15), 0.13
    eyes_at = [[-4.7, 51.3, 188.9], [0.3, 51.1, 188.8]]
    if os.path.exists(os.path.join(src, "eyes.json")):
        eyes_at = json.load(open(os.path.join(src, "eyes.json")))
    made = {}
    for part in ("Skin", "Bone", "Cloth"):
        sheet = "All" if os.path.exists(os.path.join(src, "T_AshenHollow_All_BaseColor.png")) else part  # the fourth has one sheet for all of him
        t = {k: texture(os.path.join(src, "T_AshenHollow_%s_%s.png" % (sheet, k)), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
        g = Graph(to + "/M_AshenHollow_" + part, two_sided=part == "Cloth", usage=SKIN, blend=unreal.BlendMode.BLEND_MASKED if part == "Cloth" else None)
        uv = g.node(unreal.MaterialExpressionTextureCoordinate)
        cuts = []
        for i in range(4):
            cut = g.node(unreal.MaterialExpressionVectorParameter, parameter_name="Wound%d" % i, default_value=unreal.LinearColor(0, 0, -9999, 1))
            cuts += [("W%d" % i, cut), ("S%d" % i, cut, "A")]
        # Blood soaks into cloth and lies wet on skin. Fire eats at him from patches outwards and leaves coals.
        text = NOISE + """
float3 a = Texture2DSample(Base, BaseSampler, Uv).rgb * Lift; a = lerp(a, dot(a, float3(0.33, 0.40, 0.27)) * float3(1.0, 0.985, 0.95), ASH); float3 orm = Texture2DSample(Orm, OrmSampler, Uv).rgb; float n = fn.b(Place * 0.09), m = fn.b(Place * 0.42 + 3.0); float rough = orm.g; float blood = 0, deep = 0;
float3 e1 = Place - float3(EYE1), e2 = Place - float3(EYE2); float eye = min(dot(e1, e1), dot(e2, e2));  // the eyes are two centimetres wide: from the game's camera, what shows is the brow and the cheek they light
float4 w[4] = { float4(W0, S0), float4(W1, S1), float4(W2, S2), float4(W3, S3) };
for (int i = 0; i < 4; ++i) { float3 d = Place - w[i].xyz; d.z *= d.z < 0 ? 0.42 : 1.0; float r = length(d) / max(w[i].w, 1.0) + (m - 0.5) * 1.3; blood = max(blood, smoothstep(1.15, 0.65, r)); deep = max(deep, smoothstep(0.55, 0.25, r)); }
a = lerp(a, float3(0.046, 0.0045, 0.0040), blood * SOAK); a = lerp(a, float3(0.012, 0.0016, 0.0016), deep * OPEN); rough = lerp(rough, 0.22 + 0.25 * m, blood * WET);
float char_ = saturate(Burn) * smoothstep(0.75, 0.35, n); a *= lerp(1.0, 0.12, char_); float grit = fn.b(Place * 0.34 + 9.0), clump = fn.b(Place * 0.11 + 21.0), breath = fn.n(float3(Place.xy * 0.07, Place.z * 0.07 - T * 0.9)); float rim = smoothstep(0.02, 0.30, char_) * smoothstep(0.85, 0.35, char_); float coal = smoothstep(0.54, 0.80, grit * 0.62 + clump * 0.42) * (0.25 * char_ + 0.75 * rim) * (0.15 + 1.2 * breath * breath);
float edge = pow(1.0 - saturate(abs(dot(normalize(Eye), normalize(N)))), 3.0);
Emit = float3(0.32, 0.10, 1.0) * EyeGlow * (exp(-eye / 4.0) * 0.10 + exp(-eye / 11.0) * 0.0035) * (1.0 - saturate(Burn)) + float3(0.50, 0.49, 0.47) * edge * saturate(normalize(N).z * 0.6 + 0.5) * orm.r * Rim + lerp(float3(0.8, 0.055, 0.004), float3(1.0, 0.26, 0.03), coal) * coal * saturate(Burn) * 1.7 + float3(0.42, 0.34, 0.30) * HitFlash * 0.022 + EYES;
float wet_ = saturate(Wet) * SOAKS * saturate(normalize(N).z * 0.6 + 0.55); a *= lerp(1.0, 0.58, wet_); rough = lerp(rough, rough * 0.45, wet_); Rough = rough; Shade = orm.r; Solid = orm.b; return a;"""
        soak, open_, wet, eyes = dict(Skin=("0.92", "1.0", "0.9", "0"), Bone=("0.80", "0.5", "0.6", "float3(0.30, 0.10, 1.0) * orm.b * EyeGlow"), Cloth=("0.75", "0.6", "0.35", "0"))[part]
        if version == "4":
            text = text.replace("float3(0.50, 0.49, 0.47) * edge", "float3(0.44, 0.49, 0.56) * edge").replace("dot(normalize(Eye), normalize(N))", "dot(normalize(Eye), normalize(lerp(Round, N, 0.25)))")  # by his shape, not by every pore: that was a glitter
            text = text.replace("(exp(-eye / 4.0) * 0.10 + exp(-eye / 11.0) * 0.0035)", "(exp(-eye / 1.5) * 0.24 + exp(-eye / 8.0) * 0.0040)")  # small and deep-set, as on the sheet
            eyes = "0"  # its blue channel says where cloth is, not where bone glows: at every edge between them there was a violet line (seen in the game, 27 December). The two eyes are lit by where they are
        text = text.replace("ASH)", ashen[part]).replace("EYE1", "%.2f, %.2f, %.2f" % tuple(eyes_at[0])).replace("EYE2", "%.2f, %.2f, %.2f" % tuple(eyes_at[1])).replace("SOAKS", dict(Skin="0.75", Bone="0.6", Cloth="1.0")[part]).replace("SOAK", soak).replace("OPEN", open_).replace("WET", wet).replace("EYES", eyes)
        c = g.code(text, 3, [("Uv", uv), ("Base", g.tex(t["BaseColor"])), ("Orm", g.tex(t["ORM"], "data")), ("Place", g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))), ("Eye", g.node(unreal.MaterialExpressionCameraVectorWS)), ("N", g.node(unreal.MaterialExpressionPixelNormalWS)), ("Round", g.node(unreal.MaterialExpressionVertexNormalWS)),
                             ("T", g.node(unreal.MaterialExpressionTime)), ("Burn", g.number("Burn", 0.0)), ("HitFlash", g.number("HitFlash", 0.0)), ("Lift", g.number("Lift", 1.0)), ("Rim", g.number("Rim", 0.05)), ("EyeGlow", g.number("EyeGlow", 9.0)), ("Wet", told(g, "Wet"))] + cuts, [("Emit", 3), ("Rough", 1), ("Shade", 1), ("Solid", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Emit"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Shade")
        if part == "Cloth":
            g.m.set_editor_property("opacity_mask_clip_value", 0.40)
            g.out(c, P.MP_OPACITY_MASK, "Solid")
        n = g.node(unreal.MaterialExpressionTextureSample, texture=t["Normal"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        g.link(uv, n, "UVs")
        g.out(n, P.MP_NORMAL, "RGB")
        g.done()
        # An instance each, so a paler or bloodier one later needs no new material.
        path = to + "/MI_AshenHollow_" + part
        one = EAL.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset("MI_AshenHollow_" + part, to, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(one, g.m)
        MEL.set_material_instance_scalar_parameter_value(one, "Lift", lift[part]); MEL.set_material_instance_scalar_parameter_value(one, "Rim", rim)  # dark on dark, he was lost at dusk
        EAL.save_loaded_asset(one)
        made["M_AshenHollow_" + part] = one
    own = os.path.isdir(os.path.join(src, "Anims"))
    bones = None if own else EAL.load_asset("/Game/Characters/AshenHollow/SK_AshenHollow").get_editor_property("skeleton")
    mesh = fbx(os.path.join(src, "SK_AshenHollow.fbx"), to, "SK_AshenHollow", skeletal=True, **(dict(skeleton=bones) if bones else {}))
    changed = assign(mesh, made)
    if not receipts.is_new(mesh):
        if changed:
            EAL.save_loaded_asset(mesh)
        if own:
            moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
        return
    try:
        library = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) if hasattr(unreal, "SkeletalMeshEditorSubsystem") else unreal.EditorSkeletalMeshLibrary
        done = library.regenerate_lod(mesh, 4)
        note("Hollow detail levels: %s, corners in each %s" % (done, [library.get_num_verts(mesh, i) for i in range(4)]))
    except Exception as error:
        note("Hollow has one detail level only: %s" % error)
    EAL.save_loaded_asset(mesh)
    note("Hollow is %.0f cm tall" % (mesh.get_bounds().box_extent.z * 2))
    if own:
        moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
    EAL.save_directory(to)


def dress(who, parts):
    """One man's body and hair, and each garment apart from the others, all on the knight's skeleton. Tools/Creatures/people.py says who there is."""
    src, to = os.path.join(ART, "Characters", who), "/Game/Characters/" + who
    skeleton = EAL.load_asset("/Game/Characters/VoidKnight/SK_VoidKnight").get_editor_property("skeleton")
    made = {}
    for part in [p for p in parts if p != "Tools"] + ["Rope"]:
        t = {k: texture(os.path.join(src, "T_%s_%s_%s.png" % (who, part, k)), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
        cloth = part in ("Tunic", "Trousers", "Hood")
        g = Graph(to + "/M_%s_%s" % (who, part), two_sided=cloth or part == "Hair", usage=SKIN, blend=unreal.BlendMode.BLEND_MASKED if cloth else None)
        uv = g.node(unreal.MaterialExpressionTextureCoordinate)
        # A little of the sky along his edges, so he never sinks into the ground he walks on. Wet: rain darkens cloth and makes it shine.
        text = """
float3 a = Texture2DSample(Base, BaseSampler, Uv).rgb * Lift; float3 orm = Texture2DSample(Orm, OrmSampler, Uv).rgb; float wet = saturate(Wet) * SOAK;
float edge = pow(1.0 - saturate(abs(dot(normalize(Eye), normalize(N)))), 3.5); float up = saturate(normalize(N).z * 0.6 + 0.5);
a *= lerp(1.0, 0.55, wet * (0.45 + 0.55 * up));
Emit = float3(0.42, 0.50, 0.72) * edge * up * orm.r * Rim + EYES; Rough = lerp(orm.g, orm.g * 0.42, wet * up); Shade = orm.r; Solid = orm.b; return a;"""
        text = text.replace("SOAK", {"Body": "0.35", "Hair": "0.8", "Boots": "0.7", "Apron": "0.6"}.get(part, "1.0")).replace("EYES", "0")
        c = g.code(text, 3, [("Uv", uv), ("Base", g.tex(t["BaseColor"])), ("Orm", g.tex(t["ORM"], "data")), ("Eye", g.node(unreal.MaterialExpressionCameraVectorWS)), ("N", g.node(unreal.MaterialExpressionPixelNormalWS)),
                             ("Lift", g.number("Lift", 1.22)), ("Rim", g.number("Rim", 0.09)), ("Wet", told(g, "Wet"))], [("Emit", 3), ("Rough", 1), ("Shade", 1), ("Solid", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Emit"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Shade")
        if cloth:
            g.m.set_editor_property("opacity_mask_clip_value", 0.40)
            g.out(c, P.MP_OPACITY_MASK, "Solid")
        n = g.node(unreal.MaterialExpressionTextureSample, texture=t["Normal"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        g.link(uv, n, "UVs")
        g.out(n, P.MP_NORMAL, "RGB")
        made["M_%s_%s" % (who, part)] = g.done()
    if "Tools" in parts:
        for name, rgb, rough, metal in dict(Keeper=(("Wood", (.13, .085, .050), .8, 0.0), ("Straw", (.150, .105, .055), .92, 0.0)), Labourer=(("Clay", (.150, .078, .045), .55, 0.0), ("Ale", (.060, .028, .008), .12, 0.0))).get(who, (("Wood", (.10, .06, .035), .75, 0.0), ("Steel", (.10, .10, .105), .42, 1.0), ("Hot", (.03, .015, .01), .9, 0.0))):
            g = Graph(to + "/M_%s_%s" % (who, name), usage=SKIN)
            g.out(g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*rgb, 1)), P.MP_BASE_COLOR); g.out(g.node(unreal.MaterialExpressionConstant, r=rough), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=metal), P.MP_METALLIC)
            if name == "Hot":  # bright at the end that lay in the coals; it never cools, for he has just drawn it out
                g.out(g.code("return float3(1.0, 0.20, 0.03) * (7.0 + 1.5 * sin(T * 3.1));", 3, [("T", g.node(unreal.MaterialExpressionTime))]), P.MP_EMISSIVE_COLOR)
            made["M_%s_%s" % (who, name)] = g.done()
    count = []
    for part in parts:
        mesh = fbx(os.path.join(src, "SK_%s_%s.fbx" % (who, part)), to, "SK_%s_%s" % (who, part), skeletal=True, skeleton=skeleton)
        changed = assign(mesh, made)
        if not receipts.is_new(mesh):
            count.append(part + " unchanged")
            if changed:
                EAL.save_loaded_asset(mesh)
            continue
        try:
            library = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) if hasattr(unreal, "SkeletalMeshEditorSubsystem") else unreal.EditorSkeletalMeshLibrary
            library.regenerate_lod(mesh, 3)
            count.append("%s %s" % (part, [library.get_num_verts(mesh, i) for i in range(3)]))
        except Exception as error:
            count.append("%s one level only: %s" % (part, error))
        EAL.save_loaded_asset(mesh)
    EAL.save_loaded_asset(skeleton)
    EAL.save_directory(to)
    note(who + ", corners at each distance: " + "; ".join(count))


def vessel():
    """The Vessel as he begins, in rags."""
    dress("Vessel", ["Body", "Hair", "Tunic", "Trousers", "Boots", "Wraps", "Hood"])
    dress("Traveller", ["Tunic", "Trousers", "Boots", "Hood"])  # what the merchant sells, cut to the same body


def arms():
    """What lies in the field for him to find: a sword, a bow and its arrows (Tools/Art/arms.py). The staff has its own stage."""
    src, to = os.path.join(ART, "Weapons"), "/Game/Weapons/Starter"
    for name in ("Sword", "Bow", "Arrow"):
        t = {k: texture(os.path.join(src, "T_%s_%s.png" % (name, k)), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
        look = painted(to + "/M_" + name, t["BaseColor"], t["Normal"], t["ORM"], usage=[], two_sided=name == "Arrow")
        mesh = fbx(os.path.join(src, "SM_%s.fbx" % name), to, "SM_" + name)
        assign(mesh, {"M_" + name: look})
        EAL.save_loaded_asset(mesh)
        size = mesh.get_bounding_box()
        note("%s runs from %.0f to %.0f cm, and %.0f to %.0f from back to front" % (name, size.min.z, size.max.z, size.min.y, size.max.y))
    g = Graph(to + "/M_Arms_String")
    g.out(g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(.16, .13, .09, 1)), P.MP_BASE_COLOR); g.out(g.node(unreal.MaterialExpressionConstant, r=0.9), P.MP_ROUGHNESS)
    g.done()


def residents():
    """The people of the lane: a smith, a merchant, a woman of the village, and their work."""
    dress("Smith", ["Body", "Hair", "Tunic", "Trousers", "Boots", "Wraps", "Apron", "Tools"])
    dress("Merchant", ["Body", "Hair", "Tunic", "Trousers", "Boots", "Hood"])
    dress("Villager", ["Body", "Tunic", "Boots", "Hood", "Apron"])
    dress("Keeper", ["Body", "Tunic", "Boots", "Hood", "Apron", "Tools"])
    dress("Labourer", ["Body", "Hair", "Tunic", "Trousers", "Boots", "Tools"])
    moves(EAL.load_asset("/Game/Characters/VoidKnight/SK_VoidKnight"), os.path.join(ART, "Characters", "Residents", "Anims"), "/Game/Characters/Residents/Anims")


def screen():
    """What is drawn on the glass: the ironwork, the lettering, and the materials for the two liquids, the wound and the title (UI/AOEHUD.cpp).
    A material on the screen is written to it as it is, without the camera's exposure or gamma, so each one ends in SEEN."""
    src, to = os.path.join(ART, "UI"), "/Game/UI"
    if not os.path.isdir(src):
        note("no pictures for the screen; it keeps its plain lines")
        return
    t = {}
    for name in ("Frame", "Enemy", "Key", "Corner", "Rule", "Letters", "Title", "Gem", "Noise"):
        a = t[name] = texture(os.path.join(src, "T_HUD_%s.png" % name), to, "data" if name in ("Gem", "Noise") else "color", whole=True)
        if name not in ("Gem", "Noise"):
            a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        a.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        if name != "Noise":
            a.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); a.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        EAL.save_loaded_asset(a)
    SEEN = "pow(max(%s, 0.0), 1.0 / 2.2)"

    def look(name, text, numbers, pictures):
        g = Graph(to + "/M_HUD_" + name, blend=unreal.BlendMode.BLEND_TRANSLUCENT, unlit=True, two_sided=True)
        c = g.code(text, 3, [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("T", g.node(unreal.MaterialExpressionTime))] + [(n, g.number(n, v)) for n, v in numbers] + [(n, g.tex(t[p], kind)) for n, p, kind in pictures], [("Solid", 1)])
        g.out(c, P.MP_EMISSIVE_COLOR); g.out(c, P.MP_OPACITY, "Solid"); g.done()

    # Old blood in a glass tube. Uv.x runs from the stone outwards. It leans as it empties, darker below, and a skin of light lies along the glass.
    look("Vial", """float x = Uv.x, y = Uv.y * 2.0 - 1.0; float body = sqrt(saturate(1.0 - y * y)); float n1 = Texture2DSample(Noise, NoiseSampler, float2(x * 0.42 - T * 0.006, Uv.y * 0.035 + T * 0.004)).r, n2 = Texture2DSample(Noise, NoiseSampler, float2(x * 0.95 + T * 0.009, Uv.y * 0.080 - T * 0.006)).g; float n = n1 * 0.6 + n2 * 0.4;
float edge = Share + step(0.002, Share) * step(Share, 0.998) * (0.0045 * sin(y * 2.3 + T * 2.1) + 0.0030 * sin(T * 3.4 + 1.0) - 0.010 * y * y - 0.004 * y); float in_ = smoothstep(edge + 0.0035, edge - 0.0035, x), was = smoothstep(Trail + 0.004, Trail - 0.004, x) * (1.0 - in_);
float low = saturate((0.32 - Share) * 4.0) * (0.5 + 0.5 * sin(T * 4.2)); float3 blood = lerp(float3(0.045, 0.0012, 0.0014), float3(0.36, 0.016, 0.010), saturate((n - 0.30) * 1.7)) * (0.30 + 0.85 * body) * lerp(1.12, 0.62, Uv.y); blood += float3(0.55, 0.045, 0.022) * smoothstep(0.030, 0.0, abs(edge - x)) * 0.55 * body + float3(0.30, 0.01, 0.005) * low * body;
float3 c = float3(0.0075, 0.0068, 0.0072) * (0.6 + body); c = lerp(c, float3(0.115, 0.050, 0.022) * (0.4 + 0.6 * body), was * 0.85); c = lerp(c, blood, in_); c += float3(0.80, 0.86, 1.0) * (0.17 * smoothstep(0.16, 0.0, abs(y + 0.56)) * (0.55 + 0.45 * n2) + 0.030 * smoothstep(0.20, 0.0, abs(y - 0.70)));
Solid = 0.96; return %s;""" % (SEEN % "c"), [("Share", 1.0), ("Trail", 1.0)], [("Noise", "Noise", "data")])
    # Aether: violet light inside a cracked stone, as high as there is aether. Above that the stone is dead, and only its cracks remember.
    look("Stone", """float4 g = Texture2DSample(Gem, GemSampler, Uv); float n = Texture2DSample(Noise, NoiseSampler, Uv * 0.13 + float2(T * 0.004, -T * 0.006)).r; float high = g.b + (n - 0.5) * 0.10 + 0.008 * sin(T * 1.9 + Uv.x * 9.0); float in_ = smoothstep(Share + 0.035, Share - 0.035, high) * step(0.004, Share); float crack = g.g, light_ = g.r;
float2 p = Uv * 2.0 - 1.0; float round_ = sqrt(saturate(1.0 - dot(p, p))); float beat = 0.80 + 0.20 * sin(T * 1.3 + n * 5.0); float3 dead = float3(0.030, 0.027, 0.034) * (0.35 + 1.6 * light_) + float3(0.075, 0.032, 0.16) * crack * 0.5; float3 live = float3(0.085, 0.020, 0.26) * (0.25 + 2.1 * light_ * light_ + 0.9 * n * round_) + float3(0.62, 0.30, 1.0) * crack * beat * 0.95 + float3(0.30, 0.12, 0.70) * smoothstep(0.05, 0.0, abs(high - Share)) * 0.6;
float3 c = lerp(dead, live, in_); Solid = g.a; return %s;""" % (SEEN % "c"), [("Share", 1.0)], [("Gem", "Gem", "data"), ("Noise", "Noise", "data")])
    # Being hurt: the edges of sight darken and run with it, threads inwards. Never over the middle, where he is.
    look("Wound", """float2 p = (Uv - 0.5) * 2.0; float n1 = Texture2DSample(Noise, NoiseSampler, Uv * float2(2.6, 1.5)).r, n2 = Texture2DSample(Noise, NoiseSampler, Uv * float2(6.4, 3.6) + 0.37).g, n3 = Texture2DSample(Noise, NoiseSampler, Uv * float2(13.0, 7.3) + 0.11).r; float rim = pow(pow(abs(p.x), 3.2) + pow(abs(p.y), 3.0), 0.42); float a = rim + (n1 - 0.5) * 0.42 + (n2 - 0.5) * 0.22; float reach = lerp(1.02, 0.66, Shown); float wet = smoothstep(reach - 0.10, reach + 0.42, a), thread = smoothstep(reach - 0.22, reach + 0.05, a) * smoothstep(0.58, 0.72, n3 * 0.6 + n2 * 0.4);
Solid = saturate(wet * 0.88 + thread * 0.40) * saturate(Shown * 1.6); return %s;""" % (SEEN % "lerp(float3(0.060, 0.0020, 0.0020), float3(0.010, 0.0004, 0.0005), saturate(wet * 1.2 - 0.25)) * (0.7 + 0.6 * n2)"), [("Shown", 0.0)], [("Noise", "Noise", "data")])
    # The owner's lettering. The violet in its cracks breathes, a slow light passes over the metal, and it comes up out of the dark from below.
    look("Title", """float4 t = Texture2DSample(Art, ArtSampler, Uv); float violet = saturate((min(t.r, t.b) - t.g * 1.35) * 5.0) * step(t.g + 0.03, t.b); float n = Texture2DSample(Noise, NoiseSampler, Uv * float2(1.3, 0.8) + T * 0.02).r; float sweep = smoothstep(0.11, 0.0, abs(Uv.x + Uv.y * 0.22 - frac(T * 0.055) * 2.2 + 0.4));
float3 c = t.rgb * (1.0 + 0.75 * sweep * (0.4 + n)) + t.rgb * violet * (1.1 + 1.0 * sin(T * 1.7 + n * 8.0)); float rise = smoothstep(0.0, 0.25, Shown * 1.45 - Uv.y * 0.75 + (n - 0.5) * 0.5); Solid = t.a * rise; return %s;""" % (SEEN % "c"), [("Shown", 1.0)], [("Art", "Title", "color"), ("Noise", "Noise", "data")])
    EAL.save_directory(to)
    note("the screen's ironwork and lettering are ready")


def effects():
    src, to = os.path.join(ART, "FX"), "/Game/FX"
    pic = {k: texture(os.path.join(src, "T_Fx_%s.png" % k), to + "/Textures", kind, whole=True) for k, kind in (("Splash", "film"), ("BloodFly", "film"), ("Bolt", "film"), ("Dust", "film"), ("Smoke", "data"), ("Veil", "grey"), ("Marks", "data"), ("FireBlast", "film"), ("FireFlame", "film"), ("FireComet", "film"), ("FireTongue", "film"), ("FireBed", "film"), ("FireShade", "grey"))}

    def basics(g):
        """Age, seed and strength, and the colour, as every particle carries them."""
        def data(i):
            return g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=0.5)
        two = g.node(unreal.MaterialExpressionAppendVector)
        g.link(data(0), two, "A"); g.link(data(1), two, "B")
        four = g.node(unreal.MaterialExpressionAppendVector)
        g.link(two, four, "A"); g.link(data(5), four, "B")
        rgb = g.node(unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=2)
        return [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("T", g.node(unreal.MaterialExpressionTime)), ("A", g.to_pixel(four)), ("Tint", g.to_pixel(rgb))]

    START = "float2 u = Uv * 2.0 - 1.0; float age = A.x, seed = A.y, power = A.z; float r = length(u); float alpha = 0; float3 col = 0;\n"
    # A film strip: ROWS films of LONG pictures each, two pictures mixed so it never steps.
    STRIP = "float film = floor(frac(seed * 13.7) * FILMS), at = min(age, 0.999) * (LONG - 1.0); float p0 = film * LONG + floor(at), p1 = film * LONG + min(floor(at) + 1.0, LONG - 1.0); float2 g0 = (float2(fmod(p0, 8.0), floor(p0 / 8.0)) + Uv) / 8.0, g1 = (float2(fmod(p1, 8.0), floor(p1 / 8.0)) + Uv) / 8.0;\n"

    def sheet(name, blend, code, film=None, films=(1, 1)):
        g = Graph("/Game/FX/" + name, blend=blend, unlit=True, two_sided=True, usage=INSTANCED)
        strip = STRIP.replace("FILMS", "%.1f" % films[0]).replace("LONG", "%.1f" % films[1]) if film else ""
        c = g.code(NOISE + START + strip + code + "\nOpacity = saturate(alpha); return col;", 3, basics(g) + ([("Pic", g.tex(film, "data"))] if film else []), [("Opacity", 1)])
        g.out(c, P.MP_EMISSIVE_COLOR)
        fade = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=14.0)
        g.link(c, fade, "Opacity", "Opacity")
        if blend == unreal.BlendMode.BLEND_ADDITIVE:
            mul = g.node(unreal.MaterialExpressionMultiply)
            g.link(c, mul, "A"); g.link(fade, mul, "B")
            g.out(mul, P.MP_EMISSIVE_COLOR)
        g.out(fade, P.MP_OPACITY)
        g.done()

    add, see, both = unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_ALPHA_COMPOSITE
    # Fire and smoke are films of burning gas (Tools/Art/fx/gas3.c, gas_pack.py). The picture holds the root of the light as a share of RANGE, and how much is hidden.
    # ACROSS, DOWN: how the pictures lie. RING: it runs round for ever, each one from its own moment; otherwise once, over the life of the thing.
    def reel(across, down, ring, speed=30.0):
        return ("float many = ACROSS * DOWN; float at = %s; float p0 = floor(at), p1 = %s; float2 lie = float2(ACROSS, DOWN), g0 = (float2(fmod(p0, ACROSS), floor(p0 / ACROSS)) + Uv) / lie, g1 = (float2(fmod(p1, ACROSS), floor(p1 / ACROSS)) + Uv) / lie; float mixed = frac(at);\n"
                "float4 s = lerp(Texture2DSample(Pic, PicSampler, g0), Texture2DSample(Pic, PicSampler, g1), mixed); float3 fire = s.rgb * s.rgb * RANGE; float hidden = s.a;\n"
                % (("frac(seed * 7.31 + T * %.1f / many) * many" % speed, "fmod(p0 + 1.0, many)") if ring else ("saturate(age) * 0.999 * (many - 1.0)", "min(p0 + 1.0, many - 1.0)"))).replace("ACROSS", "%.1f" % across).replace("DOWN", "%.1f" % down).replace("RANGE", "6.0")

    # How hot gas looks. The film holds how much light there is; shown as it was it burned out to cream in the game (27 December), so the light is given its depth back and its colour goes by its heat: red at the edge, orange, and only the heart is yellow.
    GLOW = "float heat = clamp(fire.r / 3.2 * WARM, 0.0, 1.25); fire = pow(heat, POWER) * float3(1.0, BASE + 0.31 * pow(min(heat, 1.0), 1.7), 0.004 + 0.085 * heat * heat * heat);\n"
    # For the films of 27 December: orange all the way out. Pure red in the thin parts turned pink over lit ground (seen in the game).
    def blaze(much):
        return "float heat = clamp(fire.r / 3.2, 0.0, 1.25); fire = pow(heat, 1.55) * float3(1.0, 0.12 + 0.34 * pow(min(heat, 1.0), 1.3), 0.005 + 0.09 * heat * heat * heat) * %.2f;\n" % much
    def glow(power, base, warm="1.0"):
        return GLOW.replace("POWER", "%.2f" % power).replace("BASE", "%.3f" % base).replace("WARM", warm)
    # Two drifting layers of cloud, bent by a third. It eats what it is held against, so that nothing filmed keeps its round outline to the end.
    CLOUD = "float2 cp = float2(u.x * cos(seed * 6.28) - u.y * sin(seed * 6.28), u.x * sin(seed * 6.28) + u.y * cos(seed * 6.28)); float bend_ = Texture2DSample(Cloud, CloudSampler, cp * 0.13 + seed * float2(7.3, 12.4) + float2(0, age * 0.05)).b - 0.5; cp += bend_ * float2(0.7, -0.6); float billow = Texture2DSample(Cloud, CloudSampler, cp * 0.36 + float2(-seed * 7.3, age * 0.09)).g; float cloud = Texture2DSample(Cloud, CloudSampler, cp * 0.17 + float2(seed * 15.3, -age * 0.06)).r * 0.5 + billow * 0.5;\n"

    def fire(name, film, across, down, ring, code, soft, lit=False):
        """Light added, smoke laid over what is behind. Smoke is lit by the lanterns and the sky like everything else."""
        g = Graph("/Game/FX/" + name, blend=both, unlit=not lit, two_sided=True, usage=INSTANCED)
        if lit:
            g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
        c = g.code(START + (reel(across, down, ring) if film else "float3 fire = 0; float hidden = 0;\n") + code + "\nBody = saturate(hidden) * Soft * Near; Skin = tone * Body; return fire * Soft * Near;", 3,
                   basics(g) + ([("Pic", g.tex(film, "film"))] if film else []) + [("Soft", g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=soft)), ("Eye", g.node(unreal.MaterialExpressionPixelDepth))] + ([("Cloud", g.tex(pic["Smoke"], "data"))] if lit else []) + ([("Shade", g.tex(pic["FireShade"], "grey"))] if lit and film else []), [("Body", 1), ("Skin", 3)])
        g.out(c, P.MP_EMISSIVE_COLOR); g.out(c, P.MP_OPACITY, "Body")
        if lit:
            g.out(c, P.MP_BASE_COLOR, "Skin"); g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_SPECULAR)
        g.done()
    NEAR = "float Near = smoothstep(60.0, 160.0, Eye); float3 tone = 0;\n"
    BORN = "float born = age < 0.0 ? 1.0 : smoothstep(0.0, 0.10, age) * (1.0 - smoothstep(0.50, 1.0, age)); "
    # A flame eats itself from its thin places when it goes out, instead of fading like a picture.
    # The flame on a staff and on a torch is still the film of gas3.c. The bolt, the tongues and the blast are fire4.c's (27 December) and hold tongues and sheets of their own, so nothing is laid over them: only their colour goes by their heat.
    fire("M_FxFlame", pic["FireFlame"], 8, 4, True, NEAR + BORN + "float bright = max(fire.r, 0.001); float left = saturate((bright - (1.0 - born) * 2.2) / bright); " + glow(1.4, 0.085) + "fire *= left * power * 1.9; hidden *= left * min(power, 1.0) * 0.8;", 12.0)
    fire("M_FxComet", pic["FireComet"], 4, 8, True, NEAR + blaze(3.0) + "fire *= power; hidden *= min(power, 1.0);", 10.0)
    # What goes on burning on the ground: low, broad, and it eats itself from the edges when it goes out.
    fire("M_FxBed", pic["FireBed"], 8, 4, True, NEAR + BORN + "float bright = max(fire.r, 0.001); float left = saturate((bright - (1.0 - born) * 3.0) / bright); " + blaze(1.35) + "fire *= left * power; hidden *= left * min(power, 1.0) * 0.55;", 10.0)
    # One tongue thrown to the right, once, over its life.
    whole = reel  # two throws of sixteen pictures lie in the sheet; the seed says which
    reel = lambda *k: whole(*k).replace("saturate(age) * 0.999 * (many - 1.0)", "floor(frac(seed * 13.7) * 2.0) * 16.0 + saturate(age) * 14.99")
    fire("M_FxTongue", pic["FireTongue"], 4, 8, False, NEAR + blaze(1.3) + "fire *= power; hidden *= min(power, 1.0) * (1.0 - smoothstep(0.75, 1.0, age));", 16.0)
    reel = whole
    SHADE = "float shade = lerp(Texture2DSample(Shade, ShadeSampler, g0).r, Texture2DSample(Shade, ShadeSampler, g1).r, mixed);\n"
    fire("M_FxBlast", pic["FireBlast"], 8, 8, False, NEAR + SHADE + CLOUD + blaze(1.25) + "float gone = 1.0 - smoothstep(0.66, 1.0, age); fire *= power * (1.0 + 0.15 * (1.0 - smoothstep(0.02, 0.07, age))); float left = smoothstep(-0.22, 0.30, cloud - lerp(-0.45, 0.95, smoothstep(0.30, 1.0, age))); hidden *= left * gone * min(power, 1.0) * lerp(1.0, 0.62, smoothstep(0.30, 0.55, age)); tone = float3(0.135, 0.122, 0.112) * (0.25 + 0.75 * shade);", 26.0, lit=True)
    # Loose smoke, mist and dust: torn wisps with nothing in the middle of them that could be called an edge.
    fire("M_FxSmoke", None, 1, 1, False, (NEAR + CLOUD + "float thin = smoothstep(0.0, 0.14, age) * (1.0 - smoothstep(0.35, 1.0, age)); float d = max((1.0 - smoothstep(0.0, 1.0, r)) * 1.25 + (cloud - 0.5) * 2.4 - 0.32 - 0.30 * age, 0.0) * smoothstep(1.0, 0.75, r); hidden = (1.0 - exp(-1.7 * d)) * thin * min(power * 1.5, 1.0); float shade = saturate(0.16 + 0.95 * billow); /* the sky makes all smoke blue; soot is not */ Tint = lerp(dot(Tint, float3(0.3, 0.55, 0.15)).xxx * float3(1.12, 1.0, 0.86), Tint, 0.45); tone = Tint * (0.35 + 0.65 * shade) * 5.0; fire = Tint * hidden * (0.4 + 0.6 * shade) * 0.35;"), 26.0, lit=True)
    sheet("M_FxEmber", add, "float2 q = u * float2(1.0, 2.4); float core = exp(-dot(q, q) * 7.0); alpha = core * (1.0 - age * age) * power * smoothstep(1.0, 0.8, r); float3 cool = pow(max(Tint, 0.0001), 1.0 + 1.5 * max(age, 0.0)); /* as it cools it goes from yellow to a deep red */ col = lerp(cool, 1.0, core * 0.45 * (1.0 - age)) * 26.0 * (1.15 - age);")
    # Hot air and the push of a blast. They give no light: they only bend what is behind them.
    def bend(name, code):
        g = Graph("/Game/FX/" + name, blend=see, unlit=True, two_sided=True, usage=INSTANCED)
        modes = unreal.RefractionMode
        g.m.set_editor_property("refraction_method", next((getattr(modes, n) for n in dir(modes) if n.replace("_", "").upper() == "RM2DOFFSET"), None) or modes.RM_2D_OFFSET)
        c = g.code(NOISE + START + "float2 push = 0;\n" + code + "\nreturn push * Soft;", 2, basics(g) + [("Soft", g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=20.0))])
        g.out(c, P.MP_REFRACTION); none = g.node(unreal.MaterialExpressionConstant, r=0.0); g.out(none, P.MP_EMISSIVE_COLOR); g.out(none, P.MP_OPACITY)
        g.done()
    bend("M_FxHaze", "float rise = T * 1.6 + seed * 31.0; float here = smoothstep(1.0, 0.25, r) * power * (age < 0.0 ? 1.0 : smoothstep(0.0, 0.15, age) * (1.0 - age)); float2 w = float2(fn.n(float3(u * 3.4 + float2(0, rise), seed * 9.0)) - fn.n(float3(u * 3.4 + float2(3.7, rise), seed * 9.0)), fn.n(float3(u * 3.4 + float2(9.1, rise * 1.2), seed * 5.0)) - 0.5); push = w * here * 0.030;")
    bend("M_FxShock", "float ring = 0.12 + 0.86 * sqrt(max(age, 0.0)); float w = (r - ring) / 0.10; push = u / max(r, 0.01) * w * exp(-w * w * 2.0) * (1.0 - age) * (1.0 - age) * power * smoothstep(1.0, 0.94, r) * 0.055;")

    # Liquid is solid, not a glow: it is lit by the lanterns and the moon like everything else, and shines where it is wet.
    def liquid(name, code, film=None, films=(1, 1), ring=None, shine=0.08, rough=0.38):
        g = Graph("/Game/FX/" + name, blend=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, usage=INSTANCED)
        g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        g.m.set_editor_property("enable_responsive_aa", True)
        strip = STRIP.replace("FILMS", "%.1f" % films[0]).replace("LONG", "%.1f" % films[1]) if film else ""
        strip = ring or strip
        # Where it is thin the light goes through it and it is red; where it is deep it is nearly black. A little of its own red is always there, or it is lost against wet ground at dusk: far too little to glow.
        c = g.code(START + strip + "float3 n = float3(0, 0, 1); float thick = 1;\n" + code + "\nBump = normalize(n); Cut = saturate(alpha) * lerp(0.80, 1.0, saturate(thick * 1.6)); float3 deep = Tint * lerp(1.9, 0.42, saturate(thick * 1.25)); float wet = pow(saturate(dot(normalize(float3(n.xy * 2.0, n.z)), float3(-0.451, -0.551, 0.702))), 42.0); /* a small wet point where it bulges; far too little to light anything */ Seen = (deep * 0.10 + float3(0.62, 0.56, 0.56) * wet * 0.11) * Cut; return deep;", 3, basics(g) + ([("Pic", g.tex(film, "film"))] if film else []), [("Bump", 3), ("Cut", 1), ("Seen", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_OPACITY, "Cut"); g.out(c, P.MP_EMISSIVE_COLOR, "Seen")
        g.out(g.node(unreal.MaterialExpressionConstant, r=rough), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=shine), P.MP_SPECULAR)
        g.done()
    # Blood is filmed wet (blood4.c, 27 December). Red: how much light comes through it, thin is red and deep is nearly black. Green: what its skin mirrors, a third of the square of it.
    # Blue: how far it faces up. It takes the light of the place it is in; only the mirrored sky and lanterns, and a breath of its own red, are its own. It never glows.
    def wet(name, film, strip):
        g = Graph("/Game/FX/" + name, blend=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, usage=INSTANCED)
        g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
        g.m.set_editor_property("enable_responsive_aa", True)
        c = g.code(START + strip + "float mirror = pow(s.g, 3.6) * 5.0; /* deep is nearly black, only a thin edge lets the light through; what it mirrors is small and sharp, or it is meat and not liquid */ col = lerp(Tint * float3(0.24, 0.15, 0.15), Tint * float3(3.6, 1.8, 1.5), pow(s.r, 2.1)) * (0.50 + 0.85 * s.b); Cut = saturate(s.a * 1.25 * min(power, 1.0)); Seen = col * 0.12 + float3(0.80, 0.68, 0.64) * mirror * 0.058; return col;", 3, basics(g) + [("Pic", g.tex(film, "film"))], [("Cut", 1), ("Seen", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_OPACITY, "Cut"); g.out(c, P.MP_EMISSIVE_COLOR, "Seen"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.35), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.10), P.MP_SPECULAR)
        g.done()
    wet("M_FxBlood", pic["Splash"], STRIP.replace("FILMS", "4.0").replace("LONG", "16.0") + "float4 s = lerp(Texture2DSample(Pic, PicSampler, g0), Texture2DSample(Pic, PicSampler, g1), smoothstep(0.3, 0.7, frac(at)));\n")
    wet("M_FxGout", pic["BloodFly"], "float many = 32.0; float p0 = floor(frac(seed * 7.31 + T * 44.0 / many) * many); float4 s = Texture2DSample(Pic, PicSampler, (float2(fmod(p0, 4.0), floor(p0 / 4.0)) + Uv) / float2(4.0, 8.0));\n")
    liquid("M_FxDrop", "float2 q = u + float2(0.12 * sin(u.y * 5.0 + seed * 40.0), 0.15 * sin(u.x * 4.0 + seed * 90.0)); r = length(q); n = float3(q * 0.9, sqrt(saturate(1.0 - r * r)) + 0.1); alpha = r < 0.55 + 0.4 * frac(seed * 31.0) ? 1.0 : 0.0; thick = 0.7;")

    # A stroke of lightning: a leader feels its way across, then the whole channel lights at once and flickers out, the side channels first.
    g = Graph("/Game/FX/M_FxLightning", blend=add, unlit=True, two_sided=True, usage=INSTANCED)
    c = g.code(START + """float row = floor(frac(seed * 11.3) * 8.0); float4 s = Texture2DSample(Pic, PicSampler, float2(Uv.x, (row + Uv.y) / 8.0)); float when = s.b, much = s.a; float full = saturate(Tint.x / 5.0);
float lead = 0.16, hit = max(age - lead, 0.0) / (1.0 - lead); float reach = smoothstep(when - 0.02, when + 0.10, age / lead); float h1 = frac(seed * 71.0), h2 = frac(seed * 133.0);
float again = 0.55 * exp(-abs(hit - 0.26 - 0.12 * h1) * 26.0) + 0.38 * exp(-abs(hit - 0.52 - 0.18 * h2) * 22.0); float burn = age < lead ? 0.22 * reach : exp(-hit * 6.5) + again * step(0.15, hit);
float left = pow(saturate(much), 0.35 + 5.0 * hit); float heart = s.r * (0.12 + 0.88 * left), halo = pow(s.g, 1.0 / 0.6) * 3.2; float wide = pow(saturate(halo * 0.62), 3.0) * full;
float3 hot = lerp(float3(0.62, 0.72, 1.0), float3(0.95, 0.97, 1.0), saturate(burn)); float3 e = hot * (heart * 22.0 + wide * 20.0) * burn + float3(0.20, 0.27, 0.85) * halo * left * burn * (0.55 + 1.1 * full) + float3(0.34, 0.20, 0.42) * s.r * much * (1.0 - age) * 0.7 * step(lead, age); return e * power;""", 3, basics(g) + [("Pic", g.tex(pic["Bolt"], "film"))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.done()

    # A shaft of light: soft at its sides, uneven along its length because the air in it is, and thin at both ends of its life.
    g = Graph("/Game/FX/M_FxShaft", blend=add, unlit=True, two_sided=True, usage=INSTANCED)
    c = g.code(NOISE + START + """float up = Uv.x, across_ = abs(u.y); float open = 1.0 - pow(1.0 - saturate(age / 0.22), 3.0), shut = 1.0 - smoothstep(0.42, 1.0, age); float w = lerp(0.06, 0.55, open) * (0.75 + 0.25 * shut) * lerp(0.62, 1.0, up);
float body = exp(-pow(across_ / w, 2.0) * 2.2), heart = exp(-pow(across_ / (w * 0.22), 2.0) * 1.6) * 0.8; float side = u.y / w; float veil = fn.b(float3(side * 1.7 + seed * 40.0, up * 2.2 - T * 0.10, seed * 9.0)), streak = fn.n(float3(side * 6.5 + seed * 70.0, up * 0.8, T * 0.12)); float speck = smoothstep(0.80, 0.92, fn.n(float3(side * 24.0, up * 64.0 + T * 1.1, seed * 31.0))) * body;
float light = body * (0.35 + 1.15 * veil) * (0.55 + 0.9 * streak) + heart * (0.5 + 0.5 * open) + speck * 0.9; light = pow(max(light, 0.0), 1.35) * shut * smoothstep(1.0, 0.35, up) * smoothstep(1.0, 0.80, across_) * (0.55 + 1.7 * exp(-up * 6.0)); return Tint * light * power * Soft * 0.34;""", 3, basics(g) + [("Soft", g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=45.0))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.done()

    # Thrown-up ground, lit by whatever stands near it.
    g = Graph("/Game/FX/M_FxDust", blend=see, two_sided=True, usage=INSTANCED)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    c = g.code(START + reel(8, 8, False).split("float3 fire")[0] + "" + CLOUD + "float gone = 1.0 - smoothstep(0.48, 1.0, age); float left = smoothstep(-0.20, 0.34, cloud - lerp(-0.10, 0.95, smoothstep(0.05, 0.85, age))); Body = saturate(s.g * gone * left * power) * Soft * smoothstep(60.0, 160.0, Eye); return Tint * (0.22 + 0.95 * s.r) * (0.75 + 0.5 * billow);", 3,
               basics(g) + [("Pic", g.tex(pic["Dust"], "film")), ("Cloud", g.tex(pic["Smoke"], "data")), ("Soft", g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=34.0)), ("Eye", g.node(unreal.MaterialExpressionPixelDepth))], [("Body", 1)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_OPACITY, "Body"); g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_SPECULAR)
    g.done()

    # The air behind a blade: a thin fan, thickest at the edge and gone within a blink. It has no light of its own. How far back it reaches comes in the seed.
    g = Graph("/Game/FX/M_FxSweep", blend=see, two_sided=True, usage=INSTANCED)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    c = g.code(START + """float back = atan2(-u.y, u.x); back = back < 0.0 ? back + 6.2832 : back; float s = back / max(seed * 6.2832, 0.01); float band = smoothstep(0.38, 0.93, r) * smoothstep(1.0, 0.965, r); float lines = Texture2DSample(Cloud, CloudSampler, float2(r * 2.3, 0.013 * back)).r * 0.6 + Texture2DSample(Cloud, CloudSampler, float2(r * 6.1 + 0.37, 0.021 * back)).g * 0.4;
float left = s < 1.0 ? pow(1.0 - s, 1.5) * smoothstep(0.0, 0.03, s) : 0.0; float edge = exp(-pow((r - 0.93) / 0.035, 2.0)); Body = saturate(left * (band * smoothstep(0.30, 0.75, lines) * 0.42 + edge * 0.38) * power); Seen = Tint * Body * 0.05; return Tint;""", 3,
               basics(g) + [("Cloud", g.tex(pic["Smoke"], "data"))], [("Body", 1), ("Seen", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Seen"); g.out(c, P.MP_OPACITY, "Body"); g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_SPECULAR)
    g.done()

    # Silk of light: brightest where the folds lie one behind another.
    g = Graph("/Game/FX/M_FxVeil", blend=add, unlit=True, two_sided=True, usage=INSTANCED)
    c = g.code(START + reel(4, 8, True, 22.0).split("float3 fire")[0] + "float there = s.r * s.r; float born = age < 0.0 ? 1.0 : smoothstep(0.0, 0.18, age) * (1.0 - smoothstep(0.40, 1.0, age)); float3 e = Tint * there * 1.5 + lerp(Tint, 1.0, 0.55) * there * there * there * 5.0; return e * power * born * Soft;", 3,
               basics(g) + [("Pic", g.tex(pic["Veil"], "grey")), ("Soft", g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=12.0))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.done()

    marks(pic["Marks"])
    remains(src, to)
    EAL.save_directory("/Game/FX")


def blood():
    """Blood magic: the cord that ribbons are drawn with, and the lance (Tools/Art/blood_lance.py). Dark and wet. A little of its own red is always there, or it is lost against wet ground at dusk (seen in the game, 26 December). Far too little to glow."""
    g = Graph("/Game/FX/M_FxCord", blend=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, usage=INSTANCED)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    g.m.set_editor_property("enable_responsive_aa", True)

    def data(i):
        return g.to_pixel(g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=0.5))
    # Each piece is a tapered capsule, so neighbours run into each other without a seam. The unevenness belongs to the place in the world, not to the piece, or every joint would show.
    c = g.code(NOISE + """float x = Uv.x * (Length + 2.0) - 1.0, y = Uv.y * 2.0 - 1.0; float t = saturate(x / max(Length, 0.001)); float rough_ = fn.n(World * 0.23 + float3(0, 0, Seed * 31.0)), fine = fn.n(World * 0.61 - float3(0, 0, T * 1.6));
float h = max(lerp(WideA, WideB, t) * (0.76 + 0.48 * rough_), 0.03); float2 q = float2(x - t * Length, y) / h; float d = length(q); float up = sqrt(saturate(1.0 - d * d)); Bump = normalize(float3(q.x * 0.5 + (fine - 0.5) * 0.35, q.y * 0.95, up + 0.18));
Cut = smoothstep(1.0, 0.78, d) * saturate(Power); float vein = smoothstep(0.55, 0.85, fine) * up; float3 col = lerp(float3(0.460, 0.0200, 0.0180), float3(0.085, 0.0040, 0.0040), up) + float3(0.160, 0.007, 0.007) * vein; Seen = col * 0.30 * Cut; return col;""", 3,
               [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Seed", data(1)), ("WideA", data(2)), ("WideB", data(3)), ("Length", data(4)), ("Power", data(5))], [("Bump", 3), ("Cut", 1), ("Seen", 3)])
    g.out(c, P.MP_EMISSIVE_COLOR, "Seen"); g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_OPACITY, "Cut")
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.36), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.09), P.MP_SPECULAR)
    g.done()

    # The lance: clotted black at the heart, red only where it is thin enough for light, with wet running over it.
    g = Graph("/Game/Magic/M_BloodLance")
    c = g.code(NOISE + """float3 p = Local * 0.11; float a = fn.b(p * float3(1.0, 1.0, 0.35)), b = fn.n(p * float3(4.0, 4.0, 1.1) - float3(0, 0, T * 2.4)); float edge = pow(1.0 - saturate(abs(dot(normalize(Eye), normalize(N)))), 2.2); float thin = saturate(Shade.g);
float3 c = lerp(float3(0.040, 0.0022, 0.0024), float3(0.320, 0.0150, 0.0140), saturate(a * 0.9 + thin * 0.7 - 0.25)); c = lerp(c, float3(0.62, 0.030, 0.026), edge * 0.65) * (0.35 + 0.65 * Shade.r); Seen = c * 0.30; Rough = lerp(0.52, 0.16, smoothstep(0.42, 0.62, b)); return c;""", 3,
               [("Local", g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))), ("T", g.node(unreal.MaterialExpressionTime)), ("Eye", g.node(unreal.MaterialExpressionCameraVectorWS)), ("N", g.node(unreal.MaterialExpressionPixelNormalWS)), ("Shade", g.node(unreal.MaterialExpressionVertexColor))], [("Rough", 1), ("Seen", 3)])
    g.out(c, P.MP_EMISSIVE_COLOR, "Seen"); g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.5), P.MP_SPECULAR)
    look = g.done()
    mesh = fbx(os.path.join(ART, "FX", "SM_BloodLance.fbx"), "/Game/Magic", "SM_BloodLance")
    assign(mesh, {"M_BloodLance": look})
    EAL.save_loaded_asset(mesh)
    size = mesh.get_bounding_box()
    note("the lance runs from %.0f to %.0f cm" % (size.min.z, size.max.z))
    EAL.save_directory("/Game/FX"); EAL.save_directory("/Game/Magic")


def schools():
    """What the three schools without spells are drawn with: broken stone, the thread that lightning and starlight are made of, cracks and a figure of light on the ground."""
    def data(g, i):
        return g.to_pixel(g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=0.5))

    # Stone: solid, lit by the scene, pale where it has just broken and earth-dark in the hollows.
    g = Graph("/Game/FX/M_FxChip", usage=INSTANCED)
    rgb = g.to_pixel(g.node(unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=2))
    c = g.code(NOISE + "float3 p = Local * 0.09 + Seed * 37.0; float a = fn.b(p), b = fn.n(p * 5.0); float3 col = Tint * lerp(0.42, 1.55, a) * (0.75 + 0.5 * b); col = lerp(col, Tint * 2.3, smoothstep(0.60, 0.74, a) * 0.6); Rough = 0.78 + 0.2 * b; return col;", 3,
               [("Local", g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))), ("Seed", data(g, 1)), ("Tint", rgb)], [("Rough", 1)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.3), P.MP_SPECULAR)
    stone = g.done()
    mesh = fbx(os.path.join(ART, "FX", "SM_FxShard.fbx"), "/Game/FX", "SM_FxShard")
    assign(mesh, {"M_FxChip": stone})
    EAL.save_loaded_asset(mesh)
    size = mesh.get_bounding_box()
    note("a splinter is %.0f cm across" % (size.max.x - size.min.x))

    # A thread of light: a hard white heart with a glow round it. Power over 1.5 means starlight, which is gold, soft at the edge and steady; otherwise lightning.
    g = Graph("/Game/FX/M_FxArc", blend=unreal.BlendMode.BLEND_ADDITIVE, unlit=True, two_sided=True, usage=INSTANCED)
    c = g.code("""float gold = step(1.5, Power), power = Power - 2.0 * gold; float x = Uv.x * (Length + 2.0) - 1.0, y = Uv.y * 2.0 - 1.0; float t = saturate(x / max(Length, 0.001)); float h = max(lerp(WideA, WideB, t), 0.03); float d = length(float2(x - t * Length, y)) / h;
float heart = smoothstep(0.34, 0.16, d), glow = pow(saturate(1.0 - d), 2.2); float3 storm = float3(0.16, 0.30, 1.00) * glow * 5.0 + float3(0.80, 0.90, 1.00) * heart * 24.0; float3 light = float3(1.00, 0.56, 0.20) * glow * 3.2 + float3(1.00, 0.88, 0.66) * heart * 7.5; return lerp(storm, light, gold) * saturate(power);""", 3,
               [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("WideA", data(g, 2)), ("WideB", data(g, 3)), ("Length", data(g, 4)), ("Power", data(g, 5))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.done()

    def decal(name, code, glow):
        g = Graph("/Game/FX/" + name, blend=unreal.BlendMode.BLEND_TRANSLUCENT)
        g.m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        paint = g.node(unreal.MaterialExpressionDecalColor)
        c = g.code(NOISE + "float reach = State.r, dry = State.g, fade = Fade; float3 wp = World * 0.01; float2 u = Uv * 2.0 - 1.0; float r = length(u), an = atan2(u.y, u.x); float3 a = 0, e = 0; float alpha = 0;\n" + code + "\nOpacity = saturate(alpha * fade); Emit = e * fade; return a;", 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("State", paint, "RGB"), ("Fade", paint, "A"), ("World", g.node(unreal.MaterialExpressionWorldPosition))], [("Opacity", 1), ("Emit", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_OPACITY, "Opacity"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.93), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.12), P.MP_SPECULAR)
        if glow:
            g.out(c, P.MP_EMISSIVE_COLOR, "Emit")
        g.done()

    # Nine cracks that wander outwards, each with a side crack or two, closing to a hair at the end. Rubble and grit in the middle, dust round it.
    decal("M_MarkCrack", """
float seed = fn.h(floor(World.xyz * 0.004) + 3.0) * 6.0; float dark = 0, lip = 0; float2 sq = u + (float2(fn.n(float3(u * 7.0, 1)), fn.n(float3(u * 7.0, 5))) - 0.5) * 0.10 + (float2(fn.n(float3(u * 23.0, 2)), fn.n(float3(u * 23.0, 6))) - 0.5) * 0.045;
float broken = 1.0; float2 nearest = 0; float first = 9, second = 9; float2 cell = sq * lerp(3.1, 4.2, fn.h(float3(seed, 1, 1))) + seed * 11.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 at = floor(cell) + float2(x, y); float2 to = at + float2(fn.h(float3(at, 3)), fn.h(float3(at, 8))) - cell; float d = dot(to, to); if (d < first) { second = first; first = d; nearest = at; } else if (d < second) second = d; }
float edge_ = (sqrt(second) - sqrt(first)); float stays = fn.h(float3(nearest, 13)); float reach_ = reach * (0.42 + 0.50 * stays); float w = 0.115 * saturate(1.0 - r / max(reach_, 0.01)) + 0.012 * step(r, reach_); dark = smoothstep(w, w * 0.45, edge_) * step(r, reach_); lip = smoothstep(w + 0.10, w, edge_) * step(r, reach_ * 0.95) * (1.0 - dark);
float grain = fn.b(wp * 30.0), lump = fn.b(wp * 11.0); float pit = smoothstep(0.30, 0.05, r + (lump - 0.5) * 0.35) * reach; float dust = smoothstep(0.90, 0.10, r + (lump - 0.5) * 0.8) * reach * 0.38 * (0.5 + grain); float tilt = (stays - 0.5) * smoothstep(0.75, 0.1, r) * reach;
a = lerp(float3(0.115, 0.098, 0.078), float3(0.185, 0.165, 0.140), lip) * (1.0 + tilt * 0.9); a = lerp(a, float3(0.050, 0.042, 0.034) * (0.6 + 0.8 * grain), pit * 0.8); a = lerp(a, float3(0.0055, 0.0048, 0.0042), dark); alpha = max(max(dark * 0.92, lip * 0.42), max(pit * 0.65, max(dust, abs(tilt) * 0.55)));""", False)

    # A seven-pointed figure in two rings, thin as wire. It opens from the middle and holds, and goes out.
    decal("M_MarkLattice", """
float s = 0.78 * smoothstep(0.0, 1.0, reach); float2 q = u / max(s, 0.02); float R = length(q); float line_ = 0, w = 0.0042 / max(s, 0.25);
#define THREAD(D) line_ = max(line_, exp(-pow((D) / w, 2.0)) + 0.18 * exp(-abs(D) / (w * 5.0)))
THREAD(abs(R - 1.0)); THREAD(abs(R - 0.90) * 1.4); THREAD(abs(R - 0.445) * 1.3);
for (int i = 0; i < 7; i++) { float a0 = i * 0.897598, a1 = (i + 3) * 0.897598; float2 p0 = float2(cos(a0), sin(a0)), p1 = float2(cos(a1), sin(a1)), pa = q - p0, ba = p1 - p0; float hh = saturate(dot(pa, ba) / dot(ba, ba)); THREAD(length(pa - ba * hh) * (0.8 + 0.7 * fn.n(float3(hh * 5.0, i, 2)))); }
float shimmer = 0.75 + 0.5 * fn.n(wp * 6.0 + dry * 9.0); float bloom = exp(-R * R * 2.2) * 0.12; float3 gold = float3(1.0, 0.56, 0.18); e = (gold * line_ * 2.3 + float3(1.0, 0.86, 0.62) * pow(saturate(line_), 5.0) * 1.6) * shimmer + gold * bloom * 0.9; alpha = saturate(line_ * 0.7 + bloom * 0.5);  a = gold * 0.2;""", True)
    EAL.save_directory("/Game/FX")


def marks(shapes):
    """What blood and fire leave on the scenery. The decal's colour carries: how far it has spread, how dry it is, 16 x surface + shape, how solid it is."""
    lane_ = "/Game/World/Lane/Textures/T_L_"
    under = {}
    for key in ("mud", "litter", "cobble"):  # the same relief the ground is painted with, so blood knows where the joints are
        path = os.path.join(ART, "World", "Lane", "Textures", "T_L_%s_AOH.png" % key)
        under[key] = EAL.load_asset(lane_ + key + "_AOH") if EAL.does_asset_exist(lane_ + key + "_AOH") else texture(path, "/Game/World/Lane/Textures", "data")

    def decal(name, code, glow=False):
        g = Graph("/Game/FX/" + name, blend=unreal.BlendMode.BLEND_TRANSLUCENT)
        g.m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        paint = g.node(unreal.MaterialExpressionDecalColor)
        c = g.code(NOISE + """
float reach = State.r, dry = State.g, fade = Fade; int code = int(State.b + 0.5); int shape = code - (code / 16) * 16, kind = code / 16; float3 wp = World * 0.01; float2 w = float2(wp.x, -wp.y) * 0.25;
float3 a = 0; float alpha = 0, rough = 0.5, shine = 0.5; float3 e = 0;
""" + code + "\nOpacity = saturate(alpha * fade); Rough = rough; Shine = shine; Emit = e; return a;", 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("State", paint, "RGB"), ("Fade", paint, "A"), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Shapes", g.tex(shapes, "data"))] + [(k + "H", g.tex(under[k], "data")) for k in under],
                   [("Opacity", 1), ("Rough", 1), ("Shine", 1), ("Emit", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_OPACITY, "Opacity"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_SPECULAR, "Shine")
        if glow:
            g.out(c, P.MP_EMISSIVE_COLOR, "Emit")
        g.done()

    decal("M_MarkBlood", """
float2 q = Uv; q += (float2(fn.b(wp * 9.0), fn.b(wp * 9.0 + 5.0)) - 0.5) * 0.035;
if (kind == 3) { q.x += (fn.n(float3(wp.x * 2.0, wp.y * 2.0, wp.z * 60.0)) - 0.5) * 0.05; }
float3 t = Texture2DSample(Shapes, ShapesSampler, (float2(shape - (shape / 4) * 4, shape / 4) + clamp(q, 0.004, 0.996)) * 0.25).rgb; float here = smoothstep(1.0 - reach * 1.08, 1.06 - reach * 1.08, t.r) * smoothstep(0.0, 0.035, t.r); float thick = t.g * here;
float grain = fn.b(wp * 34.0);
float3 fresh = lerp(float3(0.082, 0.0056, 0.0044), float3(0.027, 0.0022, 0.0020), saturate(thick * 1.15)), old = float3(0.030, 0.0095, 0.0066);  // it mirrors next to nothing except where it stands deep: at dusk the whole sky is violet, and blood that shines is lilac
if (kind == 0) { float h = Texture2DSample(mudH, mudHSampler, w).g; float soak = smoothstep(0.02, 0.45, thick + (0.5 - h) * 0.5); alpha = here * soak * 0.90 * smoothstep(0.05, 0.30, t.g); fresh = lerp(fresh, old, 0.35) * 0.9; rough = lerp(0.42 + 0.2 * h, 0.92, saturate(dry * 1.2)); shine = lerp(0.10, 0.06, dry); }
else if (kind == 1) { float h = Texture2DSample(litterH, litterHSampler, w).g; float on = smoothstep(0.18, 0.50, h * 0.75 + thick * 0.55 - grain * 0.25); alpha = here * on * 0.88 * smoothstep(0.05, 0.30, t.g); rough = lerp(0.56, 0.85, dry); shine = lerp(0.10, 0.06, dry); }
else if (kind == 2) { bool wall = shape >= 12; float h = wall ? grain : Texture2DSample(cobbleH, cobbleHSampler, w).g; float joint = wall ? smoothstep(0.52, 0.38, grain) : smoothstep(0.52, 0.22, h); alpha = here * saturate(0.22 + thick * (1.25 + 0.6 * joint) + 0.25 * joint) * 0.97 * smoothstep(0.03, 0.20, t.g); fresh = lerp(fresh, float3(0.024, 0.0020, 0.0018), joint); float deep = smoothstep(0.55, 0.85, thick) * (1.0 - dry); rough = lerp(lerp(0.66 + 0.14 * grain, 0.33, deep), 0.80, dry); shine = lerp(lerp(0.06, 0.115, deep), 0.05, dry); }
else if (kind == 3) { float line_ = fn.n(float3(wp.x * 3.0, wp.y * 3.0, wp.z * 90.0)) * 0.6 + grain * 0.4; alpha = here * saturate(thick * 1.1 + (line_ - 0.45) * 0.6) * 0.86; fresh = lerp(fresh, old, 0.25); rough = lerp(0.50, 0.85, dry); shine = lerp(0.14, 0.07, dry); }
else { float swirl = fn.b(float3(wp.xy * 7.0 + (fn.b(wp * 3.0) - 0.5) * 3.0, dry * 3.0)); alpha = here * thick * 0.60 * smoothstep(0.25, 0.65, swirl) * (1.0 - 0.6 * saturate(reach - 0.4)); fresh = float3(0.070, 0.0090, 0.0060); rough = 0.10; shine = 0.5; }
a = lerp(fresh, old, saturate(dry)) * (1.0 - 0.45 * t.b * saturate(dry * 1.5)) * (0.8 + 0.4 * grain);""")
    decal("M_MarkScorch", """
float2 u = Uv * 2.0 - 1.0; float r = length(u); float n = fn.b(wp * 5.0), f = fn.b(wp * 21.0); float body = saturate(1.05 - r * 1.05 + (n - 0.5) * 1.3); float h = Texture2DSample(mudH, mudHSampler, w).g;
alpha = smoothstep(0.12, 0.75, body) * (0.55 + 0.45 * f) * 0.92; a = lerp(float3(0.040, 0.034, 0.030), float3(0.0075, 0.0068, 0.0065), smoothstep(0.25, 0.7, body)); a += float3(0.10, 0.095, 0.09) * smoothstep(0.66, 0.85, f) * smoothstep(0.2, 0.5, body) * saturate(dry * 6.0) * 0.5; rough = 0.95; shine = 0.12;
float cool = saturate(1.0 - dry * 7.0); float bed = smoothstep(0.52, 0.74, fn.b(wp * 44.0)) * smoothstep(0.40, 0.62, n) * smoothstep(0.30, 0.80, body + (0.5 - h) * 0.5); float vein = bed; e = lerp(float3(0.8, 0.05, 0.004), float3(1.0, 0.22, 0.02), bed) * vein * cool * cool * 2.4 * alpha * fade;""", glow=True)


def remains(src, to):
    """Torn flesh, fat and broken bone. Wet, and dark: it is seen by lantern light."""
    g = Graph(to + "/M_Flesh")
    c = g.code(NOISE + """
float3 p = Place * 0.16; float f = fn.b(p * float3(1, 1, 4)), m = fn.b(p * 3.1 + 7.0); float bone = saturate(Shade.g * 1.4 - 0.25 - smoothstep(0.50, 0.68, m) * 0.8), fat = saturate(Shade.b * 1.2 + (m - 0.62) * 2.0) * (1.0 - bone);
float3 a = lerp(float3(0.040, 0.0040, 0.0040), float3(0.155, 0.018, 0.014), f); a = lerp(a, float3(0.30, 0.19, 0.095), fat * 0.55); a = lerp(a, float3(0.42, 0.34, 0.235), bone); a = lerp(a, float3(0.020, 0.0025, 0.0025), smoothstep(0.62, 0.30, Shade.r)); 
Rough = lerp(0.20 + 0.25 * m, 0.55, bone); Ao = Shade.r; return a * (0.45 + 0.55 * Shade.r);""", 3, [("Place", g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))), ("Shade", g.node(unreal.MaterialExpressionVertexColor))], [("Rough", 1), ("Ao", 1)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao")
    flesh = g.done()
    for name in ["SM_Remains%d" % i for i in range(5)] + ["SM_Stump"]:
        mesh = fbx(os.path.join(src, name + ".fbx"), to + "/Gore", name)
        assign(mesh, {"M_Flesh": flesh})
        if name != "SM_Stump":
            unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.CAPSULE)
        EAL.save_loaded_asset(mesh)
        size = mesh.get_bounding_box()
        note("%s is %.1f cm across" % (name, size.max.x - size.min.x))


def sounds():
    src = os.path.join(ART, "Audio")
    done = []
    for file in sorted(os.listdir(src)):
        if file.endswith(".wav"):
            name = file[:-4]
            wave = run_import(os.path.join(src, file), "/Game/Audio", name, recipe="sound")
            done.append(name)
            if not receipts.is_new(wave):
                continue
            if name in ("menu", "wind", "greyhaven", "dusk", "rain_light", "rain_heavy", "drips", "gusts", "forge"):
                wave.set_editor_property("looping", True)
            EAL.save_loaded_asset(wave)
    note("sounds: " + ", ".join(done))


def cinematic():
    """What the film before the game is made of, as far as it is there: recordings, painted distance, pieces for the dark stage (Tools/Cinematic/README.md). It belongs to the owner and is not in the repository."""
    src, to = os.path.join(ART, "Cinematic"), "/Game/Cinematic"
    if not os.path.isdir(src):
        note("no film: %s is not there" % src)
        return
    files = sorted(os.listdir(src))
    for file in [f for f in files if f.endswith(".wav")]:
        wave = run_import(os.path.join(src, file), to, file[:-4], recipe="voice")
        if receipts.is_new(wave):
            EAL.save_loaded_asset(wave)
    for file in [f for f in files if f.startswith("T_Cine_Plate")]:
        plate = texture(os.path.join(src, file), to, "film", whole=True)
        if receipts.is_new(plate):
            plate.set_editor_property("srgb", True); plate.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS); plate.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); plate.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            EAL.save_loaded_asset(plate)
    for file in [f for f in files if f.startswith("SM_Cine") and f.endswith(".fbx")]:
        name = file[7:-4]
        t = {k: texture(os.path.join(src, "T_Cine%s_%s.png" % (name, k)), to, kind, whole=True) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
        g = Graph(to + "/M_Cine" + name)
        c = g.code(NOISE + """float3 a = Texture2DSample(Base, BaseSampler, Uv).rgb, orm = Texture2DSample(Orm, OrmSampler, Uv).rgb; float2 t = Texture2DSample(Relief, ReliefSampler, Uv).xy * 2.0 - 1.0; float3 p = World.xyz * 0.9; const float e = 0.25;
float grit = fn.b(p), gy = fn.b(p + float3(0, e, 0)), gz = fn.b(p + float3(0, 0, e)); float2 fine = float2(grit - gy, gz - grit) * 0.9; Bump = normalize(float3(t + fine, sqrt(saturate(1.0 - dot(t, t))) + 0.02)); Rough = saturate(orm.g + (grit - 0.5) * 0.2); Ao = orm.r; return a * (0.72 + 0.56 * grit);""", 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("Base", g.tex(t["BaseColor"])), ("Orm", g.tex(t["ORM"], "data")), ("Relief", g.tex(t["Normal"], "normal")), ("World", g.node(unreal.MaterialExpressionWorldPosition))], [("Bump", 3), ("Rough", 1), ("Ao", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.25), P.MP_SPECULAR)
        look = g.done()
        mesh = fbx(os.path.join(src, file), to, file[:-4])
        if assign(mesh, {"M_Cine" + name: look}) or receipts.is_new(mesh):
            EAL.save_loaded_asset(mesh)
    note("film: " + ", ".join(files))


def greyhaven():
    src, to = os.path.join(ART, "World", "Greyhaven"), "/Game/World/Greyhaven"
    tex = {}
    for file in sorted(os.listdir(os.path.join(src, "Textures"))):
        key = file[5:-4]
        kind = "normal" if key.endswith("_Normal") else "data" if key in ("Noise", "Mask") else "color"
        tex[key] = texture(os.path.join(src, "Textures", file), to + "/Textures", kind)
    clamp = unreal.TextureAddress.TA_CLAMP
    tex["Mask"].set_editor_property("address_x", clamp); tex["Mask"].set_editor_property("address_y", clamp)

    def surface(name, base, normal, scale, tint, rough, bump, spread=0.62, wet=0.25):
        g = Graph(to + "/M_GH_" + name, two_sided=False)
        c = g.code("""
float2 w = Uv * %f; float3 t = Texture2DSample(Base, BaseSampler, w).rgb; float3 big = Texture2DSample(Noise, NoiseSampler, World.xy * 0.00043 + World.z * 0.0005).rgb; float3 fine = Texture2DSample(Noise, NoiseSampler, Uv * 0.23 + World.z * 0.0007).rgb;
float3 a = t * %f * float3(%f, %f, %f) * (0.70 + 0.62 * big.g) * (0.62 + 0.80 * fine.r); float grime = smoothstep(0.40, 0.75, fine.g * 0.7 + big.r * 0.4); a = lerp(a, a * float3(0.36, 0.31, 0.27), grime * 0.7);
a = lerp(dot(a, float3(0.3, 0.55, 0.15)), a, %f); a *= 0.35 + 0.95 * Shade.r; float damp = saturate(grime * 0.7 + smoothstep(180.0, 0.0, World.z) * 0.35) * %f;
a *= 1.0 - 0.45 * damp; Rough = saturate(%f + (0.5 - t.g) * 0.25 - damp * 0.45); Ao = saturate(Shade.r * 1.25);
float3 n = Texture2DSample(Relief, ReliefSampler, w).xyz; n = float3(n.xy * 2.0 - 1.0, 0); n.xy *= %f; n.z = sqrt(saturate(1.0 - dot(n.xy, n.xy))) + 0.15; Bump = normalize(n); return a;""" % (scale, 1.9, *tint, spread, wet, rough, bump), 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Base", g.tex(tex[base])), ("Relief", g.tex(tex[normal], "normal")), ("Noise", g.tex(tex["Noise"], "data"))],
                   [("Rough", 1), ("Ao", 1), ("Bump", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(c, P.MP_NORMAL, "Bump")
        cutaway(g)
        return g.done()

    mats = {"M_GH_Wall": surface("Wall", "Rock_BaseColor", "Rock_Normal", .50, (.40, .38, .37), .82, 1.35), "M_GH_Wood": surface("Wood", "Wood_BaseColor", "Wood_Normal", .55, (.42, .37, .34), .80, 1.2, .5),
            "M_GH_Plaster": surface("Plaster", "Plaster_BaseColor", "Plaster_Normal", .42, (.44, .41, .37), .90, .8, .5), "M_GH_Thatch": surface("Thatch", "Thatch_BaseColor", "Thatch_Normal", .70, (.95, .86, .72), .95, 1.3, .6, .1),
            "M_GH_Metal": surface("Metal", "Rock_BaseColor", "Rock_Normal", 1.3, (.11, .095, .09), .48, .7, .5), "M_GH_Cloth": surface("Cloth", "Wood_BaseColor", "Cloth_Normal", 1.6, (.10, .045, .04), .95, .8, .8), "M_GH_Bark": surface("Bark", "Bark_BaseColor", "Bark_Normal", .70, (.44, .41, .39), .88, 1.5, .5)}

    g = Graph(to + "/M_GH_Ground")
    g.m.set_editor_property("tangent_space_normal", False)
    c = g.code("""
float2 p = World.xy * 0.01; float3 k = Texture2DSample(Mask, MaskSampler, (p - float2(-40, -32)) / float2(80, 64)).rgb; float3 big = Texture2DSample(Noise, NoiseSampler, p * 0.031).rgb, mid = Texture2DSample(Noise, NoiseSampler, p * 0.17).rgb;
float3 g1 = Texture2DSample(Grass, GrassSampler, p * 0.36).rgb, g2 = Texture2DSample(Moss, MossSampler, p * 0.21 + 0.3).rgb, m1 = Texture2DSample(Dirt, DirtSampler, p * 0.42).rgb; g1 *= 0.45 + 1.7 * Texture2DSample(Grass, GrassSampler, p.yx * 0.113 + 0.4).g; g1 = lerp(dot(g1, float3(0.3, 0.55, 0.15)), g1, 0.5);
float3 gr = lerp(g1, g2 * 0.8, smoothstep(0.35, 0.65, big.g * 0.6 + mid.r * 0.4)) * float3(0.72, 0.72, 0.62) * (0.5 + 0.8 * big.b); float hm = m1.g + mid.g * 0.25, hg = g1.g * 0.8 + mid.b * 0.25; float w = saturate((k.r * 1.5 - 0.30 + (hm - hg) * 0.55) * 2.2);
float3 mud = m1 * float3(0.62, 0.57, 0.53) * (0.55 + 0.75 * big.r); mud *= 1.0 - 0.42 * k.r * (1.0 - smoothstep(0.42, 0.58, mid.r)); float3 a = lerp(gr, mud, w); a = lerp(a, mud * 0.8, k.g * (1.0 - k.r) * 0.8);
float pud = smoothstep(0.46, 0.66, k.b * 1.10 - m1.g * 0.70 + (mid.g - 0.5) * 0.85 + (Texture2DSample(Noise, NoiseSampler, p * 0.55).b - 0.5) * 0.35 + 0.10 * k.r) * w; float damp = w * (0.55 + 0.45 * k.b);
float3 n = lerp(Texture2DSample(GrassN, GrassNSampler, p * 0.36).xyz, Texture2DSample(DirtN, DirtNSampler, p * 0.42).xyz, w); n.xy = (n.xy * 2.0 - 1.0) * lerp(1.7, 2.1, w) * (1.0 - 0.97 * pud);
float3 gn = normalize(lerp(Up, float3(0, 0, 1), pud)); Bump = normalize(gn + float3(n.x, n.y, 0) * 0.8 + pud * float3(sin(p.x * 9.0 + T * 1.4), cos(p.y * 11.0 + T * 1.1), 0) * 0.010);
a *= (0.35 + 0.95 * Shade.r) * (1.0 - 0.40 * damp); a = lerp(a, a * 0.22, pud * 0.9); Rough = lerp(0.95, 0.06, max(pud, damp * 0.50)); Ao = saturate(Shade.r * 1.25); return a;""", 3,
               [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("T", g.node(unreal.MaterialExpressionTime)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Mask", g.tex(tex["Mask"], "data")), ("Noise", g.tex(tex["Noise"], "data")), ("Grass", g.tex(tex["Grass_BaseColor"])), ("Moss", g.tex(tex["Moss_BaseColor"])), ("Dirt", g.tex(tex["Dirt_BaseColor"])), ("GrassN", g.tex(tex["Grass_Normal"], "normal")), ("DirtN", g.tex(tex["Dirt_Normal"], "normal"))],
               [("Rough", 1), ("Ao", 1), ("Bump", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(c, P.MP_NORMAL, "Bump")
    mats["M_GH_Ground"] = g.done()

    g = Graph(to + "/M_GH_Glass", unlit=True, two_sided=True)
    g.out(g.code("float a = Texture2DSample(Noise, NoiseSampler, World.xz * 0.0035 + World.y * 0.003 + float2(0, T * 0.02)).r; float b = Texture2DSample(Noise, NoiseSampler, World.xz * 0.016).g; return float3(2.6, 0.62, 0.10) * (0.35 + 1.2 * a) * (0.5 + 0.7 * b) * (0.9 + 0.1 * sin(T * 7.0 + World.x * 0.02));", 3,
                 [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Noise", g.tex(tex["Noise"], "data"))]), P.MP_EMISSIVE_COLOR)
    mats["M_GH_Glass"] = g.done()

    for name, picture, sway, tint in (("Tuft", "Tufts", 13.0, "float3(0.62, 0.60, 0.50) * (0.45 + 0.75 * saturate(1.0 - Uv2.y))"), ("Leaf", "Branch", 5.0, "lerp(float3(0.55, 0.52, 0.44), float3(0.95, 0.36, 0.18), Shade.r * 0.6)")):
        g = Graph(to + "/M_GH_" + name, blend=unreal.BlendMode.BLEND_MASKED, two_sided=True)
        g.m.set_editor_property("opacity_mask_clip_value", 0.38)
        uv, shade, world, time_ = g.node(unreal.MaterialExpressionTextureCoordinate), g.node(unreal.MaterialExpressionVertexColor), g.node(unreal.MaterialExpressionWorldPosition), g.node(unreal.MaterialExpressionTime)
        c = g.code("float4 t = Texture2DSample(Pic, PicSampler, Uv); float2 Uv2 = frac(Uv * %s); Cut = t.a; return lerp(dot(t.rgb, float3(0.3, 0.55, 0.15)), t.rgb, 0.65) * %s * (0.75 + 0.45 * Shade.g);" % ("2.0" if name == "Tuft" else "1.0", tint), 3, [("Uv", uv), ("Shade", shade), ("Pic", g.tex(tex[picture]))], [("Cut", 1)])
        g.out(c, P.MP_BASE_COLOR); cutaway(g, c, "Cut", 0.38)
        g.out(g.node(unreal.MaterialExpressionConstant, r=0.95), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.1), P.MP_SPECULAR)
        up = "saturate(1.0 - frac(Uv.y * 2.0 - 0.0001))" if name == "Tuft" else "1.0"
        g.out(g.code("float k = %s; k *= k; float s = sin(T * 1.7 + World.x * 0.007 + World.y * 0.005) * 0.5 + sin(T * 0.6 + World.x * 0.0021) * 0.8 + 0.35; return float3(s, s * 0.35, -abs(s) * 0.15) * k * %f;" % (up, sway), 3, [("Uv", uv), ("World", world), ("T", time_)]), P.MP_WORLD_POSITION_OFFSET)
        mats["M_GH_" + name] = g.done()

    g = Graph(to + "/M_GH_Sky", unlit=True, two_sided=True)
    g.m.set_editor_property("is_sky", True)
    g.out(g.code("""float3 d = normalize(-Look); float2 uv = float2(atan2(d.y, d.x) / 6.2831853 + 0.63, acos(clamp(max(d.z, 0.012), -1.0, 1.0)) / 3.14159265); float3 s = Texture2DSampleLevel(Sky, SkySampler, uv, 0).rgb;
s = lerp(dot(s, float3(0.3, 0.55, 0.15)), s, 0.55) * float3(1.0, 0.86, 0.84); float n = Texture2DSampleLevel(Noise, NoiseSampler, d.xy / (d.z + 0.25) * 0.22 + T * 0.0012, 0).g; return s * (0.45 + 0.75 * n) * 0.95;""", 3,
                 [("Look", g.node(unreal.MaterialExpressionCameraVectorWS)), ("Sky", g.tex(tex["SkyDusk"])), ("Noise", g.tex(tex["Noise"], "data")), ("T", g.node(unreal.MaterialExpressionTime))]), P.MP_EMISSIVE_COLOR)
    sky = g.done()

    layout = json.load(open(os.path.join(src, "layout.json")))
    meshes = []
    for name in layout["meshes"]:
        mesh = fbx(os.path.join(src, name + ".fbx"), to + "/Pieces", name)
        assign(mesh, mats)
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(mesh)
        meshes.append(mesh)
    note("%d village pieces" % len(meshes))
    EAL.save_directory(to)
    build_map(layout, meshes, sky)


def build_map(layout, meshes, sky):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    path = "/Game/Maps/Greyhaven"
    if EAL.does_asset_exist(path):
        levels.load_level(path)
        for actor in actors.get_all_level_actors():
            actors.destroy_actor(actor)
    else:
        levels.new_level(path)
    V, R = unreal.Vector, unreal.Rotator

    def put(kind, at=(0, 0, 0), turn=(0, 0, 0), label=None, folder=None):
        actor = actors.spawn_actor_from_class(kind, V(*at), R(roll=turn[0], pitch=turn[1], yaw=turn[2]))
        if label:
            actor.set_actor_label(label)
        if folder:
            actor.set_folder_path(folder)
        return actor

    def model(mesh, at=(0, 0, 0), size=(1, 1, 1), label=None, folder="Village", solid=True, shadow=True):
        actor = put(unreal.StaticMeshActor, at, label=label or mesh.get_name(), folder=folder)
        part = actor.static_mesh_component
        part.set_mobility(unreal.ComponentMobility.STATIC)
        part.set_static_mesh(mesh)
        actor.set_actor_scale3d(V(*size))
        part.set_collision_profile_name("BlockAll" if solid else "NoCollision")
        part.set_cast_shadow(shadow)
        return actor

    for mesh in meshes:
        card = "Tuft" in mesh.get_name() or "Leaf" in mesh.get_name()
        model(mesh, solid=not card, shadow=not card)

    def light(kind, at, turn, label, **props):
        actor = put(kind, at, turn, label, "Light")
        part = actor.get_component_by_class(unreal.LightComponentBase)
        part.set_mobility(unreal.ComponentMobility.MOVABLE)
        for key, value in props.items():
            part.set_editor_property(key, value)
        return part

    def colour(r, g, b):
        return unreal.LinearColor(r, g, b, 1).to_rgbe() if False else unreal.Color(int(b * 255), int(g * 255), int(r * 255), 255)

    light(unreal.DirectionalLight, (0, 0, 3000), (0, -11, 152), "Last sun", intensity=12.0, light_color=colour(1.0, 0.56, 0.36), dynamic_shadow_distance_movable_light=6500.0, dynamic_shadow_cascades=3, light_source_angle=1.2)
    dome = model(EAL.load_asset("/Engine/BasicShapes/Sphere"), size=(900, 900, 900), label="Sky", folder="Light", solid=False, shadow=False)
    dome.static_mesh_component.set_material(0, sky)
    light(unreal.SkyLight, (0, 0, 800), (0, 0, 0), "Sky light", intensity=4.5, real_time_capture=False, sky_distance_threshold=15000.0, light_color=colour(0.80, 0.82, 1.0), lower_hemisphere_is_black=False)
    fog = put(unreal.ExponentialHeightFog, (0, 0, -60), label="Cold fog", folder="Light").get_component_by_class(unreal.ExponentialHeightFogComponent)
    for key, value in dict(fog_density=0.05, fog_height_falloff=0.11, start_distance=250.0, fog_max_opacity=0.94, fog_inscattering_luminance=unreal.LinearColor(0.14, 0.13, 0.17, 1), directional_inscattering_luminance=unreal.LinearColor(0.50, 0.17, 0.07, 1), directional_inscattering_exponent=7.0).items():
        try:
            fog.set_editor_property(key, value)
        except Exception as error:
            note("fog: %s" % error)
    units = unreal.LightUnits.CANDELAS
    for i, (x, y, z, size, kind) in enumerate(layout["lights"]):
        if kind == "g":
            light(unreal.PointLight, (x, y, z), (0, 0, 0), "Window %02d" % i, intensity_units=units, intensity=5.0 * size, light_color=colour(1.0, 0.42, 0.14), attenuation_radius=520.0, cast_shadows=False, source_radius=12.0)
    for i, (x, y, z) in enumerate(layout["lamps"]):
        light(unreal.PointLight, (x, y, z), (0, 0, 0), "Lamp %02d" % i, intensity_units=units, intensity=15.0, light_color=colour(1.0, 0.45, 0.16), attenuation_radius=850.0, cast_shadows=i in (0, 1), source_radius=6.0)

    volume = put(unreal.PostProcessVolume, label="Look", folder="Light")
    volume.set_editor_property("unbound", True)
    look = volume.get_editor_property("settings")
    for key, value in dict(auto_exposure_min_brightness=0.05, auto_exposure_max_brightness=1.6, auto_exposure_bias=0.9, bloom_intensity=0.75, vignette_intensity=0.55, film_grain_intensity=0.18, ambient_occlusion_intensity=0.75, ambient_occlusion_radius=90.0,
                           color_saturation=unreal.Vector4(0.86, 0.86, 0.90, 1.0), color_contrast=unreal.Vector4(1.10, 1.10, 1.10, 1.0), motion_blur_amount=0.0).items():
        try:
            look.set_editor_property("override_" + key, True)
            look.set_editor_property(key, value)
        except Exception as error:
            note("look: %s" % error)
    volume.set_editor_property("settings", look)

    x0, y0, x1, y1 = layout["bounds"]
    cube = EAL.load_asset("/Engine/BasicShapes/Cube")
    for at, size in (((x0, 0, 300), (.5, 60, 12)), ((x1, 0, 300), (.5, 60, 12)), ((0, y0, 300), (70, .5, 12)), ((0, y1, 300), (70, .5, 12))):
        model(cube, at, size, "Edge of the village", "Edges", True, False).set_actor_hidden_in_game(True)

    x, y, z = layout["start"]
    put(unreal.PlayerStart, (x + 120, y, z + 110), (0, 0, -8), "Start here")
    enemy = unreal.load_class(None, "/Script/AshesOfEternity.AOEEnemy")
    for i, (hx, hy, hz) in enumerate(layout["husks"] if HUSKS_READY else []):
        put(enemy, (hx, hy, hz + 95), (0, 0, 40 * i), "Husk %d" % i, "Husks")
    mood = put(unreal.load_class(None, "/Script/AshesOfEternity.AOELevelMood"), label="Mood")
    mood.set_editor_property("music", "greyhaven")
    mood.set_editor_property("ambience", "wind")
    mood.set_editor_property("opens_on_title", False)  # straight into the village while we are testing
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Script/AshesOfEternity.AOEGameMode"))
    if not levels.save_current_level():
        raise RuntimeError("the map could not be saved")
    note("map saved with %d things in it" % len(actors.get_all_level_actors()))


def weather():
    """Falling rain: three clear sheets between the eye and the ground, the streaks placed by the world and not by the sheet."""
    view_parameters()
    g = Graph("/Game/World/M_Rain", blend=unreal.BlendMode.BLEND_TRANSLUCENT, unlit=True, two_sided=True)
    try:
        g.m.set_editor_property("enable_responsive_aa", True)
    except Exception as error:
        note("rain may smear: %s" % error)
    c = g.code("""
float3 v = View.ViewForward; float3 f = Fall - v * dot(Fall, v); float pace = length(f); f /= max(pace, 1.0); float3 r = cross(v, f); float a = 0;
for (int k = 0; k < 3; ++k) {
  float w = (9.0 + 5.0 * k) * Scale, l = (74.0 + 46.0 * k) * Scale; float x = dot(World, r) / w + Seed + k * 17.3; float c0 = floor(x); float r1 = frac(sin(c0 * 12.9898 + Seed + k * 3.1) * 43758.5453);
  float y = (dot(World, f) - T * pace * Speed * (0.85 + 0.3 * r1)) / l + r1 * 31.0; float c1 = floor(y); float r2 = frac(sin(c0 * 78.233 + c1 * 37.719 + Seed) * 43758.5453); float on_ = step(r2, Rain * Much * (0.42 - 0.08 * k));
  float across = abs(frac(x) - 0.5 - (r2 * 7.0 - floor(r2 * 7.0) - 0.5) * 0.7) * w; float along = frac(y); a += on_ * smoothstep(0.62 * Scale + 0.22, 0.0, across) * smoothstep(0.0, 0.55, along) * smoothstep(1.0, 0.86, along) * (0.55 + 0.45 * r1); }
Seen = saturate(a) * 0.30 * (0.55 + 0.45 * Rain); return float3(0.30, 0.36, 0.45) * Light;""", 3,
               [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Fall", g.node(unreal.MaterialExpressionVectorParameter, parameter_name="Fall", default_value=unreal.LinearColor(27, -20, -820, 0))),
                ("Rain", g.number("Rain", 0.0)), ("Scale", g.number("Scale", 1.0)), ("Much", g.number("Much", 1.0)), ("Speed", g.number("Speed", 1.0)), ("Seed", g.number("Seed", 1.0)), ("Light", g.number("Light", 0.8))], [("Seen", 1)])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.out(c, P.MP_OPACITY, "Seen")
    g.done()
    note("rain is ready")


def add_more(layout, more):
    """What people have put along the lane (Tools/Art/lane_more.py). It stays inside the lane that was there."""
    layout["meshes"] += ["SM_L_More"] + (["SM_L_Inside"] if "inside" in more else []); layout["lights"] += more.get("inside", []); layout["kit"].append("SM_L_Bucket")
    for (x, y, *_), (nx, ny, nz) in more["trees"]:  # a tree and the solid post that stands for its trunk move together
        for name, places in layout["scatter"].items():
            if "Tree" in name:
                for p in places:
                    if abs(p[0] - x) < 2 and abs(p[1] - y) < 2:
                        p[0], p[1], p[2] = nx, ny, nz
        for s in layout["solid"]:
            if abs(s[0] - x) < 2 and abs(s[1] - y) < 2:
                s[0], s[1], s[2] = nx, ny, nz + 160
    clear = [(s[0], s[1], s[3] / 2 + 12, s[4] / 2 + 12) for s in more["solid"]]
    x, y, _ = more["spots"]["smith"]
    clear += [(x, y + 40, 190, 130)]  # nothing grows on a smithy's floor
    trod = [(x, y, 200, 85) for x, y, _ in (more["spots"]["counter"],)] + [(more["spots"]["anvil"][0], more["spots"]["anvil"][1] - 10, 190, 105), (more["spots"]["well"][0], more["spots"]["well"][1] + 20, 150, 95), (more["spots"]["board"][0], more["spots"]["board"][1] + 40, 110, 60), (more["spots"]["rest"][0], more["spots"]["rest"][1], 120, 60)]
    for name, places in layout["scatter"].items():  # nothing tall grows where people stand all day
        if any(k in name for k in ("Grass", "Fern", "Herb", "Bramble")):
            places = layout["scatter"][name] = [p for p in places if not any(((p[0] - a) / w) ** 2 + ((p[1] - b) / d) ** 2 < 0.75 + 0.35 * ((p[0] * 7.3 + p[1] * 3.1) % 1) for a, b, w, d in trod)]
        if "Tree" not in name:
            layout["scatter"][name] = [p for p in places if not any(abs(p[0] - a) < w and abs(p[1] - b) < d for a, b, w, d in clear)]
    layout["solid"] += more["solid"]; layout["lights"] += more["lights"]
    layout["eaves"], layout["spots"], layout["forge_smoke"] = more["eaves"], more["spots"], more["smoke"]


def add_village(layout, village):
    """Packet 017 (Tools/Art/village.py): the cottage moves aside, the tavern and five homes stand round a cobbled square. Runs after add_more."""
    dx, dy, dz = village["moved"]
    old = layout["solid"][0]  # the cottage was always the first solid
    ox, oy = old[0], old[1]
    layout["at"] = {"SM_L_Cottage": [dx, dy, dz], "SM_L_Inside": [dx, dy, dz]}
    old[0], old[1], old[2] = old[0] + dx, old[1] + dy, old[2] + dz
    for lamp in layout["lights"]:  # its window, its lantern, its hearth and candle
        if abs(lamp[0] - ox) < 400 and abs(lamp[1] - oy) < 330:
            lamp[0], lamp[1], lamp[2] = lamp[0] + dx, lamp[1] + dy, lamp[2] + dz
            lamp.append("home")
        elif lamp[3] in ("forge", "iron"):
            lamp.append("home")
    x, y, z = layout["smoke"]
    layout["smoke"] = [x + dx, y + dy, z + dz]; layout["cottage_eave"] = [930 + dx, 356 + dy, 250 + dz]; layout["smokes"] = village["smoke"]

    def within(px, py, x, y, w, d, yaw):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); u, v = px - x, py - y
        return abs(u * c + v * s) < w and abs(v * c - u * s) < d

    def paved(px, py, spare):
        for ring in village["paved"]:
            into = False
            for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
                if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax:
                    into = not into
            if into and (px * 7.31 + py * 3.17) % 1 > spare:
                return True
        return False

    gone = 0
    for name, places in layout["scatter"].items():
        spare = 2.0 if any(k in name for k in ("Leaf", "Tree", "Twigs", "StoneA", "StoneB")) else 0.10 if name == "SM_L_GrassC" else 0.02  # leaves blow onto stone; hardly a blade grows on it
        wide = 60 if "Tree" in name else 0
        kept = [p for p in places if not any(within(p[0], p[1], x, y, w + wide, d + wide, yaw) for x, y, w, d, yaw in village["feet"]) and not paved(p[0], p[1], spare)]
        if "Tree" in name:
            lost = [p for p in places if p not in kept]; gone += len(lost)
            layout["solid"] = [s for s in layout["solid"] if not (s[5] == 340 and any(abs(s[0] - p[0]) < 2 and abs(s[1] - p[1]) < 2 for p in lost))]
        layout["scatter"][name] = kept
    layout["meshes"] += village["meshes"]; layout["solid"] += village["solid"]; layout["lights"] += [lamp + ["home"] for lamp in village["lights"]]
    layout["states"] = village.get("states", {}); layout["meshes"] += [state["mesh"] for state in layout["states"].values()]
    layout.setdefault("spots", {}).update(village["spots"]); layout.setdefault("eaves", []).extend(village["eaves"]); layout["film"] = village["film"]
    if "surface" in village:
        layout["surface"] = village["surface"]
    layout["trees_out"] = gone


def indoors(mats, to):
    """The same materials under a roof: the rain does not reach them."""
    dry = {}
    for name, parent in mats.items():
        if "Weather" not in [str(n) for n in MEL.get_scalar_parameter_names(parent)]:
            continue
        path = "%s/Indoors/MI_%s_Dry" % (to, name[2:])
        one = EAL.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(path.rsplit("/", 1)[1], to + "/Indoors", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(one, parent)
        MEL.set_material_instance_scalar_parameter_value(one, "Weather", 0.0)
        EAL.save_loaded_asset(one)
        dry[name] = one
    return dry


def lane():
    """The rebuilt first lane, made for the isometric camera. See Docs/Camera.md. The old village map stays."""
    src, to = os.path.join(ART, "World", "Lane"), "/Game/World/Lane"
    tex = {}
    for file in sorted(os.listdir(os.path.join(src, "Textures"))):
        key = file[4:-4]
        tex[key] = texture(os.path.join(src, "Textures", file), to + "/Textures", "normal" if key.endswith("_Normal") else "data" if key.endswith("_AOH") or key == "Noise" else "color")

    def tint(rgb):
        return "float3(%f, %f, %f)" % tuple(rgb)

    def surface(name, picture, su, sv, lo, hi, rough, green=1.0, bump=1.1, usage=(), cut=True, moss=(.050, .050, .022)):
        g = Graph(to + "/M_L_" + name, usage=usage)
        vc = g.node(unreal.MaterialExpressionVertexColor)
        c = g.code("""
float2 w = Uv * float2(%f, %f); float3 t = Texture2DSample(Base, BaseSampler, w).rgb; float3 a = t * lerp(%s, %s, Shade.g); float3 n = Texture2DSample(Relief, ReliefSampler, w).xyz * 2.0 - 1.0; n = float3(n.x, n.y * %f, 0) * %f;
float m = saturate((Shade.b * 1.45 - 0.66 + (0.45 - dot(t, 0.33)) * 0.8) * 2.0) * step(0.02, Shade.b); a = lerp(a, %s * (0.7 + 1.2 * t.g), m * 0.9); float shadow_ = pow(saturate(Shade.r), %f); a *= shadow_;
float open_ = saturate(Up.z * 0.75 + 0.42) * saturate(Shade.r * 1.6 - 0.25); float soak_ = saturate(Wet) * open_ * %f; float run_ = saturate(Wet) * open_ * %f; a *= lerp(1.0, 0.50, soak_); n *= lerp(1.0, 0.65, run_);
n.z = sqrt(saturate(1.0 - dot(n.xy, n.xy))) + 0.1; Bump = normalize(n); Rough = lerp(saturate(%f + 0.1 * m - (t.g - 0.35) * 0.15), 0.30 + 0.25 * t.g, run_ * (1.0 - 0.6 * m)); Ao = saturate(shadow_ * 1.1); return a;""" % (su, sv, tint(lo), tint(hi), green, bump, tint(moss), 0.42 if name == "Shake" else 0.75, *dict(Stone=(.62, .85), Timber=(.95, .45), Shake=(1.0, .60), Plaster=(.70, .10), Slate=(.55, 1.0), Bark=(.85, .40)).get(name, (.8, .4)), rough), 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("Shade", vc), ("Wet", outdoors(g)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("Base", g.tex(tex[picture + "_BaseColor"])), ("Relief", g.tex(tex[picture + "_Normal"], "normal"))], [("Bump", 3), ("Rough", 1), ("Ao", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao")
        g.out(g.node(unreal.MaterialExpressionConstant, r=0.35), P.MP_SPECULAR)
        if cut:
            cutaway(g, always=name == "Bark")
        return g.done()

    many = INSTANCED
    mats = {"M_L_Stone": surface("Stone", "Stone", .52, .52, (.42, .40, .37), (1.0, .95, .86), .86, -1.0, usage=many), "M_L_Timber": surface("Timber", "Timber", .8, .4, (.34, .25, .18), (.75, .62, .50), .82, -1.0),
            "M_L_Shake": surface("Shake", "Timber", 1.1, .55, (.95, .84, .76), (2.3, 2.15, 1.98), .84, -1.0), "M_L_Plaster": surface("Plaster", "Stone", .45, .45, (1.5, 1.32, 1.05), (1.7, 1.52, 1.25), .92, -1.0),
            "M_L_Bark": surface("Bark", "Bark", 1.0, .5, (.6, .55, .5), (1.0, .95, .9), .92, usage=many),
            "M_L_Board": surface("Board", "Board", 1.0, 1.0, (.42, .37, .32), (1.02, .93, .80), .80, -1.0, .85), "M_L_EndGrain": surface("EndGrain", "EndGrain", 1.0, 1.0, (.55, .50, .44), (1.05, .96, .84), .88, -1.0, .8),
            "M_L_Slate": surface("Slate", "Stone", 1.0, 1.0, (.165, .175, .195), (.47, .49, .53), .64, -1.0, .8, moss=(.050, .058, .022))}
    for name, dark, pale, smooth_, dull, metal in (("Iron", (.020, .018, .017), (.070, .048, .034), .46, .82, .55), ("Steel", (.055, .052, .050), (.20, .19, .18), .28, .60, .90), ("Willow", (.055, .036, .019), (.235, .160, .085), .72, .88, 0.0)):  # forged and handled: scale, rust and wear, never one flat colour
        g = Graph(to + "/M_L_" + name)
        c = g.code("float3 p = World * %f; float n = Texture2DSample(Noise, NoiseSampler, p.xy + p.z * 0.37).r * 0.6 + Texture2DSample(Noise, NoiseSampler, p.xz * 3.7 + p.y).g * 0.4; float t = saturate((n - 0.36) * 3.4); float wet_ = saturate(Wet) * saturate(Up.z) * saturate(Shade.r * 1.6 - 0.4); Rough = lerp(lerp(%f, %f, n), 0.22, wet_ * 0.8); return lerp(%s, %s, t) * lerp(0.72, 1.25, Shade.g) * saturate(Shade.r) * lerp(1.0, 0.6, wet_);" % (.10 if name == "Willow" else .045, smooth_, dull, tint(dark), tint(pale)), 3,
                   [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Wet", outdoors(g)), ("Noise", g.tex(tex["Noise"], "data"))], [("Rough", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(g.node(unreal.MaterialExpressionConstant, r=metal), P.MP_METALLIC)
        mats["M_L_" + name] = g.done()
    for name, rgb, rough, metal in (("Wax", (.6, .5, .35), .5, 0),):
        g = Graph(to + "/M_L_" + name)
        g.out(g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*rgb, 1)), P.MP_BASE_COLOR); g.out(g.node(unreal.MaterialExpressionConstant, r=rough), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=metal), P.MP_METALLIC)
        mats["M_L_" + name] = g.done()
    for name, rgb, rough in (("Clay", (.20, .095, .055), .8), ("Apple", (.13, .022, .016), .42), ("Bread", (.26, .145, .065), .9), ("Leather", (.060, .034, .021), .7), ("Soot", (.012, .011, .011), .95), ("Straw", (.22, .155, .062), .9), ("Cloth", (.055, .012, .012), .95)):  # small goods: one colour, broken up by the world's grain and the shade in the corners
        g = Graph(to + "/M_L_" + name, two_sided=name == "Cloth")
        c = g.code("float3 p = World * 0.05; float n = Texture2DSample(Noise, NoiseSampler, p.xy + p.z * 0.37).r * 0.6 + Texture2DSample(Noise, NoiseSampler, p.xz * 4.3 + p.y).g * 0.4; float wet_ = saturate(Wet) * saturate(Up.z) * saturate(Shade.r * 1.6 - 0.4); Rough = lerp(%f + (n - 0.5) * 0.2, 0.3, wet_); return float3(%f, %f, %f) * (0.45 + 1.1 * n) * (0.75 + 0.5 * Shade.g) * saturate(Shade.r) * lerp(1.0, 0.55, wet_);" % (rough, *rgb), 3,
                   [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Wet", outdoors(g)), ("Noise", g.tex(tex["Noise"], "data"))], [("Rough", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough")
        mats["M_L_" + name] = g.done()
    for cloth, dye in (("Canvas", "(0.72 + 0.5 * Shade.g)"), ("Red", "lerp(float3(0.20, 0.050, 0.040), float3(0.62, 0.105, 0.075), Shade.g)")) if "Canvas_BaseColor" in tex else ():  # sacking on a frame: it lifts and slaps in the wind, and darkens in the rain
        g = Graph(to + "/M_L_" + cloth)
        world, vc = g.node(unreal.MaterialExpressionWorldPosition), g.node(unreal.MaterialExpressionVertexColor)
        c = g.code("float3 t = Texture2DSample(Base, BaseSampler, Uv).rgb; float3 n = Texture2DSample(Relief, ReliefSampler, Uv).xyz * 2.0 - 1.0; float wet_ = saturate(Wet) * saturate(Up.z * 2.0 + 0.3); float3 a = t * DYE * SHADE * lerp(1.0, 0.42, wet_); Rough = lerp(0.95, 0.55, wet_); n = float3(n.x, -n.y, 0) * 0.9; n.z = 1; Bump = normalize(n); return a;".replace("DYE", dye).replace("SHADE", "lerp(0.55, 1.0, saturate(Shade.r * 5.0))" if cloth == "Red" else "saturate(Shade.r)"), 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("Shade", vc), ("Wet", outdoors(g)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("Base", g.tex(tex["Canvas_BaseColor"])), ("Relief", g.tex(tex["Canvas_Normal"], "normal"))], [("Bump", 3), ("Rough", 1)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_ROUGHNESS, "Rough")
        g.out(g.code("float f = min(Wind.z, 4.0), B = Wind.w; float s = sin(B * 2.1 + World.x * 0.021) * 0.6 + sin(B * 3.7 - World.y * 0.034 + World.x * 0.011) * 0.4 + sin(T * 13.0 + World.x * 0.09) * 0.12 * f; float2 way = Wind.xy / max(length(Wind.xy), 0.01); return float3(way * s * 1.1, s * 1.6 + 0.8) * f * Shade.b;", 3, [("Shade", vc), ("World", world), ("T", g.node(unreal.MaterialExpressionTime)), ("Wind", told(g, "Wind"))]), P.MP_WORLD_POSITION_OFFSET)
        cutaway(g)
        mats["M_L_" + cloth] = g.done()
    g = Graph(to + "/M_L_Pane")  # old glass with a fire somewhere behind it: amber, uneven, never quite still
    c = g.code("float3 p = World * 0.0036; float n = Texture2DSample(Noise, NoiseSampler, p.xy + p.z * 0.71).r * 0.62 + Texture2DSample(Noise, NoiseSampler, p.xz * 2.1 + p.y).g * 0.38; float fine = Texture2DSample(Noise, NoiseSampler, World.xz * 0.013 + World.y * 0.011).b; float near_ = smoothstep(0.32, 0.72, n); float live = 0.90 + 0.10 * sin(T * 2.3 + World.x * 0.004) * sin(T * 5.1 + World.y * 0.006); Glow = lerp(float3(0.10, 0.022, 0.003), float3(0.92, 0.36, 0.075), near_) * 0.62 * (0.86 + 0.28 * fine) * live * lerp(0.004, 1.0, Lit); return float3(0.02, 0.015, 0.01);", 3, [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Noise", g.tex(tex["Noise"], "data")), ("Lit", homely(g))], [("Glow", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.28), P.MP_ROUGHNESS)
    cutaway(g)
    mats["M_L_Pane"] = g.done()
    g = Graph(to + "/M_L_Water")  # still water in the well, the barrels and the trough
    g.m.set_editor_property("tangent_space_normal", False)
    c = g.code("""float2 p = World.xy * 0.01; float2 rip = float2(sin(p.x * 21.0 + T * 1.3 + p.y * 8.0), cos(p.y * 25.0 - T * 1.1 + p.x * 6.0)) * 0.02;
if (Rain > 0.01) { for (int k = 0; k < 3; ++k) { float2 q = p * (6.5 + 1.9 * k) + k * 13.7; float2 c0 = floor(q); float2 rnd = frac(sin(float2(dot(c0, float2(127.1, 311.7)), dot(c0, float2(269.5, 183.3)))) * 43758.5453); float beat = frac(T * (0.95 + 0.4 * rnd.x) + rnd.y); float2 to_ = frac(q) - 0.5 - (rnd - 0.5) * 0.5; float far_ = length(to_); rip += to_ / max(far_, 0.01) * sin((far_ - beat * 0.46) * 62.0) * smoothstep(0.07, 0.0, abs(far_ - beat * 0.46)) * (1.0 - beat) * step(rnd.x * 0.98, Rain) * 0.5; } }
Bump = normalize(float3(rip, 1)); return float3(0.010, 0.013, 0.014);""", 3, [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Rain", outdoors(g, "Rain"))], [("Bump", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.07), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.35), P.MP_SPECULAR)
    mats["M_L_Water"] = g.done()
    g = Graph(to + "/M_L_Coal")  # live coals: they breathe, and the smith's bellows wake them (Forge, 0 at rest, 1 blown)
    c = g.code("float3 p = World * 0.09; float n = Texture2DSample(Noise, NoiseSampler, p.xy + p.z * 0.5 + T * 0.006).r; float m = Texture2DSample(Noise, NoiseSampler, p.yx * 2.3 - T * 0.011).g; float heat = saturate((n * 0.65 + m * 0.35 - 0.34 + 0.05 * sin(T * 1.7 + World.x * 0.05) + Forge * 0.30) * 3.2); Glow = lerp(float3(0.9, 0.05, 0.005), float3(1.0, 0.42, 0.10), heat) * heat * heat * (7.0 + 16.0 * Forge) * max(Lit, Forge); return float3(0.018, 0.015, 0.014);", 3, [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Forge", told(g, "Forge")), ("Lit", homely(g)), ("Noise", g.tex(tex["Noise"], "data"))], [("Glow", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.95), P.MP_ROUGHNESS)
    mats["M_L_Coal"] = g.done()
    g = Graph(to + "/M_L_Flame", blend=unreal.BlendMode.BLEND_ADDITIVE, unlit=True, two_sided=True)  # the hearth's fire, on a card that faces the one direction the camera ever looks from
    c = g.code("""float y = 1.0 - Uv.y, Seed = Shade.g; float t = T + Seed * 7.0; float n1 = Texture2DSample(Noise, NoiseSampler, float2(Uv.x * 0.55 + Seed, y * 0.42 - t * 0.62)).r, n2 = Texture2DSample(Noise, NoiseSampler, float2(Uv.x * 1.30 - Seed, y * 0.95 - t * 1.05)).g;
float n = n1 * 0.62 + n2 * 0.38; float x = (Uv.x - 0.5) * 2.0 + (n1 - 0.5) * 0.9 * y; float wide = 0.78 * pow(saturate(1.0 - y), 0.62) * (0.75 + 0.5 * n2) + 0.001; float body = smoothstep(wide, wide * 0.25, abs(x)) * smoothstep(0.0, 0.07, y);
float heat = saturate((body * 1.35 - (1.0 - n) * (0.45 + 1.25 * y)) * 2.2) * smoothstep(1.0, 0.80, y); return lerp(float3(1.0, 0.10, 0.008), float3(1.0, 0.46, 0.11), saturate(heat * 1.2 - 0.2 * y)) * heat * heat * 5.5 * Lit;""", 3,
               [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("T", g.node(unreal.MaterialExpressionTime)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Lit", homely(g)), ("Noise", g.tex(tex["Noise"], "data"))])
    g.out(c, P.MP_EMISSIVE_COLOR); g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_OPACITY)
    mats["M_L_Flame"] = g.done()
    g = Graph(to + "/M_L_Glow", unlit=True)
    g.out(g.code("return float3(1.0, 0.36, 0.09) * 9.0 * (0.92 + 0.08 * sin(T * 11.0 + World.x) * sin(T * 7.3 + World.y));", 3, [("T", g.node(unreal.MaterialExpressionTime)), ("World", g.node(unreal.MaterialExpressionWorldPosition))]), P.MP_EMISSIVE_COLOR)
    mats["M_L_Glow"] = g.done()
    g = Graph(to + "/M_L_Kept", unlit=True)  # the same light where somebody has to keep it: out while the village is taken
    g.out(g.code("return float3(1.0, 0.36, 0.09) * 9.0 * (0.92 + 0.08 * sin(T * 11.0 + World.x) * sin(T * 7.3 + World.y)) * Lit;", 3, [("T", g.node(unreal.MaterialExpressionTime)), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Lit", homely(g))]), P.MP_EMISSIVE_COLOR)
    cutaway(g)
    mats["M_L_Kept"] = g.done()

    g = Graph(to + "/M_L_Ground")
    g.m.set_editor_property("tangent_space_normal", False)
    vc = g.node(unreal.MaterialExpressionVertexColor)
    sets = [(k + e, g.tex(tex[k + "_" + f], kind)) for k in ("mud", "litter", "cobble", "moss") for e, f, kind in (("C", "BaseColor", "color"), ("N", "Normal", "normal"), ("H", "AOH", "data"))]
    c = g.code("""
float2 p = World.xy * 0.01; float2 w = float2(p.x, -p.y) * 0.25; float3 big = Texture2DSample(Noise, NoiseSampler, p * 0.043).rgb, mid = Texture2DSample(Noise, NoiseSampler, p * 0.21 + 0.37).rgb;
float2 v = float2(w.x * 0.788 - w.y * 0.616, w.x * 0.616 + w.y * 0.788) * 0.73 + 0.31; float turn = smoothstep(0.42, 0.58, mid.g * 0.6 + big.g * 0.4);
float3 mc = Texture2DSample(mudC, mudCSampler, w).rgb, lc = lerp(Texture2DSample(litterC, litterCSampler, w).rgb, Texture2DSample(litterC, litterCSampler, v).rgb, turn), cc = Texture2DSample(cobbleC, cobbleCSampler, w).rgb, gc = Texture2DSample(mossC, mossCSampler, v * 1.15).rgb;
float3 mn = Texture2DSample(mudN, mudNSampler, w).xyz * 2.0 - 1.0, ln_ = lerp(Texture2DSample(litterN, litterNSampler, w).xyz, Texture2DSample(litterN, litterNSampler, v).xyz, turn) * 2.0 - 1.0, cn = Texture2DSample(cobbleN, cobbleNSampler, w).xyz * 2.0 - 1.0, gn = Texture2DSample(mossN, mossNSampler, v * 1.15).xyz * 2.0 - 1.0;
float2 mh = Texture2DSample(mudH, mudHSampler, w).rg, lh = lerp(Texture2DSample(litterH, litterHSampler, w).rg, Texture2DSample(litterH, litterHSampler, v).rg, turn), ch = Texture2DSample(cobbleH, cobbleHSampler, w).rg, gh = Texture2DSample(mossH, mossHSampler, v * 1.15).rg;
gc = lerp(dot(gc, float3(0.3, 0.55, 0.15)).xxx, gc, 0.62) * float3(0.62, 0.66, 0.60);
float wg = saturate((big.r * 0.9 + mid.r * 0.7 - 0.72 + (gh.g - lh.g) * 0.5) * 4.0); lc = lerp(lc, gc, wg); ln_ = lerp(ln_, gn, wg); lh = lerp(lh, gh, wg);
mc = lerp(mc, mc * float3(1.45, 1.25, 1.05), smoothstep(0.45, 0.75, mid.b)); 
float w1 = saturate((Shade.r * 1.7 - 0.35 + (mh.g - lh.g) * 0.8) * 3.0), w2 = saturate((Shade.g * 1.5 + ch.g * 0.7 - 0.95) * 4.0);
float joint = smoothstep(0.42, 0.12, ch.g) * smoothstep(0.42, 0.62, mid.g); cc = lerp(cc * lerp(float3(0.80, 0.82, 0.88), float3(1.12, 1.04, 0.92), mid.r), gc * 0.8, joint * 0.85);
/* quieter than whoever stands on it: stones nearer to one another in tone, the joints filled with trodden silt, in places up to the tops */ cc = lerp(dot(cc, float3(0.3, 0.55, 0.15)).xxx, cc, 0.68); cc = 0.054 * float3(1.06, 1.0, 0.92) + (cc - 0.068) * 0.72;
float silt = smoothstep(-0.05, 0.14, 0.20 + 0.62 * smoothstep(0.38, 0.72, mid.r * 0.55 + big.b * 0.45) - ch.g + (mh.g - 0.5) * 0.12); cc = max(lerp(cc, lerp(dot(mc, float3(0.3, 0.55, 0.15)).xxx, mc, 0.55) * 0.95, silt * 0.88), 0.004); cn.xy = lerp(cn.xy * 0.85, mn.xy * 0.8, silt * 0.75); ch.r = lerp(ch.r, 1.0, 0.25 + 0.55 * silt);
float3 a = lerp(lerp(lc, mc, w1), cc, w2); float2 n = lerp(lerp(ln_.xy, mn.xy, w1), cn.xy, w2); float h = lerp(lerp(lh.g, mh.g, w1), ch.g, w2), ao = lerp(lerp(lh.r, mh.r, w1), ch.r, w2);
a *= (0.62 + 0.72 * big.r) * (0.80 + 0.40 * mid.g); a = lerp(a, a * float3(1.10, 0.96, 0.82), big.b); float wet = saturate((Shade.b * 1.3 - h * 0.8) * 2.5); wet = max(wet, saturate(Wet) * (0.55 + 0.35 * mid.r) * lerp(1.0, 0.7, w2)); float under = Shade.b * 1.32 - h * 0.95 - 0.52 + Pool * (0.20 + 0.42 * smoothstep(0.42, 0.72, big.r * 0.55 + mid.g * 0.45) * saturate(w1 + w2 * 0.7 + 0.15)); float pool = saturate(under * 6.0), deep = smoothstep(0.06, 0.42, under);
a *= lerp(1.0, 0.45, wet); a = lerp(a, a * lerp(0.75, 0.30, deep) + float3(0.003, 0.003, 0.003) * deep, pool); float2 rip = float2(sin(p.x * 23.0 + T * 1.1 + p.y * 9.0), cos(p.y * 27.0 - T * 0.9 + p.x * 7.0)) * 0.035;
if (Rain > 0.01) { for (int k = 0; k < 3; ++k) { float2 q = p * (5.5 + 1.7 * k) + k * 13.7; float2 c0 = floor(q); float2 rnd = frac(sin(float2(dot(c0, float2(127.1, 311.7)), dot(c0, float2(269.5, 183.3)))) * 43758.5453); float beat = frac(T * (0.95 + 0.4 * rnd.x) + rnd.y); float2 to_ = frac(q) - 0.5 - (rnd - 0.5) * 0.5; float far_ = length(to_); float ring = sin((far_ - beat * 0.46) * 62.0) * smoothstep(0.07, 0.0, abs(far_ - beat * 0.46)) * (1.0 - beat); float on_ = step(rnd.x * 0.98, Rain); rip += to_ / max(far_, 0.01) * ring * on_ * 0.55; a += on_ * (1.0 - pool) * smoothstep(0.10, 0.0, far_) * smoothstep(0.16, 0.0, beat) * 0.05; } }
n = lerp(n, lerp(n * 0.35, rip, deep), pool); float2 seen = p + rip * 0.55; float bough = smoothstep(0.02, 0.15, abs(Texture2DSample(Noise, NoiseSampler, seen * 0.62).r - 0.5) * 2.0) * smoothstep(0.02, 0.12, abs(Texture2DSample(Noise, NoiseSampler, seen.yx * float2(1.1, 1.7) + 0.4).g - 0.5) * 2.0); /* the camera never turns, so what still water shows it never changes either: bare boughs on the last of the light */ a *= (0.45 + 0.55 * ao) * (0.35 + 0.65 * Edge);
Bump = normalize(Up + float3(n.x, -n.y, 0) * 1.15); Rough = lerp(lerp(0.93, 0.72, wet), 0.085, pool); Ao = lerp(ao, 1.0, pool) * Edge; Shine = lerp(lerp(0.30, 0.12, wet), 0.34, pool); Sky = deep * lerp(float3(0.0010, 0.0011, 0.0013), lerp(float3(0.0042, 0.0047, 0.0056), float3(0.0135, 0.0136, 0.0140), smoothstep(0.35, 0.70, mid.r * 0.6 + big.g * 0.4)), bough) * (0.35 + 0.65 * Edge); return a;""", 3,
               [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("Shade", vc), ("Edge", vc, "A"), ("T", g.node(unreal.MaterialExpressionTime)), ("Rain", told(g, "Rain")), ("Wet", told(g, "Wet")), ("Pool", told(g, "Pool")), ("Noise", g.tex(tex["Noise"], "data"))] + sets, [("Bump", 3), ("Rough", 1), ("Ao", 1), ("Shine", 1), ("Sky", 3)])
    g.out(c, P.MP_EMISSIVE_COLOR, "Sky")  # there is nothing for a puddle to mirror here, so the sky it should show is put in; without it they were black holes
    g.out(c, P.MP_SPECULAR, "Shine")
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_NORMAL, "Bump"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao")
    mats["M_L_Ground"] = g.done()

    ramps = dict(Grass=("0.16, 0.13, 0.060", "0.44, 0.34, 0.17"), Fern=("0.085, 0.036, 0.014", "0.30, 0.155, 0.055"), Herb=("0.030, 0.045, 0.016", "0.115, 0.135, 0.048"))
    for name in ("Grass", "Leaf", "Fern", "Herb"):
        g = Graph(to + "/M_L_" + name, two_sided=True, usage=many, blend=unreal.BlendMode.BLEND_MASKED if name == "Leaf" else None)
        g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        vc, world, luck = g.node(unreal.MaterialExpressionVertexColor), g.node(unreal.MaterialExpressionWorldPosition), g.node(unreal.MaterialExpressionPerInstanceRandom)
        if name != "Leaf":
            c = g.code(("float3 a = lerp(float3(%s), float3(%s), " % ramps[name]) + "saturate(Shade.g * 0.7 + Luck * 0.4)); a = lerp(a, a * float3(0.80, 0.90, 0.60), step(0.72, frac(Luck * 7.3)) * 0.7); a = lerp(float3(0.030, 0.024, 0.013), a, Shade.r); Ao = 0.35 + 0.65 * Shade.r; Through = a * 0.35 * Shade.r; return a;", 3, [("Shade", vc), ("Luck", luck)], [("Ao", 1), ("Through", 3)])
            g.out(g.code("float k = Shade.r * Shade.r; float B = Wind.w; float s = sin(B * 1.6 + World.x * 0.008 + World.y * 0.006) * 0.6 + sin(B * 0.55 + World.x * 0.0023) * 0.9 + sin(T * 5.1 + Luck * 40.0) * 0.18; float f = min(Wind.z, 4.0); float2 way = Wind.xy / max(length(Wind.xy), 0.01); float lean = s * (0.45 + 0.55 * f) + f * f * 0.45; return float3(way * lean, -abs(lean) * 0.28) * k * SWAY;".replace("SWAY", dict(Grass="4.5", Fern="3.0", Herb="0.8")[name]), 3, [("Shade", vc), ("World", world), ("T", g.node(unreal.MaterialExpressionTime)), ("Luck", luck), ("Wind", told(g, "Wind"))]), P.MP_WORLD_POSITION_OFFSET)
        else:
            c = g.code("float4 t = Texture2DSample(Pic, PicSampler, Uv); Cut = t.a; float l = dot(t.rgb, float3(0.3, 0.55, 0.15)); Ao = 1; float3 a = l * lerp(float3(2.4, 0.75, 0.22), float3(2.6, 1.6, 0.7), Shade.g) * 0.8; Through = a * 0.3; return a;", 3, [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("Shade", vc), ("Pic", g.tex(tex["Leaf"]))], [("Ao", 1), ("Through", 3), ("Cut", 1)])
            g.out(c, P.MP_OPACITY_MASK, "Cut")
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(c, P.MP_SUBSURFACE_COLOR, "Through"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.88), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.2), P.MP_SPECULAR)
        mats["M_L_" + name] = g.done()

    g = Graph(to + "/M_L_Night", unlit=True, two_sided=True)
    g.m.set_editor_property("is_sky", True)
    g.out(g.code("float3 d = normalize(-Look); return float3(0.110, 0.150, 0.225) * (0.75 + 0.5 * saturate(dot(d, normalize(float3(0.62, 0.62, 0.6)))));", 3, [("Look", g.node(unreal.MaterialExpressionCameraVectorWS))]), P.MP_EMISSIVE_COLOR)
    sky = g.done()

    layout = json.load(open(os.path.join(src, "layout.json")))
    extra = os.path.join(src, "more.json")
    if os.path.exists(extra):
        add_more(layout, json.load(open(extra)))
    village = os.path.join(src, "village.json")
    if os.path.exists(village):
        add_village(layout, json.load(open(village))); note("the square: %d trees taken out" % layout["trees_out"])
    beyond = os.path.join(src, "beyond.json")
    if os.path.exists(beyond):  # what the camera sees past the last wall: Tools/Art/beyond.py
        far = json.load(open(beyond)); layout["meshes"].append(far["mesh"])
        for name, places in far["scatter"].items():
            layout["scatter"].setdefault(name, []).extend(places)
    story = os.path.join(src, "story.json")
    if os.path.exists(story):
        layout["story"] = json.load(open(story))
    meshes = {}
    for name in layout["meshes"] + layout["kit"]:
        mesh = meshes[name] = fbx(os.path.join(src, name + ".fbx"), to + "/Pieces", name)
        kept = {**mats, "M_L_Glow": mats["M_L_Kept"]}  # in the houses; the lamp posts, the stall and the wayside cross burn on whatever happens
        changed = assign(mesh, {**kept, **indoors(mats, to)} if name == "SM_L_Inside" else kept if name in ("SM_L_Cottage", "SM_L_Tavern", "SM_L_Back") or name.startswith("SM_L_Home") else mats)
        if not receipts.is_new(mesh) and not changed:
            continue
        body = mesh.get_editor_property("body_setup")
        if body and name == "SM_L_Ground":
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(mesh)
    EAL.save_directory(to)
    # The map is laid out again when the plan of the village, or anything in this file, is different. A mesh that changed keeps its place.
    digest = receipts.digest("map " + json.dumps(layout, sort_keys=True), os.path.join(ROOT, "Tools", "setup_project.py"))
    if receipts.holds("/Game/Maps/Greyhaven_Lane", digest):
        note("the map stays as it is")
        return
    lane_map(layout, meshes, sky)
    receipts.write("/Game/Maps/Greyhaven_Lane", digest)


SCANS = "/Game/Megascans"
# Which scan stands in for which of my own pieces, and how wide it should be in centimetres. Without the scans the lane keeps its own.
SWAPS = {"SM_L_StoneC": [("3D_Assets/MossyRock", 110), ("3D_Assets/MossyRocksB", 190)], "SM_L_StoneA": [("3D_Assets/MossyStonesPack", 42)], "SM_L_Log": [("3D_Assets/MossyLog", 300), ("3D_Assets/FallenFirTree", 420)],
         "SM_L_Fern": [("3D_Plants/FernB", 140)], "SM_L_Twigs": [("3D_Plants/DeadBranches", 90)]}
# Round the foot of every tree: how wide, and how deep it sits.
ROOTS = [("3D_Assets/ForestRootsA", 300, 5), ("3D_Assets/ForestRootsB", 320, 5)]


def scan_meshes(folder):
    found = [EAL.load_asset(p.split(".")[0]) for p in sorted(EAL.list_assets(SCANS + "/" + folder, False)) if "/SM_" in p] if EAL.does_directory_exist(SCANS + "/" + folder) else []
    return [m for m in found if isinstance(m, unreal.StaticMesh)]


def scans():
    """Scanned pieces from Epic's free Medieval Village sample, copied in by "Bring in scans.bat". Not in the public repository: their licence does not allow it."""
    settings = unreal.TextureCompressionSettings
    folders = sorted({p.split(".")[0].rsplit("/", 1)[0] for p in EAL.list_assets(SCANS, True) if "/SM_" in p}) if EAL.does_directory_exist(SCANS) else []
    if not folders:
        note("no scans here; the lane keeps its own pieces")
    for folder in folders:
        plant, pic = "3D_Plants" in folder, {}
        for path in EAL.list_assets(folder, False):
            base = path.split(".")[0]
            if "/T_" not in base:
                continue
            kind = base.rsplit("_", 1)[1]
            t = EAL.load_asset(base)
            for key, value in dict(virtual_texture_streaming=False, max_texture_size=1024 if plant else 2048, srgb=kind == "A", compression_settings=settings.TC_DEFAULT if kind == "A" else settings.TC_NORMALMAP if kind == "N" else settings.TC_MASKS).items():
                t.set_editor_property(key, value)
            EAL.save_loaded_asset(t)
            pic[kind] = t
        name = folder.rsplit("/", 1)[1]
        if "A" not in pic or "N" not in pic:
            note("%s has no colour or relief" % name); continue
        g = Graph(folder + "/M_Scan_" + name, two_sided=plant, usage=INSTANCED, blend=unreal.BlendMode.BLEND_MASKED if plant else None)
        uv, rough = g.node(unreal.MaterialExpressionTextureCoordinate), pic.get("R") or pic.get("RMF")
        inputs = [("Uv", uv), ("Base", g.tex(pic["A"])), ("Luck", g.node(unreal.MaterialExpressionPerInstanceRandom)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS))] + ([("Rgh", g.tex(rough, "data"))] if rough else []) + ([("Hole", g.tex(pic["O"], "data"))] if "O" in pic else [])
        # Late autumn at night: the scans were made in green summer daylight, so their greens are turned towards moss and rust and all of it is darkened.
        c = g.code("float3 a = Texture2DSample(Base, BaseSampler, Uv).rgb; float grey = dot(a, float3(0.3, 0.55, 0.15)); float green = saturate((a.g - a.r) / max(a.g, 0.01) * 5.0 + 0.1); a = lerp(a, grey * WARM, green * lerp(DEAD, 0.55, step(0.72, frac(Luck * 7.3)))); a = lerp(grey.xxx, a, 0.86) * (0.82 + 0.30 * Luck) * DARK; "
                   "Rough = " + ("lerp(0.62, 1.0, Texture2DSample(Rgh, RghSampler, Uv).r)" if rough else "0.9") + "; Cut = " + ("Texture2DSample(Hole, HoleSampler, Uv).r" if "O" in pic else "1.0") + "; Through = a * 0.35; return a;", 3, inputs, [("Rough", 1), ("Cut", 1), ("Through", 3)])
        text = c.get_editor_property("code"); c.set_editor_property("code", text.replace("WARM", "float3(1.75, 0.88, 0.32)" if plant else "float3(1.10, 1.02, 0.62)").replace("DARK", "0.40" if name == "DeadBranches" else "1.0").replace("DEAD", "0.97" if plant else "0.6"))
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(g.node(unreal.MaterialExpressionConstant, r=0.28), P.MP_SPECULAR)
        n = g.node(unreal.MaterialExpressionTextureSample, texture=pic["N"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        g.link(uv, n, "UVs"); g.out(n, P.MP_NORMAL, "RGB")
        if plant:
            g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
            g.out(c, P.MP_OPACITY_MASK, "Cut"); g.out(c, P.MP_SUBSURFACE_COLOR, "Through")
        material = g.done()
        for mesh in scan_meshes(folder[len(SCANS) + 1:]):
            for index in range(len(mesh.get_editor_property("static_materials"))):
                mesh.set_material(index, material)
            EAL.save_loaded_asset(mesh)
            box = mesh.get_bounding_box()
            note("%s %d x %d x %d cm, from %d, %d triangles, %d levels of detail" % (mesh.get_name(), box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z, box.min.z, mesh.get_num_triangles(0), mesh.get_num_lods()))


def standins():
    """A plain ash copy of the knight to fight against until creatures are approved. Cheaper to draw, since there are many."""
    path, source = "/Game/Testing/SK_Shade", "/Game/Characters/VoidKnight/SK_VoidKnight"
    fresh = not EAL.does_asset_exist(path)
    mesh = EAL.duplicate_asset(source, path) if fresh else EAL.load_asset(path)
    if not mesh:  # the old one can linger in memory after being deleted
        unreal.SystemLibrary.collect_garbage()
        mesh = EAL.duplicate_asset(source, path)
    if not mesh:
        raise RuntimeError("the knight could not be copied")
    g = Graph("/Game/Testing/M_Shade", usage=SKIN, two_sided=True)
    cuts = []
    for i in range(4):
        cut = g.node(unreal.MaterialExpressionVectorParameter, parameter_name="Wound%d" % i, default_value=unreal.LinearColor(0, 0, -9999, 1))
        cuts += [("W%d" % i, cut), ("S%d" % i, cut, "A")]
    c = g.code(NOISE + """
float n = fn.b(Place * 0.09), m = fn.b(Place * 0.42 + 3.0); float edge = pow(1.0 - saturate(abs(dot(normalize(Eye), normalize(N)))), 3.0); float3 a = float3(0.105, 0.094, 0.086) * (0.35 + 1.3 * n); float rough = 0.88; float blood = 0, deep = 0;
float4 w[4] = { float4(W0, S0), float4(W1, S1), float4(W2, S2), float4(W3, S3) };
for (int i = 0; i < 4; ++i) { float3 d = Place - w[i].xyz; d.z *= d.z < 0 ? 0.42 : 1.0; float r = length(d) / max(w[i].w, 1.0) + (m - 0.5) * 1.3; blood = max(blood, smoothstep(1.15, 0.65, r)); deep = max(deep, smoothstep(0.55, 0.25, r)); }
a = lerp(a, float3(0.050, 0.0045, 0.0040), blood * 0.92); a = lerp(a, float3(0.012, 0.0016, 0.0016), deep); rough = lerp(rough, 0.20 + 0.25 * m, blood);
float char_ = saturate(Burn) * smoothstep(0.75, 0.35, n); a *= lerp(1.0, 0.10, char_); float grit = fn.b(Place * 0.34 + 9.0), clump = fn.b(Place * 0.11 + 21.0), breath = fn.n(float3(Place.xy * 0.07, Place.z * 0.07 - T * 0.9)); float rim = smoothstep(0.02, 0.30, char_) * smoothstep(0.85, 0.35, char_); float coal = smoothstep(0.54, 0.80, grit * 0.62 + clump * 0.42) * (0.25 * char_ + 0.75 * rim) * (0.15 + 1.2 * breath * breath);
Emit = float3(0.30, 0.34, 0.44) * edge * saturate(normalize(N).z * 0.6 + 0.5) * 0.16 + lerp(float3(0.8, 0.055, 0.004), float3(1.0, 0.26, 0.03), coal) * coal * saturate(Burn) * 1.7 + float3(0.42, 0.34, 0.30) * HitFlash * 0.022; Rough = rough; return a;""", 3,
               [("Place", g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))), ("Eye", g.node(unreal.MaterialExpressionCameraVectorWS)), ("N", g.node(unreal.MaterialExpressionPixelNormalWS)), ("T", g.node(unreal.MaterialExpressionTime)), ("Burn", g.number("Burn", 0.0)), ("HitFlash", g.number("HitFlash", 0.0))] + cuts, [("Emit", 3), ("Rough", 1)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_EMISSIVE_COLOR, "Emit"); g.out(c, P.MP_ROUGHNESS, "Rough")
    plain = g.done()
    slots = list(mesh.get_editor_property("materials"))
    for index, slot in enumerate(slots):
        slot.set_editor_property("material_interface", plain); slots[index] = slot
    mesh.set_editor_property("materials", slots)
    if fresh:
        try:
            library = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) if hasattr(unreal, "SkeletalMeshEditorSubsystem") else unreal.EditorSkeletalMeshLibrary
            done = library.regenerate_lod(mesh, 4)
            least = unreal.PerPlatformInt(); least.set_editor_property("default", 3); mesh.set_editor_property("min_lod", least)
            note("stand-in detail levels: %s, corners in each %s" % (done, [library.get_num_verts(mesh, i) for i in range(4)]))
        except Exception as error:
            note("stand-in kept at full detail: %s" % error)
    EAL.save_loaded_asset(mesh)
    EAL.save_directory("/Game/Testing")


def lane_map(layout, meshes, sky):
    levels, actors, path = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), "/Game/Maps/Greyhaven_Lane"
    if EAL.does_asset_exist(path):
        levels.load_level(path)
        for actor in actors.get_all_level_actors():
            actors.destroy_actor(actor)
    else:
        levels.new_level(path)
    V, R = unreal.Vector, unreal.Rotator

    def put(kind, at=(0, 0, 0), turn=(0, 0), label=None, folder=None):
        actor = actors.spawn_actor_from_class(kind, V(*at), R(roll=0, pitch=turn[0], yaw=turn[1]))
        actor.set_actor_label(label) if label else None
        actor.set_folder_path(folder) if folder else None
        return actor

    def model(mesh, at=(0, 0, 0), size=(1, 1, 1), yaw=0, label=None, folder="Lane", solid=False, shadow=True, hidden=False):
        actor = put(unreal.StaticMeshActor, at, (0, yaw), label or mesh.get_name(), folder)
        part = actor.static_mesh_component
        part.set_mobility(unreal.ComponentMobility.STATIC); part.set_static_mesh(mesh); actor.set_actor_scale3d(V(*size)); part.set_collision_profile_name("BlockAll" if solid else "NoCollision"); part.set_cast_shadow(shadow); actor.set_actor_hidden_in_game(hidden)
        return actor

    for name in layout["meshes"]:
        part = model(meshes[name], layout.get("at", {}).get(name, (0, 0, 0)), solid=name == "SM_L_Ground", shadow=name != "SM_L_Beyond").static_mesh_component
        if name in ("SM_L_Cottage", "SM_L_More", "SM_L_Tavern") or name.startswith("SM_L_Home"):  # answers only to the camera, by its true shape, so roofs open when they hide him
            unreal.AOEScatter.mark_as_cover(part)
        for tag, state in layout.get("states", {}).items():
            if state["mesh"] == name:
                part.get_owner().set_editor_property("tags", [tag.capitalize()])
    made_of = next(getattr(unreal, n) for n in dir(unreal) if n == "AOESurface")
    cube = EAL.load_asset("/Engine/BasicShapes/Cube")
    for i, (x, y, z, sx, sy, sz, yaw) in enumerate(layout["solid"]):
        solid = model(cube, (x, y, z), (sx / 100, sy / 100, sz / 100), yaw, "Solid %02d" % i, "Solid", True, False, True)
        # Dry stone walls are low, thin blocks; the tavern stands on a storey of stone. Everything else here is timber, bark or daub.
        unreal.AOESurfaceMap.mark_surface(solid.static_mesh_component, made_of.STONE if (sy < 80 and 155 <= sz <= 175) or sz == 500 else made_of.WOOD)
    for tag, state in layout.get("states", {}).items():  # what stands in the way only while the village is taken, and only afterwards
        for i, (x, y, z, sx, sy, sz, yaw) in enumerate(state["solid"]):
            solid = model(cube, (x, y, z), (sx / 100, sy / 100, sz / 100), yaw, "%s solid %02d" % (tag.capitalize(), i), "Solid", True, False, True)
            unreal.AOESurfaceMap.mark_surface(solid.static_mesh_component, made_of.WOOD)
            solid.set_editor_property("tags", [tag.capitalize() + "Solid"])
    for at, size in (((-900, 200, 200), (.5, 40, 12)), ((2900, 200, 200), (.5, 40, 12)), ((1000, -1000, 200), (42, .5, 12)), ((1000, 1500, 200), (42, .5, 12))):
        model(cube, at, size, 0, "Edge", "Solid", True, False, True)
    squares = layout["surface"]
    put(unreal.load_class(None, "/Script/AshesOfEternity.AOESurfaceMap"), label="What the ground is").fill(unreal.Vector2D(*squares["corner"]), squares["square"], squares["columns"], squares["squares"])
    scatter = unreal.load_class(None, "/Script/AshesOfEternity.AOEScatter")
    todo = []
    for name, places in layout["scatter"].items():
        choice = [(m, wide) for folder, wide in SWAPS.get(name, []) for m in scan_meshes(folder)]
        if not choice:
            todo.append((name, meshes[name], places, False)); continue
        for i, (mesh, wide) in enumerate(choice):
            box = mesh.get_bounding_box(); size = wide / max(box.max.x - box.min.x, box.max.y - box.min.y, 1.0)
            todo.append((name, mesh, [(p[0], p[1], p[2] - box.min.z * size * p[4] - (0.0 if name in ("SM_L_Fern", "SM_L_Twigs") else 0.18) * (box.max.z - box.min.z) * size * p[4], p[3], p[4] * size) for p in places[i::len(choice)]], True))
    trees = [p for name, places in layout["scatter"].items() if "Tree" in name for p in places]
    for i, (folder, wide, deep) in enumerate(ROOTS):  # roots round every trunk
        for mesh in scan_meshes(folder)[:1]:
            box = mesh.get_bounding_box(); size = wide / max(box.max.x - box.min.x, box.max.y - box.min.y, 1.0)
            todo.append(("Roots", mesh, [(p[0], p[1], p[2] - box.min.z * size * p[4] - deep, p[3] * 1.7 + 40, size * p[4]) for p in trees[i::len(ROOTS)]], True))
    for name, mesh, places, scanned in todo:
        actor = put(scatter, label=(mesh.get_name() if scanned else name) + " scatter", folder="Scatter")
        tree = "Tree" in name
        actor.fill(mesh, [unreal.Vector4(p[0], p[1], p[2], p[3]) for p in places], [p[4] for p in places], tree or "Stone" in name or name in ("Roots", "SM_L_GrassA", "SM_L_GrassB", "SM_L_Fern", "SM_L_Bramble", "SM_L_Log"), 9000.0 if tree else 4500.0, tree)

    def light(kind, at, turn, label, **props):
        part = put(kind, at, turn, label, "Light").get_component_by_class(unreal.LightComponentBase)
        part.set_mobility(unreal.ComponentMobility.MOVABLE)
        for key, value in props.items():
            part.set_editor_property(key, value)
        return part

    def colour(r, g, b):
        return unreal.Color(int(b * 255), int(g * 255), int(r * 255), 255)

    light(unreal.DirectionalLight, (0, 0, 3000), (-34.4, -135), "Cold light", intensity=2.15, light_color=colour(.74, .85, 1.0), volumetric_scattering_intensity=2.2, dynamic_shadow_distance_movable_light=4200.0, dynamic_shadow_cascades=3, light_source_angle=1.2)
    dome = model(EAL.load_asset("/Engine/BasicShapes/Sphere"), size=(900, 900, 900), label="Sky", folder="Light", shadow=False)
    dome.static_mesh_component.set_material(0, sky)
    light(unreal.SkyLight, (0, 0, 800), (0, 0), "Sky light", intensity=1.0, real_time_capture=False, sky_distance_threshold=15000.0, lower_hemisphere_is_black=False)
    fog = put(unreal.ExponentialHeightFog, (0, 0, -80), label="Cold air", folder="Light").get_component_by_class(unreal.ExponentialHeightFogComponent)
    for key, value in dict(fog_density=0.024, fog_height_falloff=0.35, start_distance=1500.0, fog_max_opacity=0.8, fog_inscattering_luminance=unreal.LinearColor(0.030, 0.042, 0.066, 1),
                           enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.25, volumetric_fog_extinction_scale=0.8, volumetric_fog_distance=4200.0, volumetric_fog_albedo=unreal.Color(r=205, g=215, b=235, a=255)).items():
        try:
            fog.set_editor_property(key, value)
        except Exception as error:
            note("fog: %s" % error)
    if layout.get("states"):
        put(unreal.load_class(None, "/Script/AshesOfEternity.AOEHomecoming"), (*HOME, 0), label="Homecoming", folder="Story").set_editor_property("reach", REACH)
    ambience = unreal.load_class(None, "/Script/AshesOfEternity.AOEAmbience")
    E = next((getattr(unreal, n) for n in dir(unreal) if "MovingAir" in n), None)

    def air(kind, at, label, extent=None, home=False):
        actor = put(ambience, at, label=label, folder="Air")
        actor.set_editor_property("kind", kind)
        if extent:
            actor.set_editor_property("extent", extent)
        if home:
            actor.set_editor_property("tags", ["Homely"])

    power = dict(window=(18.0, 1100.0, 20.0), lantern=(10.5, 900.0, 5.0), candle=(3.8, 600.0, 14.0), stall=(5.5, 620.0, 5.0), forge=(16.0, 950.0, 22.0), iron=(3.2, 380.0, 6.0), hearth=(9.0, 520.0, 9.0),
                 pane=(2.8, 520.0, 18.0), porch=(4.8, 700.0, 5.0), door=(10.0, 800.0, 22.0), great=(6.4, 900.0, 30.0), home=(4.6, 640.0, 18.0), table=(1.6, 380.0, 6.0))  # the tavern and the homes round the square
    for i, (x, y, z, kind, *home) in enumerate(layout["lights"]):
        cd, reach, size = power[kind]
        lamp = light(unreal.PointLight, (x, y, z), (0, 0), "%s %d" % (kind, i), intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, light_color=colour(1.0, .52, .23) if kind in ("forge", "iron", "hearth") else colour(1.0, .69, .40), attenuation_radius=reach, cast_shadows=kind not in ("candle", "stall", "iron", "pane", "porch", "home", "table", "great"), source_radius=size, volumetric_scattering_intensity=dict(window=1.6, lantern=3.0, candle=2.0, stall=2.0, forge=2.4, iron=1.0, hearth=1.2, pane=1.2, porch=2.6, door=1.8, great=1.6, home=1.4, table=1.6)[kind])
        lamp.get_owner().set_editor_property("tags", ["Homely"] if home else [])
        if kind == "forge":
            lamp.get_owner().set_editor_property("tags", ["Forge", "Homely"])  # the bellows find it by this
        if E and kind not in ("iron", "pane", "great", "home"):
            air(E.CANDLES, (x, y, z), "Sparks %d" % i, home=bool(home))
    if E:
        [air(E.CHIMNEY, at, "Smoke %d" % i, home=True) for i, at in enumerate([layout["smoke"]] + layout.get("smokes", []))]; air(E.MIST, (0, 0, 0), "Mist")
        if "forge_smoke" in layout:
            air(E.CHIMNEY, layout["forge_smoke"], "Smithy smoke", home=True)
        # Water runs off the low edges: the new roofs, and the cottage's eave on the lane side, which stands turned by -5.7 degrees.
        for i, (x, y, z, half) in enumerate(layout.get("eaves", [])):
            air(E.EAVES, (x, y, z), "Eaves %d" % i, unreal.Vector(half, 0, 0))
        air(E.EAVES, layout.get("cottage_eave", (930, 356, 250)), "Eaves cottage", unreal.Vector(370, -37, 0))
    else:
        note("no ambience: the name of its list of kinds was not found; candidates %s" % [n for n in dir(unreal) if "mbience" in n])

    volume = put(unreal.PostProcessVolume, label="Look", folder="Light")
    volume.set_editor_property("unbound", True)
    look = volume.get_editor_property("settings")
    for key, value in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=1.7, bloom_intensity=0.6, vignette_intensity=0.42, film_grain_intensity=0.10, ambient_occlusion_intensity=0.8, ambient_occlusion_radius=70.0,
                           color_saturation=unreal.Vector4(0.95, 0.95, 0.95, 1.0), color_contrast=unreal.Vector4(1.04, 1.04, 1.04, 1.0), motion_blur_amount=0.0).items():
        try:
            look.set_editor_property("override_" + key, True); look.set_editor_property(key, value)
        except Exception as error:
            note("look: %s" % error)
    volume.set_editor_property("settings", look)
    x, y, z = layout["start"]
    put(unreal.TargetPoint, (x, y, z + 100), label="Lane start", folder="Film").set_editor_property("tags", ["LaneStart"])  # films that are not about the story begin here
    story = layout.get("story")
    if story:
        x, y, z = story["wake"]
        put(unreal.PlayerStart, (x, y, z + 100), (0, story["wake_yaw"]), "He wakes here")
        put(unreal.load_class(None, "/Script/AshesOfEternity.AOEOpening"), (x, y, z), label="Opening", folder="Story")
        siege = put(unreal.load_class(None, "/Script/AshesOfEternity.AOESiege"), label="Siege", folder="Story")
        posts = []
        manner = [unreal.AOESiegeManner.WATCHING, unreal.AOESiegeManner.BREAKING, unreal.AOESiegeManner.FALLEN]
        for px, py, pz, yaw, group, does, own in story["posts"]:
            post = unreal.AOESiegePost()
            post.set_editor_property("place", V(px, py, pz)); post.set_editor_property("yaw", yaw); post.set_editor_property("group", group); post.set_editor_property("manner", manner[does]); post.set_editor_property("id", own)
            posts.append(post)
        fronts = []
        for f in story["fronts"]:
            front = unreal.AOESiegeFront()
            for key, value in (("name", f["name"]), ("group", f["group"]), ("heart", V(*f["heart"])), ("reach", f["reach"]), ("door", V(*f["door"])), ("wake", V(*f["wake"])), ("somebody", "who" in f), ("run", [V(*q) for q in f.get("run", [])]), ("answer", f.get("answer", 0)), ("answer_gates", f.get("answer_gates", []))):
                front.set_editor_property(key, value)
            if "who" in f:
                front.set_editor_property("who", getattr(unreal.AOEResidentRole, f["who"]))
            fronts.append(front)
        siege.set_editor_property("fronts", fronts); siege.set_editor_property("tavern", V(*story["tavern"])); siege.set_editor_property("threshold", V(*story["threshold"])); siege.set_editor_property("gates", [V(*g) for g in story["gates"]])
        siege.set_editor_property("posts", posts); siege.set_editor_property("leader_from", V(*story["leader"])); siege.set_editor_property("fires", [V(*f) for f in story["fires"]])
        for arm in story["arms"]:  # flat in the grass
            put(unreal.load_class(None, "/Script/AshesOfEternity.AOEPickup"), arm["at"], (88, arm["yaw"]), "Lying here: " + arm["kind"].lower(), "Story").set_editor_property("weapon", getattr(unreal.AOEWeaponKind, arm["kind"]))
    else:
        put(unreal.PlayerStart, (x, y, z + 100), (0, 0), "Start here")
    for i, at in enumerate(layout["film"]):
        put(unreal.TargetPoint, at, label="Film %02d" % i, folder="Film").set_editor_property("tags", ["Film%d" % i])
    fixture = unreal.load_class(None, "/Script/AshesOfEternity.AOEFixture")
    spots, sort = layout.get("spots", {}), getattr(unreal, "AOEFixtureKind", None)
    if fixture and spots and sort:
        for name, at, what in (("Well", spots["rope"], sort.WELL), ("Bellows", (spots["bellows"][0] + 20, spots["bellows"][1], spots["bellows"][2] + 90), sort.BELLOWS), ("Notice board", (spots["board"][0], spots["board"][1] + 95, spots["board"][2] + 120), sort.BOARD)):
            one = put(fixture, at, label=name, folder="Fixtures")
            one.set_editor_property("kind", what)
            if name == "Well":
                one.set_editor_property("moving", meshes["SM_L_Bucket"])
            if name == "Bellows":
                fire = layout["forge_smoke"]
                one.set_editor_property("coals", V(fire[0] - at[0], fire[1] - 30 - at[1], 85 + spots["smith"][2] - at[2]))
    elif spots:
        note("nothing to use on the lane: %s, %s" % (fixture, [n for n in dir(unreal) if "ixture" in n]))
    someone, trade = unreal.load_class(None, "/Script/AshesOfEternity.AOEResident"), getattr(unreal, "AOEResidentRole", None)
    if someone and trade and "work" in spots:
        for name, at, what, yaw in (("Smith", spots["work"], trade.SMITH, -90), ("Merchant", spots["merchant"], trade.MERCHANT, -90), ("Villager", spots["stroll2"], trade.VILLAGER, 0), ("Keeper", spots.get("sweep"), getattr(trade, "KEEPER", None), -90), ("Labourer", spots.get("seat"), getattr(trade, "LABOURER", None), -90 + 6.9)):
            if not at or what is None:
                continue
            put(someone, (at[0], at[1], at[2] + 91), (0, yaw), name, "Residents").set_editor_property("work", what)
    elif spots:
        note("nobody lives here: %s, %s" % (someone, [n for n in dir(unreal) if "Resident" in n]))
    for name, at in spots.items():
        put(unreal.TargetPoint, at, label="Spot " + name, folder="Spots").set_editor_property("tags", ["Spot_" + name])
    put(unreal.TargetPoint, layout["arena"], label="Arena", folder="Film").set_editor_property("tags", ["Arena"])
    mood = put(unreal.load_class(None, "/Script/AshesOfEternity.AOELevelMood"), label="Mood")
    mood.set_editor_property("music", "greyhaven"); mood.set_editor_property("ambience", "wind"); mood.set_editor_property("opens_on_title", bool(story))
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Script/AshesOfEternity.AOEGameMode"))
    if not levels.save_current_level():
        raise RuntimeError("the lane could not be saved")
    note("lane saved with %d things in it" % len(actors.get_all_level_actors()))


# The husk stage waits until its new body has been approved. See Docs/CreatureDirection.md.
def gait():
    """Epic's recorded walking, running, stopping and turning, put onto the knight. The recordings are read
    from the free Game Animation Sample on this PC and are not part of this project's own files. Without
    the sample the knight keeps his older movements."""
    sample = os.path.join(os.path.dirname(os.path.abspath(ROOT)), "GameAnimationSample")
    if not os.path.isdir(sample):
        sample = os.path.join(os.path.expanduser("~"), "Documents", "Unreal Projects", "GameAnimationSample")
    inside = os.path.join("Characters", "UEFN_Mannequin")
    source = os.path.join(sample, "Content", inside)
    if not os.path.isdir(source):
        note("gait: no Game Animation Sample on this PC, older movements kept")
        return
    dirs = ["F", "FL", "FR", "LL", "LR", "RL", "RR", "BL", "BR", "B"]
    feet = ["Lfoot", "Rfoot"]
    names = [("Idle", "M_Neutral_Stand_Idle_Loop")]
    names += [("Idle", "M_Neutral_Stand_Turn_%s_%s" % (a, s)) for a in ("045", "090", "135", "180") for s in "LR"]
    for pace, arcs in (("Walk", ["Arc_F_Small", "Arc_F_Tight"]), ("Run", ["Arc_Small", "Arc_Tight", "Arc_Wide"])):
        head = "M_Neutral_%s_" % pace
        names += [(pace, head + "Loop_" + d) for d in dirs] + [(pace, head + "Loop_F_%s_20" % s) for s in "LR"]
        names += [(pace, head + "%s_%s" % (a, s)) for a in arcs for s in "LR"]
        names += [(pace, head + "Start_%s_%s" % (d, f)) for d in ("F", "FL", "FR", "LL", "RR", "B") for f in feet]
        names += [(pace, head + "Stop_%s_%s" % (d, f)) for d in ("F", "FL", "FR", "LL", "RR", "B") for f in feet]
        names += [(pace, head + "Reface_Start_F_%s_%s" % (s, a)) for a in ("090", "180") for s in "LR"]
        names += [(pace, head + "Turn_%s_%s_%s" % (s, a, f)) for s in "LR" for a in ("045", "090", "135", "180") for f in feet]
    head = "M_Neutral_Sprint_"
    names += [("Sprint", head + "Loop_F"), ("Sprint", head + "Loop_F_L_20"), ("Sprint", head + "Loop_F_R_20")]
    names += [("Sprint", head + "%s_F_%s" % (k, f)) for k in ("Start", "Stop") for f in feet]
    names += [("Sprint", head + "Turn_%s_%s_%s" % (s, a, f)) for s in "LR" for a in ("090", "180") for f in feet]
    names += [("Sprint", head + "Reface_Start_F_%s_%s" % (s, a)) for a in ("090", "180") for s in "LR"]
    names += [(folder, "M_Neutral_Transition_%s_%s" % (k, f)) for folder, k in (("Run", "Walk_to_Run"), ("Run", "Sprint_to_Run"), ("Walk", "Run_to_Walk"), ("Walk", "Sprint_to_Walk"), ("Sprint", "Run_to_Sprint"), ("Sprint", "Walk_to_Sprint")) for f in feet]

    # The same folders as in the sample, so that what each file points at is found.
    here = os.path.join(ROOT, "Content", inside)
    files = [os.path.join("Meshes", "SK_UEFN_Mannequin.uasset"), os.path.join("Meshes", "SKM_UEFN_Mannequin.uasset")]
    files += [os.path.join("Animations", folder, name + ".uasset") for folder, name in names]
    lost = []
    for file in files:
        old, new = os.path.join(source, file), os.path.join(here, file)
        if not os.path.exists(old):
            lost.append(os.path.basename(file))
        elif not os.path.exists(new) or os.path.getsize(new) != os.path.getsize(old):
            os.makedirs(os.path.dirname(new), exist_ok=True)
            shutil.copyfile(old, new)
    if lost:
        note("gait, not in the sample: " + ", ".join(lost))
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/Characters/UEFN_Mannequin"], True)

    skeleton = EAL.load_asset("/Game/Characters/VoidKnight/SK_VoidKnight").get_editor_property("skeleton")
    to = "/Game/Characters/VoidKnight/Moves"
    library, made = {}, []
    for folder, name in names:
        first = EAL.load_asset("/Game/Characters/UEFN_Mannequin/Animations/%s/%s" % (folder, name))
        if not first:
            continue
        short = name.replace("M_Neutral_", "")
        path = to + "/A_MV_" + short
        clip = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
        if not clip:
            factory = unreal.AnimSequenceFactory()
            factory.set_editor_property("target_skeleton", skeleton)
            clip = TOOLS.create_asset("A_MV_" + short, to, unreal.AnimSequence, factory)
        said = unreal.AOEMoveConverter.convert(first, clip)
        made.append(short + ": " + said)
        if not said.startswith("FAILED"):
            library[short] = clip
            EAL.save_loaded_asset(clip)
    path = to + "/DA_Moves"
    moves_set = EAL.load_asset(path) if EAL.does_asset_exist(path) else None
    if not moves_set:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.AOEMotionSet)
        moves_set = TOOLS.create_asset("DA_Moves", to, unreal.AOEMotionSet, factory)
    moves_set.set_editor_property("motions", library)
    EAL.save_loaded_asset(moves_set)
    note("gait: %d movements" % len(library))
    for line in made:
        note(line)


STAGES = [knight, rig, gait, hollow, hollow3, hollow4, vessel, arms, residents, screen, staff, effects, blood, schools, sounds, cinematic, greyhaven, scans, weather, lane, standins]
HUSKS_READY = False
# Superseded, and kept only so that old work can be looked at. They run only when asked for as "legacy:name", so that nothing old is ever laid over what replaced it.
LEGACY = {"greyhaven": "the first village; lane makes the one that is used", "standins": "plain ash copies of the knight, for tests without creatures"}


def accelerator(word):
    """Accelerator 2 inside the editor (Tools/Development/Accelerator2): "inventory" lists every asset there is; "stage:Name" brings the files named in
    Tools/Speed/plans/Name.list.json into /Game/AOE_Staging/Name, checked against their hashes before and after. It never replaces anything."""
    import runpy
    tools, out, stamp = os.path.join(ROOT, "Tools", "Development", "Accelerator2"), os.path.join(ROOT, "Saved", "Accelerator2"), time.strftime("%Y%m%d-%H%M%S")
    os.makedirs(out, exist_ok=True)
    if word == "inventory":
        os.environ["AOE_INVENTORY_OUT"] = os.path.join(out, "inventory-%s.json" % stamp)
        runpy.run_path(os.path.join(tools, "unreal_inventory.py"), run_name="__main__")
        return "written to inventory-%s.json" % stamp
    name = word.split(":", 1)[1]
    plan, before = os.path.join(out, "%s-%s.plan.json" % (name, stamp)), list(sys.argv)
    sys.argv = ["prepare_import.py", "--list", os.path.join(ROOT, "Tools", "Speed", "plans", name + ".list.json"), "--source-root", os.path.join(ROOT, "SourceArt", "Review", name), "--batch", name, "--out", plan]
    try:
        runpy.run_path(os.path.join(tools, "prepare_import.py"), run_name="__main__")
    finally:
        sys.argv = before
    os.environ["AOE_IMPORT_PLAN"] = plan
    for apply in ("NO", "YES"):  # looked through first, and only then done
        os.environ["AOE_IMPORT_APPLY"], os.environ["AOE_IMPORT_RECEIPT"] = apply, os.path.join(out, "%s-%s-%s.json" % (name, stamp, "dry" if apply == "NO" else "applied"))
        runpy.run_path(os.path.join(tools, "unreal_stage_import.py"), run_name="__main__")
    os.environ["AOE_IMPORT_APPLY"] = "NO"
    return json.load(open(os.environ["AOE_IMPORT_RECEIPT"]))["status"]


def main():
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    order = os.path.join(ROOT, "Tools", "run_setup.txt")  # which stages to run, or "all"
    wanted = open(order).read().split() if os.path.exists(order) else sys.argv[1:]
    receipts.fresh, receipts.adopt = "--fresh" in wanted, "--adopt" in wanted
    wanted = [w for w in wanted if not w.startswith("-")]
    result = {}
    if not wanted or "all" in wanted:
        # Running everything would import every asset again, approved or not. Whoever means to replace something names it.
        note("Nothing was run. Name the stages in Tools/run_setup.txt: " + ", ".join(s.__name__ for s in STAGES if s.__name__ not in LEGACY))
        with open(os.path.join(ROOT, "SetupResult.json"), "w") as f:
            json.dump(dict(result=result, notes=notes), f, indent=1)
        return
    for stage in STAGES:
        named = "legacy:" + stage.__name__ if stage.__name__ in LEGACY else stage.__name__
        if named not in wanted:
            if stage.__name__ in wanted:
                note("%s was left out: %s. Ask for legacy:%s to run it all the same." % (stage.__name__, LEGACY[stage.__name__], stage.__name__))
            continue
        begun = time.time()
        try:
            stage()
            receipts.save()
            result[stage.__name__] = "ok in %d s: %d made, %d unchanged" % (time.time() - begun, receipts.made, receipts.kept)
            receipts.made = receipts.kept = 0
        except Exception:
            result[stage.__name__] = "FAILED: " + traceback.format_exc()[-1800:]
            unreal.log_error("AOE setup, %s: %s" % (stage.__name__, traceback.format_exc()))
        with open(os.path.join(ROOT, "SetupResult.json"), "w") as f:
            json.dump(dict(result=result, notes=notes), f, indent=1)
    for word in wanted:
        if word == "inventory" or word.startswith("stage:"):
            begun = time.time()
            try:
                result[word] = "%s, %.1f s" % (accelerator(word), time.time() - begun)
            except (Exception, SystemExit):
                result[word] = "FAILED: " + traceback.format_exc()[-1800:]
            with open(os.path.join(ROOT, "SetupResult.json"), "w") as f:
                json.dump(dict(result=result, notes=notes), f, indent=1)
    unreal.log("AOE setup finished: " + json.dumps(result)[:1500])


main()
