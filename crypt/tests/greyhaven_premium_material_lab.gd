extends SceneTree
## Local lightweight native diagnostic: real authored tavern, adjacent home, well, exact production ground and material code.
## Omits the rest of Greyhaven and characters/HUD; not a gameplay screenshot.
var out := ""
func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.trim_prefix("--out=")
	call_deferred("run")
func run() -> void:
	seed(812321)
	assert(not out.is_empty())
	DirAccess.make_dir_recursive_absolute(out)
	RenderingServer.render_loop_enabled = false
	var world := GreyhavenWorld.new()
	root.add_child(world)
	world.data = JSON.parse_string(FileAccess.get_file_as_string("res://art/greyhaven/greyhaven.json"))
	world._create_environment()
	world._create_ground()
	world._build_landmark_lights()
	world._build_asset("tavern")
	for item in world.data.town_r4.homes:
		if item.id=="homed_tavern_row":
			var home := world._build_asset(String(item.asset),String(item.id))
			home.transform = world._placement_transform(item)
	world._build_asset("well")
	world.set_liberated(true)
	world.set_quality(2)
	var cam := Camera3D.new()
	cam.fov=36.0
	cam.near=.5
	cam.far=160.0
	root.add_child(cam)
	cam.make_current()
	root.msaa_3d=Viewport.MSAA_2X
	root.scaling_3d_scale=1.0
	var pt := Vector3(-12.8,0,-15)
	cam.position = pt + Vector3(0,0.9,0) + Vector3(0,sin(.96),cos(.96))*18.0
	cam.rotation = Vector3(-.96,0,0)
	RenderingServer.render_loop_enabled = true
	print("PBR LAB: actual authored tavern/home meshes, world ground, camera. rendering legacy=",not world.premium_pbr)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	assert(image.get_width()==1180 and image.get_height()==820)
	assert(image.save_jpg(out.path_join("tavern_material_lab.jpg"),.94)==OK)
	print("PBR MATERIAL LAB NATIVE PASS")
	quit(0)
