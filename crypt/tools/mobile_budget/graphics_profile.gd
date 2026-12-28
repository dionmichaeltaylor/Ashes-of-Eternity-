extends RefCounted
## Opt-in developer profile; not autoloaded and never changes existing game
## settings, default, shadow atlas or render scale unless explicitly called.
const TIERS := ["low","medium","high"]
const SCALES := [0.65,0.80,1.0]
const SHADOW_ATLAS_PLAN := [1024,2048,2048]
static func settings(tier:String,renderer:String,forward_ssao:bool=false,forward_fsr2:bool=false)->Dictionary:
	var i:=TIERS.find(tier)
	if i<0:return {}
	var forward:=renderer=="forward_plus"
	return {"tier":tier,"renderer":renderer,"scale":SCALES[i],"scale_mode":Viewport.SCALING_3D_MODE_FSR2 if forward and forward_fsr2 and i>0 else Viewport.SCALING_3D_MODE_BILINEAR,"msaa":Viewport.MSAA_DISABLED if i==0 else Viewport.MSAA_2X,"glow":i>0,"ssao":forward and forward_ssao and i==2,"startup_shadow_atlas_plan":SHADOW_ATLAS_PLAN[i],"live_shadow_reallocation":false}
static func apply(viewport:Viewport,environment:Environment,tier:String,renderer:String,forward_ssao:bool=false,forward_fsr2:bool=false)->Dictionary:
	var p:=settings(tier,renderer,forward_ssao,forward_fsr2)
	if p.is_empty():return {}
	viewport.scaling_3d_mode=int(p.scale_mode);viewport.scaling_3d_scale=float(p.scale);viewport.msaa_3d=int(p.msaa)
	if environment:
		environment.glow_enabled=p.glow
		environment.ssao_enabled=p.ssao
	# Shadow atlas plans deliberately NOT applied live. Device profiling first.
	return p
static func save_explicit(path:String,tier:String)->bool:
	if not tier in TIERS:return false
	var f:=FileAccess.open(path,FileAccess.WRITE)
	if f==null:return false
	f.store_string(JSON.stringify({"schema":1,"explicit_opt_in":true,"tier":tier}));f.close();return true
static func load_explicit(path:String)->String:
	if not FileAccess.file_exists(path):return ""
	var p:Variant=JSON.parse_string(FileAccess.get_file_as_string(path))
	if p is Dictionary and p.get("schema",0)==1 and p.get("explicit_opt_in",false)==true and p.get("tier","") in TIERS:return p.tier
	return ""
# Optional offline/controller recommendation, never automatically invoked.
# Three bad windows step down; five clearly good windows step up. No shadow
# reallocation, and no auto scale below .75. Explicit low .65 remains manual.
class ScaleAdvisor:
	var scale:=1.0
	var cap:=1.0
	var bad:=0
	var good:=0
	func _init(start:=1.0,ceiling:=1.0)->void:
		cap=clampf(ceiling,.75,1.0);scale=clampf(start,.75,cap)
	func window(p95_ms:float)->float:
		if not is_finite(p95_ms) or p95_ms<=0:return scale
		if p95_ms>18.5:
			bad+=1;good=0
			if bad>=3:scale=maxf(.75,scale-.05);bad=0
		elif p95_ms<14.5:
			good+=1;bad=0
			if good>=5:scale=minf(cap,scale+.025);good=0
		else:bad=0;good=0
		return scale
