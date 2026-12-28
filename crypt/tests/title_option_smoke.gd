extends SceneTree
## Actual new owner-reviewed logo fit, real menus/buttons and native pixels
## if explicitly run with --out. Not a new progression/class claim.
var game: Node3D
var out := ""
var checks := 0
var failures := 0
func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
	call_deferred("run")
func check(ok:bool,note:String)->void:
	checks+=1
	if ok:print("PASS: ",note)
	else:
		failures+=1
		push_error("FAIL: "+note)
func layout(label:String)->void:
	var m: Menu = game.menu
	var view: Rect2 = root.get_visible_rect()
	var logo: Rect2 = m.logo.get_global_rect()
	var sub: Rect2 = m.sub.get_global_rect()
	check(view.encloses(logo) and view.encloses(sub),label+" logo and subtitle fit")
	check(not logo.intersects(sub),label+" title and subtitle do not overlap")
	for c in m.box.get_children():
		if c is Control:
			var r:Rect2=c.get_global_rect()
			check(view.encloses(r) and not r.intersects(logo) and not r.intersects(sub),label+" actual menu control fits "+str(c.get("text")))
func shot(name:String)->void:
	if out.is_empty():return
	DirAccess.make_dir_recursive_absolute(out)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var im:=root.get_texture().get_image()
	check(not im.is_empty() and im.save_jpg(out.path_join(name+".jpg"),.94)==OK,"actual title framebuffer "+name)
func run()->void:
	game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game)
	await process_frame
	var m: Menu=game.menu
	check(m.logo.texture.resource_path.ends_with("logo_r2.png"),"actual new transparent logo texture selected")
	check(m.logo.texture.get_width()==1536 and m.logo.texture.get_height()==1024,"exact approved natural 3:2 art")
	check(m.logo.stretch_mode==TextureRect.STRETCH_KEEP_ASPECT_CENTERED,"preserve logo ratio; no stretch")
	check(m.lmat.shader.resource_path.ends_with("logo_r2.gdshader"),"old shape-specific warp not used")
	for dims in [Vector2i(1180,820),Vector2i(1024,768),Vector2i(900,640),Vector2i(768,600)]:
		root.size=dims;await process_frame;m.place();await process_frame
		m.settings(false);await process_frame;layout(str(dims)+" first")
		m.settings(true);await process_frame;layout(str(dims)+" settings")
		m.sound_settings();await process_frame;layout(str(dims)+" sound")
	root.size=Vector2i(1180,820);await process_frame;m.place();m.settings(false)
	m.fade=1.0;m._process(0.0)
	check(m.box.get_children().any(func(c):return c is Label and c.text.contains("spell access unlocked")),"test spell access explicitly disclosed")
	await shot("greyhaven_title_r2")
	m.settings(true);m._process(0.0);await shot("greyhaven_title_r2_settings")
	m.sound_settings();m._process(0.0);await shot("greyhaven_title_r2_sound")
	game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();await create_timer(.2).timeout;game.queue_free();await process_frame
	print("TITLE OPTION: ",checks," checks, ",failures," failures")
	quit(1 if failures else 0)
