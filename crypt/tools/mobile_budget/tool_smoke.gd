extends SceneTree
const Profile=preload("graphics_profile.gd")
const Chunk=preload("ground_chunk_experiment.gd")
const Probe=preload("render_probe.gd")
const Inventory=preload("world_inventory.gd")
var checks:=0
func check(ok:bool,label:String)->void:
	checks+=1;assert(ok,label)
func _initialize()->void:call_deferred("run")
func run()->void:
	var viewport:=SubViewport.new();root.add_child(viewport);var env:=Environment.new()
	for tier in ["low","medium","high"]:
		var p:=Profile.apply(viewport,env,tier,"mobile",true,true)
		check(not p.is_empty() and viewport.scaling_3d_mode==Viewport.SCALING_3D_MODE_BILINEAR,"Mobile stays bilinear")
		check(not env.ssao_enabled,"SSAO unsupported Mobile")
		check(is_equal_approx(viewport.scaling_3d_scale,float(p.scale)),"exact tier scale")
		check(p.startup_shadow_atlas_plan<=2048 and not p.live_shadow_reallocation,"no live shadow changes")
	check(Profile.settings("bad","mobile").is_empty(),"invalid tier refused")
	var p:=Profile.settings("high","forward_plus",true,true);check(p.ssao and p.scale_mode==Viewport.SCALING_3D_MODE_FSR2,"explicit Forward+ only")
	var a:=Profile.ScaleAdvisor.new();check(is_equal_approx(a.window(20),1.),"no immediate oscillation");a.window(20);check(is_equal_approx(a.window(20),.95),"three persistent bad windows")
	for i in 5:a.window(12)
	check(is_equal_approx(a.scale,.975),"slow recovery")
	for i in 60:a.window(30)
	check(is_equal_approx(a.scale,.75),"bounded auto floor")
	var f:="user://mobile_budget_profile_test.json";if FileAccess.file_exists(f):DirAccess.remove_absolute(f)
	check(Profile.load_explicit(f)=="","no default opt-in");check(not Profile.save_explicit(f,"invalid"),"invalid preference rejected")
	check(Profile.save_explicit(f,"medium") and Profile.load_explicit(f)=="medium","explicit profile saved");DirAccess.remove_absolute(f)
	var world:=Node3D.new();root.add_child(world);var original:=MeshInstance3D.new();var plane:=PlaneMesh.new();plane.size=Vector2(86,96);original.mesh=plane;original.position=Vector3(0,-.045,-3);var mat:=StandardMaterial3D.new();original.material_override=mat;world.add_child(original)
	var initial:=Inventory.inspect(world);check(initial.mesh_nodes==1 and initial.unculled_source_triangles==2 and initial.unique_material_resources==1,"actual imported procedural plane inventory")
	var tiles:=Chunk.attach(original);check(not original.visible and tiles.get_child_count()==36,"optional exact 36 chunks")
	var area:=0.0;var minx:=1000.;var maxx:=-1000.;var minz:=1000.;var maxz:=-1000.
	for tile in tiles.get_children():
		var sz:Vector2=tile.mesh.size;area+=sz.x*sz.y;check(tile.material_override==mat,"same material");minx=minf(minx,tile.global_position.x-sz.x*.5);maxx=maxf(maxx,tile.global_position.x+sz.x*.5);minz=minf(minz,tile.global_position.z-sz.y*.5);maxz=maxf(maxz,tile.global_position.z+sz.y*.5)
	check(is_equal_approx(area,86.*96.) and Vector4(minx,minz,maxx,maxz).is_equal_approx(Vector4(-43,-51,43,45)),"exact area and world bounds")
	var inventory:=Inventory.inspect(world);check(inventory.mesh_nodes==36 and inventory.unculled_source_triangles==72 and inventory.unique_material_resources==1,"exact visible chunk upper bounds shared material")
	Chunk.restore(original,tiles);check(original.visible,"restore original plane")
	check(Probe.percentile([1.,2.,3.,4.],.5)==2.5,"percentile")
	var r:=await Probe.sample(viewport,self,2,2,"headless smoke");check(not r.timings_available,"headless timings unavailable, not fake zero")
	print("MOBILE BUDGET TOOL SMOKE ",checks," checks PASS");quit(0)
