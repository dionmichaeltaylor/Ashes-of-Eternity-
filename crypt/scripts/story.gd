class_name Story extends Node3D
## What happens, and in what order. Everything worth keeping is in `now`, which goes into the save.
var g: Node3D
var now := {}
var where := "greyhaven"
var spot := "home"
var offer := ""           # what the button in the middle would do
var things: Array = []    # places where that button does something
var picked := {}
var folk: Array[Folk] = []
var stock: Array[Stock] = []
var boss: Enemy
var t := 0.0              # since the current stage began
var beats: Array = []     # [time, what happens]
var elira: Folk
var tam: Folk
var group := 0
var hush := 0.0
var ring_t := 0.0
var tolls := 0
var mark_: MeshInstance3D
func make(game: Node3D) -> Story:
	g = game
	fresh()
	return self
func fresh() -> void:
	now = {stage = 0, known = [[0, 0]], done = {}, where = "greyhaven", spot = "home", el = 0}
	where = "greyhaven"
	spot = "home"
	teach()
func resume() -> void:
	var s: Dictionary = g.save.get("story", {})
	if s.is_empty():
		fresh()
		return
	now = s.duplicate(true)
	where = now.where
	spot = now.spot
	teach()
	g.player.choose(int(now.get("el", 0)))
func teach() -> void:
	g.player.known = {}
	for k in now.known:
		g.player.know(int(k[0]), int(k[1]))
	g.player.choose(int(now.get("el", 0)))
func learn(l: Array) -> void:
	var names := []
	for q in l:
		if not g.player.knows(q[0], q[1]):
			now.known.append(q)
			g.player.know(q[0], q[1])
			names.append(Magic.SPELLS[q[0]][q[1]].n)
	if not names.is_empty():
		g.hud.learn(names)
		g.sfx.play("unlock", null, -3.0)
		g.player.apart_v += 3.0
	keep()
func keep() -> void:
	if g.pilot or g.practice:
		return
	now.where = where
	now.spot = spot
	now.el = g.player.el
	g.save.story = now
	g.write_save()
func stage(n: int) -> void:
	now.stage = n
	t = 0.0
	keep()
func st() -> int:
	return int(now.stage)
func quiet() -> bool:
	return g.hud.line_t <= 0 and hush <= 0
func done(k: String) -> bool:
	return now.done.has(k)
func thing(id: String, at: Vector3, r: float, text: String, f: Callable) -> void:
	things.append({id = id, at = at, r = r, text = text, f = f})
func drop(id: String) -> void:
	things = things.filter(func(q): return q.id != id)
func use() -> void:
	if not picked.is_empty():
		var q := picked
		picked = {}
		offer = ""
		g.sfx.play("tap", null, -4.0)
		q.f.call()
## People and animals belong to a place, and go with it.
func empty() -> void:
	for f in folk:
		f.queue_free()
	for f in stock:
		f.queue_free()
	folk.clear()
	stock.clear()
	things.clear()
	beats.clear()
	elira = null
	tam = null
	boss = null
	offer = ""
	picked = {}
func entered(a: String, at: String) -> void:
	empty()
	where = a
	spot = at
	t = 0.0
	hush = 0.0
	if g.practice:
		return
	match a:
		"greyhaven": village()
		"chapel": chapel()
		"crypt":
			g.need({HuskMan = 9, HuskWoman = 9, HuskOld = 6, Burst = 3, Crusher = 2})
			g.wave = 0
			g.wait = 2.0
			g.sfx.tune("chapel", -9.0)
			g.sfx.air("", 0.0)
			g.hud.task("Survive as long as you can")
			thing("up", Vector3(0, 0, 8.2), 1.8, "Climb back up", func(): g.travel("chapel", "stair"))
	keep()
func retry() -> void:
	g.player.revive()
	g.magic.clear()
	g.fx.clear()
	g.travel(where, spot)
func person(kind: String, nm: String, at: Vector3, stops: Array, says: Array, job := "") -> Folk:
	var f := Folk.new()
	add_child(f)
	f.make(g, kind, nm, at, randf() * TAU)
	f.stops = stops
	f.says = says
	f.job = job
	folk.append(f)
	return f
func beast(kind: String, at: Vector3, r: Rect2) -> void:
	var s := Stock.new()
	add_child(s)
	s.make(g, kind, at, r)
	stock.append(s)
func band(tag: String, l: Array) -> void: # enemies already standing about
	if done(tag):
		return
	for q in l:
		for e in g.enemies:
			if not e.on and e.kind == q[0]:
				e.stand(Vector3(q[1], 0, q[2]), q[3] if q.size() > 3 else randf() * TAU, tag)
				break
func left(tag: String) -> int:
	return g.enemies.filter(func(e): return e.alive and e.hp > 0 and e.tag == tag).size()
func on_ground(x: float, h: float, z: float) -> Vector3:
	return Vector3(x, g.ground(x, z) + h, z)
func look(a: Vector3, b: Vector3, la: Vector3, lb: Vector3, n: float) -> void:
	g.film = {a = a, b = b, la = la, lb = lb, n = n, t = 0.0}
	g.player.safe = maxf(g.player.safe, n)

# ================================================================ Greyhaven
func village() -> void:
	var L: Place = g.land
	if st() >= 6: # you can come back, but not to what it was
		L.ash = 0.85
		L.burning = 1.0
		L.front = 75.0
		L.tint()
		g.need({HuskMan = 4, HuskWoman = 4, HuskOld = 2, Soldier = 4})
		band("ruin", [["HuskMan", 2.0, 3.0], ["HuskWoman", 3.4, 1.4], ["HuskOld", -4.0, 4.0], ["Soldier", -10.0, 8.0], ["Soldier", -11.4, 7.0], ["HuskMan", 9.0, -5.0], ["HuskWoman", 10.4, 4.6]])
		g.sfx.tune("chapel", -10.0)
		g.sfx.air("blaze", -9.0)
		g.hud.task("What is left of Greyhaven")
		thing("out", L.at("exit"), 2.4, "Take the chapel road", func(): g.travel("chapel", "home"))
		return
	var E := L.at("elira")
	elira = person("Elira", "Elira", E + Vector3(0.6, 0, 0.6), [], [])
	elira.yaw = 0.3
	var sad := ["Run!", "Get to the trees!"]
	person("Farmer", "Harl", Vector3(-2.0, 0, 15.5), [Vector3(-4, 0, 14.6), Vector3(1.5, 0, 17.0), Vector3(-1.5, 0, 19.0)], ["Ground's turning early this year. Smell it? Like a struck match.", "If you're for the fields, mind the wheat. Something's been lying down in it."], "hoe")
	person("Farmer", "Oswin", Vector3(9.4, 0, 12.0), [Vector3(9.0, 0, 11.4), Vector3(8.0, 0, 7.6), Vector3(10.4, 0, 14.0)], ["Three sheep down since the new moon. No teeth marks. Just opened.", "Tam went out to the far fence at noon. He's not one to miss his dinner."], "hoe")
	person("Farmer", "Bram", Vector3(-17.2, 0, 4.4), [Vector3(-17.2, 0, 4.4), Vector3(-20.6, 0, 5.2), Vector3(-12.6, 0, 5.8)], ["Barn's full to the rafters. Best harvest in ten years, and nobody's singing.", "The old horse won't go past the mill. Hasn't for a week."])
	person("Merchant", "Wend", Vector3(-1.6, 0, 0.2), [], ["Lamp oil, needles, salt. The road south's shut, so it's dear. Don't look at me, look at the road.", "That's no walking stick you've got. Keep it down when the priest's about."])
	person("Merchant", "Father Aldous", Vector3(4.4, 0, -1.8), [Vector3(5.0, 0, -2.6), Vector3(1.0, 0, -3.4), Vector3(3.6, 0, 4.8)], ["That bell is for weddings and fires. I have not had a wedding since spring.", "There is a chapel older than ours up the east road. Nobody built it that I ever heard of."])
	person("Villager", "", Vector3(3.8, 0, 2.4), [Vector3(3.4, 0, 2.6), Vector3(-4.6, 0, 5.0), Vector3(-9.0, 0, 5.4)], ["Water's gone sour. You have to let it stand.", "You look as though you slept in a fire."])
	person("Villager", "", Vector3(7.4, 0, 1.0), [Vector3(6.8, 0, 1.4), Vector3(12.0, 0, -7.0), Vector3(2.0, 0, -5.0)], ["Elira's by her door, if it's her you want. North side, past the well.", "Did you see the sky? Red all the way down, and it isn't even dusk."])
	person("Villager", "", Vector3(-10.6, 0, 9.4), [Vector3(-11.0, 0, 9.2), Vector3(-15.0, 0, 11.4), Vector3(-6.0, 0, 7.4)], ["Mind the ruts. They'll have your ankle.", "My boy says he heard singing out of the ground. I've told him to stop."])
	var R: Array = L.J.pasture
	var P := Rect2(R[0] + 0.8, R[1] + 0.8, R[2] - R[0] - 1.6, R[3] - R[1] - 1.6)
	for q in [["Cow", 8.0, -16.0], ["Cow", 13.0, -14.2], ["Sheep", 6.4, -14.0], ["Sheep", 10.4, -17.0], ["Sheep", 14.0, -17.2]]:
		beast(q[0], Vector3(q[1], 0, q[2]), P)
	for q in [[-13.4, 1.2], [-14.4, 2.6]]:
		beast("Pig", Vector3(q[0], 0, q[1]), Rect2(-15.6, -1.0, 4.0, 5.0))
	beast("Horse", Vector3(-25.4, 0, 10.0), Rect2(-27.0, 6.6, 3.6, 3.6))
	for q in [[18.0, 17.6], [24.6, 19.2]]:
		beast("Sheep", Vector3(q[0], 0, q[1]), Rect2(12.6, 21.8, 16.0, 1.2))
	thing("elira", E + Vector3(0.6, 0, 0.6), 2.4, "Speak with Elira", talk_elira)
	thing("board", L.at("board"), 1.7, "Read the board", func(): g.hud.speak("The board", "“Lost: one ewe, black face. One dog, answers to Pike. One brother.” The last line is in a different hand.", 6.0))
	thing("well", Vector3(2.4, 0, 1.4), 1.9, "Drink", func():
		g.player.hp = g.player.max_hp
		g.sfx.play("water", null, -6.0, 1.2)
		g.hud.speak("", "The water tastes of iron. It helps anyway.", 3.0))
	g.need({Soldier = 7, Chorister = 3, HuskMan = 4, HuskWoman = 3, HuskOld = 2, Crusher = 1})
	match st():
		0:
			g.hud.task("Find Elira, north of the well")
			g.sfx.tune("greyhaven", -7.0)
			g.sfx.air("dusk", -8.0)
			if spot == "home":
				look(on_ground(11.0, 2.7, -4.0), on_ground(4.5, 2.3, -3.2), Vector3(-26, 5.6, -12.5), Vector3(-26, 4.6, -11.0), 6.5)
		1:
			search()
		2, 3:
			now.stage = 1
			search()
		4, 5:
			ashfall(true)
func talk_elira() -> void:
	if st() == 0:
		stage(1)
		elira.look_at_you = 6.0
		g.hud.speak("Elira", "You came up the west road alone? Then you've seen the sky. My brother Tam went to mend the far fence and he hasn't come home.", 6.5)
		beats = [[6.8, func(): g.hud.speak("Elira", "Past the wheat, south and east. I'd go myself, but somebody has to be here if he's behind you. Take this. It was our mother's. It keeps the river off.", 7.5)], [9.0, func(): learn([[1, 0], [1, 1]])]]
		search()
	elif st() < 3:
		g.hud.speak("Elira", "The far fence. South, past the wheat. Please.")
	elif st() == 3:
		g.hud.speak("Elira", "Tam. Tam, look at me. What did you see?")
func search() -> void:
	g.hud.task("Look for Tam by the far fence, beyond the wheat")
	g.sfx.tune("greyhaven", -7.0)
	g.sfx.air("dusk", -8.0)
	var p: Vector3 = g.land.at("lost")
	tam = person("Farmer", "Tam", p, [], [])
	tam.hurt_ = true
	thing("tam", p, 2.6, "Help him up", func():
		if st() != 1:
			return
		drop("tam")
		stage(2)
		g.hud.speak("Tam", "It had a sheep's face. It stood there chewing like a sheep. Then the rest of it opened. Don't— behind you.", 6.0)
		g.hud.task("Keep Tam alive")
		beats = [[2.4, func():
			g.sfx.tune("ashfall", -13.0)
			for i in 4:
				var a := i * 1.5 + 0.4
				var e: Enemy = g.call_up(["HuskMan", "HuskWoman", "HuskMan", "HuskOld"][i], 0.25 * i, p + Vector3(cos(a), 0, sin(a)) * 4.6)
				if e:
					e.tag = "wheat"]])

# ---------------------------------------------------------------- the Ashfall
func ashfall(again := false) -> void:
	now.stage = 4
	t = 0.0
	group = 0
	spot = "elira"
	keep()
	drop("elira")
	drop("tam")
	g.hud.task("")
	if again:
		g.land.ash = 0.5
	learn([[0, 1], [0, 3]])
	beats = [[0.4, func():
		tolls = 7
		look(on_ground(11.0, 2.7, -4.0), on_ground(8.0, 2.6, -4.0), Vector3(-26, 5.0, -12), Vector3(-26, 7.5, -9), 5.0)],
		[1.6, func(): g.hud.speak("Father Aldous", "Who is ringing that? Who is ringing that?", 3.0)],
		[4.6, func():
			for f in folk:
				f.alarm = 6.0
			g.hud.speak("Elira", "That isn't the sunset.", 3.0)],
		[8.0, func():
			g.sfx.tune("ashfall", -6.0)
			g.sfx.air("blaze", -8.0)
			g.land.burning = 1.0
			g.hud.say("The Ashfall", "Hold the green", 3.4)
			g.hud.task("Hold the green while they get away")
			for s in stock:
				s.panic = 999.0
			var X: Vector3 = g.land.at("exit")
			for i in folk.size():
				var f := folk[i]
				f.hurt_ = false
				f.follow = false
				f.says = []
				g.fx.after(i * 0.35, func(): f.run_to = X + Vector3(randf_range(-0.8, 0.4), 0, randf_range(-1, 1)))],
		[9.5, wave_of_ash]]
func wave_of_ash() -> void:
	var W := [[["Soldier", 4], ["HuskMan", 2]], [["Soldier", 3], ["Chorister", 2], ["HuskWoman", 2]], [["Soldier", 3], ["Chorister", 1], ["Crusher", 1]]]
	if group >= W.size():
		return
	var ways := [Vector3(-8.5, 0, 6.6), Vector3(7.6, 0, 7.4), Vector3(-5.4, 0, -4.0), Vector3(9.0, 0, 12.0)]
	var n := 0
	for q in W[group]:
		for i in int(q[1]):
			var at: Vector3 = ways[n % ways.size()] + Vector3(randf_range(-1.4, 1.4), 0, randf_range(-1.4, 1.4))
			for e in g.enemies:
				if not e.on and e.kind == q[0]:
					if (q[0] as String).begins_with("Husk") or q[0] == "Crusher":
						e.spawn(at, 0.3 * n)
						e.tag = "ash%d" % group
					else: # these walked here
						e.stand(at, atan2(g.player.position.x - at.x, g.player.position.z - at.z), "ash%d" % group)
						e.wake()
					break
			n += 1
	g.sfx.play("roar" if group == 2 else "scream", null, -8.0, 0.8)
	if group == 1:
		g.hud.speak("A voice in the smoke", "Leave the ones who run. Bring the one who burns.", 4.0)
func flee() -> void:
	stage(5)
	spot = "elira"
	learn([[0, 2]])
	g.hud.say("Greyhaven is lost", "Take the east road", 3.0)
	g.hud.task("Get out by the east road, to the chapel")
	g.hud.speak("Tam", "The old chapel! Up the east road! We'll meet you—", 3.6)
	thing("out", g.land.at("exit"), 2.8, "Take the chapel road", leave)
func leave() -> void:
	stage(6)
	g.travel("chapel", "home")

# ================================================================ the chapel
func chapel() -> void:
	var L: Place = g.land
	g.need({HuskMan = 7, HuskWoman = 6, HuskOld = 4, Burst = 2, Stag = 2, Rootwed = 2, Chorister = 2, Choir = 1})
	g.sfx.tune("chapel", -7.0)
	g.sfx.air("wind", -8.0)
	band("wood", [["HuskWoman", 3.4, 29.0], ["HuskMan", 5.0, 27.6], ["HuskOld", 4.6, 30.0]])
	band("deer", [["Stag", 1.0, 20.0, 0.4]])
	band("court", [["HuskMan", -4.0, 6.0], ["HuskWoman", -6.2, 3.0], ["HuskOld", 3.2, 3.4], ["HuskMan", 6.0, 1.6], ["Burst", 0.4, 0.0]])
	band("nave", [["Rootwed", 0.2, -16.6, 0.0], ["HuskWoman", -2.6, -12.4], ["HuskMan", 2.8, -13.0], ["Chorister", 0.0, -22.4, 0.0]])
	band("bones", [["HuskOld", 9.6, -13.0], ["Chorister", 13.4, -15.6]])
	if not done("choir"):
		band("choir", [["Choir", 0.0, -31.0, 0.0]])
		for e in g.enemies:
			if e.on and e.kind == "Choir":
				e.post = e.position
	thing("back", L.at("exit"), 2.2, "Go back to Greyhaven", func(): g.travel("greyhaven", "exit"))
	thing("grave", L.at("epitaph"), 1.8, "Read the stone", func():
		g.hud.speak("A gravestone", "The name has been cut out, carefully. Under it: “She planted the wood herself. It has not forgiven us.”", 6.5)
		learn([[2, 0], [2, 2]]))
	thing("relic", L.at("relic"), 2.0, "Take what is in the box", func():
		g.hud.speak("The reliquary", "A finger bone in a gold ring, still warm. A label: “From the hand that lit the first storm. Do not wear it.” You wear it.", 7.0)
		now.done.relic = true
		learn([[3, 0], [3, 1], [3, 2], [3, 3]]))
	thing("stair", L.at("stair"), 1.9, "Look down the stair", func():
		if done("choir"):
			g.travel("crypt", "home")
		else:
			g.hud.speak("", "Something is moving down there. A great many things. It would be better to have more than this before you go down.", 5.0))
	if done("choir"):
		shrine_ready()
		g.hud.task("The shrine is quiet" if not done("shrine") else "The stair to the crypt is open")
	else:
		g.hud.task("Follow the track to the chapel")
func shrine_ready() -> void:
	if done("shrine"):
		return
	thing("shrine", g.land.at("shrine"), 2.8, "Put your hand on the altar", func():
		drop("shrine")
		now.done.shrine = true
		var p: Vector3 = g.land.at("orb")
		g.fx.flash(p, Color(0.70, 0.35, 1.0), 20.0, 18.0, 2.4)
		g.fx.burst("star", p, 56, {speed = 5.0, damp = 1.4, size = 0.14, life = 2.4, rad = 0.4, swirl = 1.4})
		g.fx.ring(p - Vector3(0, 2, 0), 1.0, 14.0)
		g.magic.circle(g.player.position, 3.4, Magic.TINT[4], 3.5)
		g.shake(0.6)
		g.player.hp = g.player.max_hp
		look(on_ground(2.6, 1.7, -31.2), on_ground(1.4, 1.6, -31.8), Vector3(0, 3.4, -38), Vector3(0, 4.6, -39), 6.0)
		g.hud.speak("The shrine", "Seven hollows are cut behind the altar, each the shape of a person sitting. Six are worn smooth. The seventh has been broken out with a hammer, from the inside.", 9.0)
		beats = [[3.0, func(): learn([[4, 0], [4, 1], [4, 2], [4, 3]])], [10.0, func(): g.hud.say("The light changes hands", "This is as far as the road goes, for now. The crypt below is open.", 6.0)]]
		t = 0.0
		g.hud.task("The stair to the crypt is open"))
func killed(e: Enemy) -> void:
	if e.tag == "" or g.practice:
		return
	if left(e.tag) > 0:
		return
	var k := e.tag
	if not k.begins_with("ash"):
		now.done[k] = true
	match k:
		"wheat":
			stage(3)
			tam.hurt_ = false
			tam.follow = true
			g.sfx.tune("greyhaven", -9.0)
			g.hud.task("Bring Tam home to Elira")
			g.hud.speak("Tam", "I can walk. I can walk. Just don't let go of that light.", 4.0)
		"ash0", "ash1", "ash2":
			group += 1
			if group < 3:
				g.fx.after(2.0, wave_of_ash)
			else:
				g.fx.after(1.2, flee)
		"court":
			spot = "door"
			learn([[1, 2], [1, 3]])
			g.hud.task("Go in")
		"nave":
			learn([[2, 1], [2, 3]])
			g.hud.task("Something is singing behind the far arch")
		"choir":
			boss = null
			spot = "door"
			g.sfx.tune("chapel", -7.0)
			g.player.hp = g.player.max_hp
			g.hud.say("The Choir is silent", "", 3.4)
			g.hud.task("Go to the altar")
			for o in g.enemies:
				if o.alive and o.tag == "":
					o.die(Vector3.UP)
			shrine_ready()
	keep()
func tick(dt: float) -> void:
	t += dt
	hush -= dt
	for f in folk:
		f.tick(dt)
	for f in stock:
		f.tick(dt)
	if tolls > 0:
		ring_t -= dt
		if ring_t <= 0.0:
			ring_t = 1.9
			tolls -= 1
			g.sfx.play("bell", null, -4.0, 1.0)
	while not beats.is_empty() and t >= beats[0][0]:
		var b: Array = beats.pop_front()
		(b[1] as Callable).call()
	var P: Vector3 = g.player.position
	picked = {}
	if not g.player.dead and g.film.is_empty() and g.going.is_empty():
		var bd := 99.0
		for q in things:
			var d := Vector2(q.at.x - P.x, q.at.z - P.z).length()
			if d < q.r and d < bd:
				bd = d
				picked = q
	offer = picked.get("text", "")
	if g.practice:
		return
	if where == "greyhaven" and g.land:
		var L: Place = g.land
		if st() == 3 and elira and Vector2(elira.position.x - P.x, elira.position.z - P.z).length() < 7.0:
			ashfall()
		if st() in [4, 5]:
			var a := clampf(L.ash + dt * 0.045, 0.0, 0.92)
			L.ash = a
			if L.burning > 0.0:
				L.front = minf(L.front + dt * 1.15, 62.0)
			L.tint()
		if st() == 5 and t > 4.0 and g.enemies.filter(func(e): return e.alive).size() < 5 and fposmod(t, 3.0) < dt: # they keep coming
			var at := P + Vector3(randf_range(-9, -6), 0, randf_range(-3, 3))
			if not g.blocked(at):
				g.call_up(["HuskMan", "HuskWoman", "HuskOld"].pick_random(), 0.1, at)
	if where == "chapel" and boss == null and not done("choir") and P.z < -26.4 and absf(P.x) < 6.6:
		for e in g.enemies:
			if e.alive and e.kind == "Choir":
				boss = e
				e.wake()
				e.cool = 2.2
				g.sfx.tune("boss", -4.0)
				g.hud.say("The Choir of One", "", 3.0)
				g.hud.task("")
				spot = "door"
				keep()
