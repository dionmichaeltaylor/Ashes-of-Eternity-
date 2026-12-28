extends SceneTree
## Same code runs on exact approved 0.3.1 and selective VFX candidate.
## The native functions execute with identical seeds and manually stepped timers.
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g: Node3D = load("res://main.tscn").instantiate()
	g.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(g)
	await process_frame
	for school in [0,1,2,3]:
		for charged in [false,true]:
			seed(7)
			g.begin_campaign(4)
			await process_frame
			g.player.god = true
			g.player.position = g.siege.location()+Vector3(0,0,4)
			g.player.reset_combat()
			g.player.choose(school)
			g.save.gore = false
			var a := Vector3.FORWARD
			for dir_ in [Vector3.FORWARD,Vector3.BACK,Vector3.LEFT,Vector3.RIGHT]:
				var end: Vector3 = g.player.position+dir_*4.0
				if not g.blocked(end) and g.clear_attack_line(g.player.position,end):
					a = dir_
					break
			var actors: Array = []
			for j in 2:
				var e: Enemy = g.enemies[j]
				var point: Vector3 = g.player.position+a*(2.1+1.5*j)
				point.y = g.ground(point.x,point.z)
				e.spawn(point,0.0)
				e.position = point
				e.state = "chase"
				e.time = 0.0
				e.hp = 300.0
				actors.append(e)
			if not actors.all(func(e):return e.alive):
				push_error("FAIL: active enemy fixture unavailable")
				quit(1)
				return
			var target: Vector3 = actors[0].position
			seed(41799+school)
			if charged:
				g.magic.special(g.player,target,a,1.0)
			else:
				g.magic.basic(g.player,a,"thrust")
			var initial := []
			for q in g.magic.shots:
				initial.append([q.k, snappedf(q.dmg,0.001), snappedf(q.v.length(),0.001), snappedf(q.life,0.001), snappedf(q.t,0.001)])
			var rng_after_cast := randi()
			for i in 100:
				g.magic.tick(0.02)
				g.fx.tick(0.02)
			var enemies := []
			for e in actors:
				enemies.append([e.alive,snappedf(e.hp,0.001),snappedf(e.vel.x,0.001),snappedf(e.vel.y,0.001),snappedf(e.vel.z,0.001)])
			print("TRACE "+JSON.stringify([school,charged,initial,rng_after_cast,randi(),snappedf(g.player.hp,0.001),snappedf(g.player.mana,0.001),enemies]))
			g.magic.clear()
	g.queue_free()
	await process_frame
	quit(0)
