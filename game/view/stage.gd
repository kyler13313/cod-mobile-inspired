class_name Stage
extends Node3D
## Picture and sound of a running match. Listens to the simulation and never changes it.

const STEPS := {"metal": "metal", "wood": "wood", "dirt": "dirt", "snow": "snow", "water": "water"}
const LOUD := {"pistol": 9.0, "smg": 10.0, "shotgun": 14.0, "sniper": 18.0, "launcher": 15.0, "lmg": 14.0}

var m: Match
var c: Controls
var look: MapLook
var fx: Fx
var view: PlayerView
var objects: Objects
var panes := Panes.new()
var papers := Papers.new()
var bodies: Dictionary[int, BodyView] = {}
var infected: Dictionary[int, ZedView] = {}
var shells := {}  ## projectile id -> [node, flight]
var dark := 0.0  ## seconds of flash blindness left, read by the HUD
var _frame := 0
var _phase := 0.0  ## how far the player's reload was last frame
var _cycled := true
var _beat := 0.0
var _hot := 0.0  ## how hot the player's barrel is, 0..1
var _since := 9.0  ## seconds since the player's last shot
var _wisp := 0.0
var _trail := 0.0


static func create(match_: Match, controls: Controls) -> Stage:
	var s := Stage.new()
	s.name = "Stage"
	s.m = match_
	s.c = controls
	return s


func _ready() -> void:
	var q: int = Settings.v.quality
	look = MapLook.dress(m.map, q)
	add_child(look)
	fx = Fx.new()
	add_child(fx)
	fx.setup(m.map.field, q)
	for v: Array in MapLook.VENTS.get(m.cfg.map, []):
		fx.vents.append([Vector3(v[0], v[2], -v[1]), v[3], v[4], randf() * 2.0])
	get_tree().create_timer(0.5).timeout.connect(func() -> void:  # once the floor can be felt
		if is_instance_valid(fx):
			for f: Array in MapLook.FIRES.get(m.cfg.map, []):
				fx.fire(Vector3(f[0], f[2], -f[1]), f[3]))
	for l: Dictionary in m.map.look.lamps:
		if float(l.flicker) == 1.0:
			fx.broken.append(Vector3(l.pos[0], l.pos[1], l.pos[2]))
	add_child(panes)
	panes.setup(m.map, fx)
	add_child(papers)
	papers.setup(m.cfg.map, m.map.field)
	view = PlayerView.new()
	add_child(view)
	view.setup(m, c, m.map.field)
	objects = Objects.new()
	objects.setup(m, self)
	add_child(objects)
	for id: int in m.actors:
		_body(id)
	m.presented.connect(_on)
	Sfx.world = get_world_3d()
	Sfx.ambience("amb_" + m.map.ambience)


func _exit_tree() -> void:
	Sfx.world = null
	ZedView.clear_pool()
	Sfx.ambience("")


## Which uniform somebody wears. Without teams, everyone else is on the other side.
func side(a: Actor) -> String:
	if m.rules().teams == 2:
		return "vesper" if a.team == 1 else "halcyon"
	return "vesper" if m.horde or a.id == m.local_id else "halcyon"


func _body(id: int) -> BodyView:
	var a := m.actors[id]
	var b: BodyView = bodies.get(id)
	if b and b.faction == side(a) and b.a == a:
		return b
	if b:
		b.queue_free()
	b = BodyView.new()
	add_child(b)
	b.setup(a, side(a))
	b.visible = false
	bodies[id] = b
	if id == m.local_id:
		view.vm.setup(a, side(a))
	return b


func _process(dt: float) -> void:
	_frame += 1
	dark = maxf(dark - dt, 0.0)
	var me := m.me()
	if me and not bodies.has(m.local_id):
		_body(m.local_id)
	view.update(dt)
	var eye := view.cam.global_position
	Sfx.ear = eye
	var f := Engine.get_physics_interpolation_fraction()
	for id: int in bodies.keys():
		var b := bodies[id]
		if not m.actors.has(id):
			b.queue_free()
			bodies.erase(id)
			continue
		var o := m.actors[id]
		b.visible = (o.alive() and id != m.local_id) or (b.dead and b.dead_t < 20.0)
		b.wait += dt
		if not b.visible:
			continue
		var p := o.prev_pos.lerp(o.global_position, f)
		var d := p.distance_to(eye)
		var seen := view.cam.is_position_in_frustum(p + Vector3.UP) or d < 4.0
		var every := (1 if d < 24.0 else (2 if d < 45.0 else 3)) if seen else 6
		if (_frame + id) % every == 0:
			b.update(b.wait, p, m.map.field, eye)
			b.wait = 0.0
		else:
			b.global_position = p
	if m.horde:
		_infected(dt, f, eye)
	_fly(dt)
	_air(dt, eye)
	if me and me.alive():
		_hands(me)
		if me.hp < 36.0:
			_beat -= dt
			if _beat <= 0.0:
				_beat = 0.9
				Sfx.flat("heartbeat", -4.0)


func _infected(dt: float, f: float, eye: Vector3) -> void:
	for id: int in m.horde.zeds:
		if not infected.has(id):
			infected[id] = ZedView.create(self, m.horde.zeds[id])
			if m.horde.zeds[id].state == Horde.S.RISE and m.horde.zeds[id].pos.distance_to(eye) < 40.0:
				_unearth(m.horde.zeds[id].pos)
	for id: int in infected.keys():
		var v := infected[id]
		if v.finished:
			v.retire()
			infected.erase(id)
			continue
		if not m.horde.zeds.has(id) and not v.dying:
			v.die(Vector3.ZERO, false)
		v.wait += dt
		var d := v.global_position.distance_to(eye)
		var seen := view.cam.is_position_in_frustum(v.global_position + Vector3.UP) or d < 4.0
		var every := (1 if d < 14.0 else (2 if d < 28.0 else 3)) if seen else 6
		if (_frame + id) % every == 0:
			v.update(v.wait, f, m.map.field)
			v.wait = 0.0


## The ground opens: clods, dust, and what was under it follows.
func _unearth(at: Vector3) -> void:
	var kind := surface(at)
	if kind in ["metal", "wood"]:
		kind = "concrete"
	for i in 3:
		get_tree().create_timer(0.15 + 0.4 * i).timeout.connect(func() -> void:
			if is_instance_valid(fx):
				var p := at + Vector3(randf_range(-0.35, 0.35), 0.03, randf_range(-0.35, 0.35))
				var s: Array = Fx.STUFF[kind]
				fx.spawn(Fx.JET, p, Vector3.UP, [0.6, 1.7], 1.0, Color(fx._lit(p + Vector3.UP) * (s[0] as Color), 0.85))
				fx.chips(p, Vector3.UP, kind, 3 + 4 * fx.quality, 3.4, 0.034))


## What moving bodies do to the air and the ground: a smoking barrel, dust behind a slide, breath in the cold.
func _air(dt: float, eye: Vector3) -> void:
	_since += dt
	_hot = maxf(_hot - dt * 0.22, 0.0)
	_wisp -= dt
	if _hot > 0.30 and _since > 0.14 and _wisp < 0.0 and not c.scoped and m.me() and m.me().alive():
		_wisp = 0.05
		fx.barrel(view.vm.muzzle(view.cam), _hot)
	_trail -= dt
	if _trail > 0.0:
		return
	_trail = 0.07 if fx.quality > 0 else 0.13
	var cold: bool = float(m.map.look.env.get("snowfall", 0.0)) > 0.0
	for id: int in m.actors:
		var a := m.actors[id]
		if not a.alive() or a.global_position.distance_squared_to(eye) > 900.0:
			continue
		if a.move in [Actor.Move.SLIDE, Actor.Move.ROLL]:
			fx.scuff(a.global_position, surface(a.global_position), 0.35, a.velocity * 0.4)
		elif cold and a.global_position.distance_squared_to(eye) < 260.0:
			var hard := a.move in [Actor.Move.SPRINT, Actor.Move.TAC]
			if fmod(Time.get_ticks_msec() * 0.001 + id * 0.77, 1.3 if hard else 3.1) < _trail:
				fx.breath(a.eye_pos() + a.aim_dir() * (0.42 if id == m.local_id else 0.16) - Vector3(0, 0.13, 0), a.aim_dir())


## Sounds of the player's own weapon handling, in step with the animation.
func _hands(me: Actor) -> void:
	var g := me.gun
	var w: Dictionary = g.stats
	if g.state == Arsenal.RELOAD:
		var t := g.phase()
		if t < _phase:
			_phase = 0.0
		var cues := [[0.58, "shell_in"]] if w.style == "shell" else [[0.20, "mag_out"], [0.66, "mag_in"]]
		if g.item().ammo <= 0 and w.style not in ["shell", "revolver", "launcher", "cell"]:
			cues = [[0.17, "mag_out"], [0.56, "mag_in"], [0.76, "bolt"]]
		for q: Array in cues:
			if _phase < q[0] and t >= q[0]:
				Sfx.flat(q[1], -5.0)
		_phase = t
	else:
		_phase = 0.0
	if w.get("fire", "") in ["pump", "bolt"]:
		var since := view.vm._shot_t
		if since < 0.1:
			_cycled = false
		elif not _cycled and since > w.interval * 0.36:
			_cycled = true
			Sfx.flat("pump" if w.fire == "pump" else "bolt", -4.0)


func surface(p: Vector3) -> String:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.35, 0), p - Vector3(0, 0.6, 0), 1))
	return m.map.surface_of(hit) if hit else "concrete"


func _buzz(ms: int, strength := 0.5) -> void:
	if Settings.v.haptics:
		Input.vibrate_handheld(ms, strength)


func _jolt(at: Vector3, reach: float, power: float) -> void:
	var d := view.cam.global_position.distance_to(at)
	if d < reach:
		view.shake(power * (1.0 - d / reach))
		_buzz(90, 1.0 - d / reach)


# ---------------------------------------------------------------- events

func _on(ev: int, args: Array) -> void:
	match ev:
		Match.Ev.SHOT:
			_shot(args)
		Match.Ev.HURT:
			view.flinch(args[0])
			view.shake(clampf(float(args[1]) / 90.0, 0.12, 0.6))
			Sfx.flat("hurt", -3.0)
			_buzz(45, 0.7)
		Match.Ev.KILL:
			var v: int = args[0]
			if bodies.has(v):
				bodies[v].die(args[4] if args.size() > 4 and args[4] is Vector3 else Vector3.ZERO, args[3])
				var b := bodies[v]
				get_tree().create_timer(1.3).timeout.connect(func() -> void:
					if is_instance_valid(b) and is_instance_valid(fx) and b.dead:
						fx.pool(b.global_position))
				Sfx.at("death", m.actors[v].global_position, -3.0, 4.0, 30.0)
			if v == m.local_id:
				view.killer = args[1]
				c.using = false
		Match.Ev.SPAWN:
			var id: int = args[0]
			if not m.actors.has(id):
				return
			var b := _body(id)
			b.revive()
			if id == m.local_id:
				c.reset(args[2])
				view.reborn(m.actors[id])
				dark = 0.0
		Match.Ev.LOADOUT:
			if args[0] == m.local_id:
				c.slot = args[2]
		Match.Ev.GUN:
			_gun(args[0], args[1])
		Match.Ev.SOUND:
			_sound(args[0], args[1], args[2])
		Match.Ev.MELEE:
			var a: Actor = m.actors.get(args[0])
			if a:
				Sfx.at("knife_hit" if args[1] else "swing", a.eye_pos(), 0.0, 4.0, 18.0)
				if args[1]:
					fx.blood(a.eye_pos() + a.aim_dir() * 1.1, -a.aim_dir(), a.aim_dir(), 1.25)
		Match.Ev.PROJ:
			_launch(args)
		Match.Ev.BOOM:
			_boom(args[0], args[1], args[2])
		Match.Ev.FLASH:
			dark = args[0]
			Sfx.flat("ring", -6.0)
		Match.Ev.SAY:
			var me := m.me()
			if args[1] == -1 or (me and me.team == args[1]):
				Sfx.say(args[0], args[0] in ["round_won", "round_lost", "boss", "egg_done"])
		Match.Ev.ZHIT:
			fx.blood(args[1], Vector3.UP)
			if infected.has(args[0]):
				infected[args[0]].hit()
		Match.Ev.ZDIE:
			if infected.has(args[0]):
				infected[args[0]].die(args[1], args[2], args[3] if args.size() > 3 else false)
		Match.Ev.ZEV:
			if infected.has(args[0]):
				infected[args[0]].act(args[1])
				if args[1] == "slam":
					var p := infected[args[0]].global_position
					var ground := surface(p)
					for i in 10:
						var d := Vector3(cos(i * TAU / 10.0), 0.12, sin(i * TAU / 10.0))
						fx.spawn(Fx.SMOKE, p + d * 0.7, d * randf_range(5.0, 8.0), [0.5, 2.3], randf_range(0.9, 1.5), Color(fx._lit(p + Vector3.UP) * Color(0.8, 0.75, 0.68), 0.7), 0.0, 3.0, 0.0, randf_range(-0.3, 0.3))
					fx.spawn(Fx.RING, p + Vector3(0, 0.06, 0), Vector3.UP, [0.8, 8.0], 0.35, Color(fx._lit(p + Vector3.UP) * 1.2, 0.4))
					fx.spawn(Fx.JET, p, Vector3.UP, [1.0, 2.6], 1.0, Color(fx._lit(p + Vector3.UP) * Color(0.8, 0.75, 0.68), 0.8))
					fx.chips(p + Vector3(0, 0.05, 0), Vector3.UP, ground, 6 + 8 * fx.quality, 4.5, 0.04)
					_jolt(p, 14.0, 0.8)
		Match.Ev.FX:
			_effect(args)
		Match.Ev.GLASS:
			panes.hit(args[0], args[1], args[2], args[3])
			if args[2] != Vector3.ZERO:
				if args[3] > 0.0:
					Sfx.at("hit_glass", args[1], 0.0, 5.0, 40.0)
				else:
					Sfx.at("shatter", args[1], 2.0, 8.0, 70.0)
					_jolt(args[1], 3.0, 0.3)


func _shot(args: Array) -> void:
	var a: Actor = m.actors.get(args[0])
	if a == null:
		return
	var id: String = Data.weapon_ids[clampi(args[1], 0, Data.weapon_ids.size() - 1)]
	if not Data.weapons.has(id):
		return
	var w: Dictionary = Data.weapons[id]
	var silent: bool = args[3]
	var mine := a.id == m.local_id
	var ends: Array = args[2]
	var from := a.eye_pos()
	var dir := a.aim_dir()
	var n: String = "fire_silent" if silent else "fire_" + w.sound
	if mine:
		_since = 0.0
		if not silent:
			_hot = minf(_hot + {"pistol": 0.07, "shotgun": 0.22, "sniper": 0.5, "launcher": 0.8}.get(w.class, 0.05), 1.0)
		from = view.vm.muzzle(view.cam)
		if not c.scoped:
			fx.muzzle(from, dir, w, silent, true)
			if w.fire in ["auto", "semi"] and w.style not in ["revolver", "launcher", "cell"]:
				fx.casing(view.vm.eject_point(view.cam), view.cam.global_basis.x, false)
			elif w.fire == "pump":
				fx.casing(view.vm.eject_point(view.cam), view.cam.global_basis.x, true)
		Sfx.flat(n, -3.0)
		_buzz(int(14 + 10 * w.kick), clampf(0.28 + 0.22 * w.kick, 0.3, 1.0))
	else:
		var b: BodyView = bodies.get(a.id)
		if b:
			from = b.muzzle()
			b.fired()
		var d := from.distance_to(Sfx.ear)
		if d < 60.0:
			fx.muzzle(from, dir, w, silent, false)
			if d < 14.0 and w.fire in ["auto", "semi", "pump"] and w.style not in ["revolver", "launcher", "cell"]:
				fx.casing(from - dir * 0.45, dir.cross(Vector3.UP), w.fire == "pump")
		if silent:
			Sfx.at(n, from, -4.0, 4.0, 30.0)
		elif d > 48.0 and Sfx.has("fire_far"):
			Sfx.at("fire_far", from, 0.0, 22.0, 170.0, 1.0, false)
		else:
			Sfx.at(n, from, 0.0, LOUD.get(w.class, 12.0), 120.0)
	if w.class == "launcher":  # what leaves the tube at the back
		for i in 5:
			fx.spawn(Fx.SMOKE, from - dir * 1.1, -dir * randf_range(2.0, 7.0) + Fx._rand() * 0.6, [0.3, 2.0], randf_range(0.9, 1.6), Color(fx._lit(from), 0.5), -0.1, 2.4, 0.0, randf_range(-0.3, 0.3))
	var near := INF
	for i in ends.size():
		var e: Array = ends[i]
		var p: Vector3 = e[0]
		if w.class != "wonder" and w.class != "launcher" and i < 3 and not (mine and c.scoped):
			if not silent or mine:
				fx.tracer(from, p)
		if p.distance_to(Sfx.ear) < 45.0:
			fx.impact(p, e[1], e[2], (p - from).normalized())
			if i == 0 and e[2]:
				Sfx.at("hit_" + ("flesh" if e[2] == "flesh" else (e[2] if Sfx.has("hit_" + str(e[2])) else "concrete")), p, -4.0, 3.0, 26.0)
		if not mine:
			near = minf(near, Geometry3D.get_closest_point_to_segment(Sfx.ear, from, p).distance_to(Sfx.ear))
	if near < 1.7:
		Sfx.flat("whiz", -5.0)


func _gun(id: int, what: String) -> void:
	var a: Actor = m.actors.get(id)
	if a == null:
		return
	if id == m.local_id:
		match what:
			"raise": Sfx.flat("raise", -8.0)
			"swap": Sfx.flat("swap", -8.0)
			"dry": Sfx.flat("dry", -6.0)
			"throw": Sfx.flat("pin", -6.0)
	elif what == "reload":
		Sfx.at("mag_in", a.global_position + Vector3(0, 1.2, 0), -6.0, 3.0, 16.0)


func _sound(what: String, p: Vector3, id: int) -> void:
	var a: Actor = m.actors.get(id)
	var mine := id == m.local_id
	match what:
		"step":
			var low := a != null and a.stance != Actor.STAND
			var ground := surface(p)
			var n: String = "step_" + STEPS.get(ground, "concrete")
			if a and p.distance_squared_to(Sfx.ear) < 500.0:
				var v := Vector3(a.velocity.x, 0, a.velocity.z)
				if ground in ["snow", "dirt", "water"] and not low:
					fx.scuff(p, ground, 0.10 if v.length() < 6.0 else 0.25, v)
				elif ground not in ["metal", "wood"] and fx.quality > 0 and float(m.map.look.env.get("rain", 0.0)) > 0.0 and v.length() > 3.0 and not fx._ray(p + Vector3.UP, p + Vector3(0, 30, 0)):
					fx.splash(p, 0.22)  # wet asphalt under an open sky
			if mine:
				Sfx.flat(n, -20.0 if low else -13.0)
			else:
				var foe := a != null and m.me() != null and m.hostile(m.me(), a)
				Sfx.at(n, p, (-14.0 if low else 0.0) + (0.0 if foe else -7.0), 3.5, 24.0)
		"land":
			fx.scuff(p, surface(p), 0.8)
			if mine:
				view.land(6.0)
				Sfx.flat("land", -9.0)
			else:
				Sfx.at("land", p, -3.0, 3.5, 24.0)
		_:
			if what == "beep":
				objects.blink()
			if mine and what != "beep":
				Sfx.flat(what, -9.0)
			else:
				Sfx.at(what, p, 0.0, 6.0 if what == "beep" else 3.5, 40.0 if what == "beep" else 20.0)


func _launch(args: Array) -> void:
	var kind: String = args[1]
	var n: Node3D
	if kind == "rocket":
		var w := Models.weapon("anvil")
		n = w.find_child("mag", true, false)
		n.owner = null
		n.get_parent().remove_child(n)
		w.queue_free()
	else:
		n = Models.gear(kind)
	add_child(n)
	n.global_position = args[2]
	for g: GeometryInstance3D in n.find_children("*", "GeometryInstance3D", true, false) + ([n] if n is GeometryInstance3D else []):
		var s := m.map.field.sample(args[2])
		for i in 3:
			g.set_instance_shader_parameter(["sh_r", "sh_g", "sh_b"][i], s[i])
	shells[args[0]] = [n, {"kind": kind, "pos": args[2], "vel": args[3], "g": args[4], "rest": false}, Vector3(randf_range(-9, 9), randf_range(-5, 5), randf_range(-9, 9))]
	if kind != "rocket":
		Sfx.at("throw", args[2], -4.0, 3.0, 16.0)


func _fly(dt: float) -> void:
	for id: int in shells.keys():
		var s: Array = shells[id]
		var n: Node3D = s[0]
		var p: Dictionary = s[1]
		if p.get("stuck", false):
			continue
		if m.fly(p, dt) and p.kind in ["frag", "smoke", "flash"] and p.vel.length() > 1.3:
			fx.scuff(p.pos, surface(p.pos), 0.05)
			Sfx.at("clink", p.pos, -4.0, 4.0, 26.0)
			s[2] *= 0.6
		n.global_position = p.pos
		if p.kind == "rocket":
			n.look_at(p.pos + p.vel, Vector3.UP)
			var back: Vector3 = -p.vel.normalized()
			fx.spawn(Fx.SMOKE, p.pos + back * 0.4, back * 1.5 + Fx._rand() * 0.25, [0.22, 1.5], randf_range(1.3, 2.0), Color(fx._lit(p.pos) * 1.1, 0.62), -0.12, 1.4, 0.0, randf_range(-0.4, 0.4))
			fx.spawn(Fx.FLARE, p.pos + back * 0.2, back * 0.01, [0.9, 0.9], 0.05, Color(1.0, 0.8, 0.55))
			fx.spawn(Fx.GLOW, p.pos + back * 0.3, Vector3.ZERO, [1.1, 0.5], 0.05, Color(1.0, 0.6, 0.3, 1.6))
		elif p.kind == "knife":
			n.global_basis = Basis.looking_at(p.vel.normalized()) * Basis(Vector3.RIGHT, -Time.get_ticks_msec() * 0.03)
		elif not p.rest:
			n.rotation += s[2] * dt


func _boom(id: int, kind: String, at: Vector3) -> void:
	var s: Array = shells.get(id, [])
	if s:
		if kind == "knife":
			s[1].stuck = true
			s[0].global_position = at
			get_tree().create_timer(6.0).timeout.connect(s[0].queue_free)
		else:
			s[0].queue_free()
		shells.erase(id)
	match kind:
		"frag", "rocket", "charge":
			var big := 2.2 if kind == "charge" else 1.0
			fx.explosion(at, big, surface(at + Vector3(0, 0.2, 0)))
			if at.distance_to(Sfx.ear) < 50.0:
				Sfx.at("boom", at + Vector3(0, 0.5, 0), 2.0, 20.0, 160.0)
			else:
				Sfx.at("boom_far", at, 2.0, 40.0, 260.0, 1.0, false)
			_jolt(at, 22.0 * big, 1.0)
		"smoke":
			fx.smoke_screen(at, 11.0)
			Sfx.at("smoke_pop", at, 0.0, 6.0, 40.0)
		"flash":
			fx.stun(at)
			Sfx.at("flashbang", at, 0.0, 14.0, 110.0)
			_jolt(at, 10.0, 0.5)
		"knife":
			fx.sparks(at, Vector3.UP, 6, 3.0)
			Sfx.at("hit_metal", at, -4.0, 4.0, 24.0)


func _effect(args: Array) -> void:
	var at: Vector3 = args[1]
	match args[0]:
		"arc":
			fx.arc(at, args[2])
			Sfx.at("arc", at, 0.0, 9.0, 60.0)
		"gas":
			var sick := Color(0.20, 0.225, 0.10) * (fx._lit(at + Vector3.UP).get_luminance() * 0.8 + 0.04)
			var low := Fx._low(fx._ground(at + Vector3.UP * 0.3))
			fx.spawn(Fx.JET, at, Vector3.UP, [1.0, 3.2], 1.1, Color(sick, 0.7))
			for i in 7 + 4 * fx.quality:  # heavier than air: it spreads along the floor
				fx.spawn(Fx.SMOKE, at + Vector3.UP * 0.7, Vector3(randf_range(-4, 4), randf_range(-0.2, 1.2), randf_range(-4, 4)), [0.5, randf_range(2.0, 3.6)], randf_range(2.0, 3.8), Color(sick * randf_range(0.75, 1.2), 0.40), 0.05, 1.9, low, randf_range(-0.3, 0.3))
			for i in 3:
				fx.blood(at + Vector3.UP * (0.6 + 0.3 * i), Vector3.UP, Fx._rand().normalized(), 1.5)
			Sfx.at("burst", at, 0.0, 9.0, 50.0)
		"soul":
			for p: Vector3 in args[2]:
				fx.spawn(Fx.SPARK, at, (p - at) * 2.2, [0.10, 0.03], 0.45, Color(0.35, 0.8, 1.0, 3.0), 0.0, 0.0, 0.03)
				fx.spawn(Fx.GLOW, at, (p - at) * 2.2, [0.8, 0.3], 0.45, Color(0.35, 0.8, 1.0, 1.0))
				for i in 2 + 3 * fx.quality:
					fx.spawn(Fx.SPARK, at + Fx._rand() * 0.25, (p - at) * randf_range(1.2, 2.0) + Fx._rand() * 0.7, [0.03, 0.01], randf_range(0.5, 0.8), Color(0.4, 0.85, 1.0, 2.0), 0.0, 0.0, 0.02)
		_:
			objects.effect(args[0], at, args[2])
			Sfx.at(args[0], at, 0.0, 7.0, 50.0)
