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
			var target: Vector3 = g.player.position+a*3.0
			for e in g.enemies:
				if e.alive:
					target = e.position
					var delta: Vector3 = target-g.player.position
					delta.y = 0
					if delta.length_squared()>0.01:
						a = delta.normalized()
					break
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
			for e in g.enemies:
				enemies.append([e.alive,snappedf(e.hp,0.001),snappedf(e.vel.x,0.001),snappedf(e.vel.y,0.001),snappedf(e.vel.z,0.001)])
			print("TRACE "+JSON.stringify([school,charged,initial,rng_after_cast,randi(),snappedf(g.player.hp,0.001),snappedf(g.player.mana,0.001),enemies]))
			g.magic.clear()
	g.queue_free()
	await process_frame
	quit(0)
