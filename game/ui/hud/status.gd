class_name Status
extends Control
## Score and clock at the top, health and weapons at the bottom, mode-specific lines next to them.

var m: Match
var c: Controls
var cards := Rect2()  ## where the weapon cards are, so a tap there swaps
var margin := Vector4(18, 10, 18, 10)
var dim := 1.0
var _hp := 1.0
var _tick := 0.0


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE


func _process(dt: float) -> void:
	_tick += dt
	queue_redraw()


static func clock_text(s: float) -> String:
	var n := maxi(ceili(s), 0)
	return "%d:%02d" % [n / 60, n % 60]


func _draw() -> void:
	var a := m.me()
	if a == null or m.phase == Match.Phase.WAIT:
		return
	var x := size.x * 0.5
	var y := margin.y
	match m.cfg.mode:
		"zombies":
			_survival(a)
		"snd":
			_duel(a, x, y)
		"ffa", "gun":
			_solo(a, x, y)
		_:
			_teams(a, x, y)
	if a.alive():
		_vitals(a)


func _plate(r: Rect2, col := Color(Kit.INK, 0.62)) -> void:
	draw_rect(r, Color(col, col.a * dim))


func _teams(a: Actor, x: float, y: float) -> void:
	var foe := 3 - a.team
	var goal := float(m.mode.score_limit())
	_plate(Rect2(x - 46, y, 92, 40))
	var hot := m.clock < 31.0 and m.phase == Match.Phase.LIVE
	Kit.write(self, Kit.title, Vector2(x, y + 29), clock_text(m.clock), 27, Kit.foe() if hot and fmod(_tick, 1.0) < 0.5 else Kit.BONE, 1)
	for s in 2:
		var t := a.team if s == 0 else foe
		var col := Kit.ally() if s == 0 else Kit.foe()
		var dir := -1.0 if s == 0 else 1.0
		var n: int = m.team_score[t]
		_plate(Rect2(minf(x + dir * 48, x + dir * 118), y, 70, 40), Color(col.darkened(0.55), 0.8))
		Kit.write(self, Kit.title, Vector2(x + dir * 83, y + 31), str(n), 32, Kit.BONE, 1)
		var w := 132.0
		var x0 := x + dir * 122
		_plate(Rect2(minf(x0, x0 + dir * w), y + 30, w, 6))
		var f: float = w * clampf(n / goal, 0, 1)
		draw_rect(Rect2(minf(x0, x0 + dir * f), y + 30, f, 6), col)
		Kit.write(self, Kit.head, Vector2(x0 + dir * 2, y + 24), ["ALLIES", "HOSTILES"][s], 16, Color(Kit.FOG, 0.9), 2 if s == 0 else 0)
	if m.cfg.mode == "dom":
		for i in 3:
			var own: int = m.mode.owners[i]
			var col := Kit.FOG if own == 0 else (Kit.ally() if own == a.team else Kit.foe())
			var q := Vector2(x + (i - 1) * 44, y + 62)
			Kit.diamond(self, q, 15, Color(col, 0.28 if own else 0.0), col, 2.0)
			if m.mode.taking[i]:
				draw_arc(q, 20, -PI * 0.5, -PI * 0.5 + TAU * m.mode.prog[i], 24, Kit.ally() if m.mode.taking[i] == a.team else Kit.foe(), 3.0, true)
			Kit.write(self, Kit.title, q + Vector2(0, 7), "ABC"[i], 20, Kit.BONE, 1)


func _duel(a: Actor, x: float, y: float) -> void:
	var s: Object = m.mode
	var planted: bool = s.bomb == s.PLANTED
	_plate(Rect2(x - 46, y, 92, 40), Color(Kit.foe().darkened(0.5), 0.9) if planted else Color(Kit.INK, 0.62))
	if planted:
		Kit.glyph(self, "bomb", Vector2(x, y + 20), 26 + 3 * sin(_tick * 8.0), Kit.BONE)
	else:
		Kit.write(self, Kit.title, Vector2(x, y + 29), clock_text(m.clock), 27, Kit.foe() if m.clock < 16.0 and m.phase == Match.Phase.LIVE else Kit.BONE, 1)
	for k in 2:
		var t := a.team if k == 0 else 3 - a.team
		var col := Kit.ally() if k == 0 else Kit.foe()
		var dir := -1.0 if k == 0 else 1.0
		_plate(Rect2(minf(x + dir * 48, x + dir * 104), y, 56, 40), Color(col.darkened(0.55), 0.8))
		Kit.write(self, Kit.title, Vector2(x + dir * 76, y + 31), str(m.team_score[t]), 32, Kit.BONE, 1)
		var i := 0
		for id: int in m.actors:
			var o := m.actors[id]
			if o.team == t:
				Kit.glyph(self, "person" if o.alive() else "skull", Vector2(x + dir * (122 + i * 27), y + 20), 23, Color(col, 1.0) if o.alive() else Color(Kit.FOG, 0.4))
				i += 1
	Kit.write(self, Kit.head, Vector2(x, y + 61), "ROUND %d   %s" % [s.round_n, "ATTACK" if a.team == s.attackers else "DEFEND"], 18, Kit.COPPER if a.team == s.attackers else Kit.ally(), 1)
	if s.carrier == a.id and s.bomb == s.CARRIED:
		Kit.glyph(self, "bomb", Vector2(x - 12, size.y - 118), 30, Kit.COPPER)
		Kit.write(self, Kit.head, Vector2(x + 8, size.y - 111), "YOU CARRY THE CHARGE", 18, Kit.COPPER, 0)


func _solo(a: Actor, x: float, y: float) -> void:
	_plate(Rect2(x - 46, y, 92, 40))
	Kit.write(self, Kit.title, Vector2(x, y + 29), clock_text(m.clock), 27, Kit.BONE, 1)
	var gun: bool = m.cfg.mode == "gun"
	var count := func(id: int) -> int: return m.mode.steps.get(id, 0) if gun else m.actors[id].kills
	var best := 0
	var place := 1
	for id: int in m.actors:
		if id == a.id:
			continue
		best = maxi(best, count.call(id))
		if m.mode.rank_value(m.actors[id]) > m.mode.rank_value(a):
			place += 1
	var mine: int = count.call(a.id)
	var goal: int = m.mode.list().size() if gun else m.mode.score_limit()
	_plate(Rect2(x - 118, y, 70, 40), Color(Kit.ally().darkened(0.55), 0.8))
	Kit.write(self, Kit.title, Vector2(x - 83, y + 31), str(mine + (1 if gun else 0)), 32, Kit.BONE, 1)
	_plate(Rect2(x + 48, y, 70, 40), Color(Kit.foe().darkened(0.55), 0.8))
	Kit.write(self, Kit.title, Vector2(x + 83, y + 31), str(best + (1 if gun else 0)), 32, Kit.BONE, 1)
	Kit.write(self, Kit.head, Vector2(x - 126, y + 27), "%s PLACE" % ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH", "7TH", "8TH", "9TH", "10TH"][clampi(place - 1, 0, 9)], 20, Kit.COPPER if place == 1 else Kit.FOG, 2)
	Kit.write(self, Kit.head, Vector2(x + 126, y + 27), "BEST OPPONENT", 17, Kit.FOG, 0)
	if gun:
		var l: Array = m.mode.list()
		var w := 26.0
		for i in goal:
			var r := Rect2(x - goal * w * 0.5 + i * w + 2, y + 48, w - 4, 6)
			draw_rect(r, Kit.COPPER if i < mine else (Kit.BONE if i == mine else Color(Kit.INK, 0.7)))
		if mine + 1 < goal:
			Kit.write(self, Kit.head, Vector2(x, y + 74), "NEXT  " + _weapon_name(l[mine + 1]), 17, Kit.FOG, 1)


static func _weapon_name(id: String) -> String:
	return Data.weapons[id].name.to_upper() if Data.weapons.has(id) else "COMBAT KNIFE"


func _survival(a: Actor) -> void:
	var s: Object = m.mode
	var x := size.x * 0.5
	var y := margin.y
	# round count as strokes of five up to ten, then as a numeral
	var col := Kit.foe() if s.rest <= 0 else Color(Kit.BONE, 0.55 + 0.45 * sin(_tick * 5.0))
	if s.round_n <= 0:
		Kit.write(self, Kit.title, Vector2(x, y + 36), "PREPARE", 34, Kit.BONE, 1)
	else:
		Kit.write(self, Kit.title, Vector2(x, y + 44), str(s.round_n), 52, col, 1)
		Kit.write(self, Kit.spaced(Kit.head, 3), Vector2(x, y + 64), "ROUND" if s.rest <= 0 else "NEXT ROUND IN %d" % ceili(s.rest), 15, Kit.FOG, 1)
		if s.rest <= 0:
			var k: float = clampf(1.0 - float(m.horde.remaining() if m.host else m.horde.left) / maxf(s.total, 1.0), 0, 1)
			draw_rect(Rect2(x - 60, y + 72, 120, 4), Color(Kit.INK, 0.7))
			draw_rect(Rect2(x - 60, y + 72, 120 * k, 4), Kit.foe())
	# money, own first, next to the radar
	var left := margin.x + (0.0 if Settings.v.left_handed else 186.0)
	var i := 0
	var ids: Array = m.actors.keys()
	ids.sort_custom(func(p: int, q: int) -> bool: return p == a.id and q != a.id)
	for id: int in ids:
		var o := m.actors[id]
		var mine := id == a.id
		var r := Rect2(left, margin.y + i * 30 + (10 if i else 0), 190 if mine else 160, 36 if mine else 26)
		_plate(r, Color(Kit.INK, 0.6))
		draw_rect(Rect2(r.position, Vector2(4, r.size.y)), Kit.COPPER if mine else Kit.ally())
		Kit.write(self, Kit.title, r.position + Vector2(14, r.size.y - (8 if mine else 6)), str(int(s.money.get(id, 0))), 29 if mine else 20, Kit.COPPER if mine else Kit.BONE, 0)
		Kit.write(self, Kit.cond, r.position + Vector2(r.size.x - 10, r.size.y - 9), o.display.left(12), 17, Kit.FOG if o.move != Actor.Move.DOWNED else Kit.foe(), 2)
		i += 1
	# perks
	var px: float = x - s.perks.get(a.id, []).size() * 23.0
	for p: String in s.perks.get(a.id, []):
		var q := Vector2(px + 23, size.y - margin.w - 104)
		var tone := Color(Data.meta.perks[p].color)
		Kit.diamond(self, q, 21, Color(tone.darkened(0.6), 0.85), tone, 2.0)
		Kit.glyph(self, p, q, 22, Kit.BONE)
		px += 46
	# timed bonuses
	var bx := x + 120
	for e: Array in [["overkill", s.overkill], ["windfall", s.windfall]]:
		if e[1] > 0 and (e[1] > 5.0 or fmod(_tick, 0.4) < 0.25):
			Kit.glyph(self, e[0], Vector2(bx, y + 26), 34, Objects.DROP[e[0]])
			Kit.write(self, Kit.title, Vector2(bx, y + 62), str(ceili(e[1])), 20, Kit.BONE, 1)
			bx += 54


func _vitals(a: Actor) -> void:
	var x := size.x * 0.5
	var base := size.y - margin.w
	var w := 268.0
	# health: a segmented bar above the cards
	_hp = move_toward(_hp, a.hp / a.max_hp, 0.03)
	var y := base - 74
	var k := a.hp / a.max_hp
	var col := Kit.BONE if k > 0.5 else (Kit.COPPER if k > 0.3 else Kit.foe())
	draw_rect(Rect2(x - w * 0.5, y, w, 7), Color(Kit.INK, 0.65))
	draw_rect(Rect2(x - w * 0.5, y, w * _hp, 7), Color(Kit.foe(), 0.6))
	draw_rect(Rect2(x - w * 0.5, y, w * k, 7), col)
	for i in range(1, 4):
		draw_rect(Rect2(x - w * 0.5 + w * i * 0.25 - 1, y, 2, 7), Color(Kit.INK, 0.9))
	# weapon cards
	var g := a.gun
	var it := g.item()
	cards = Rect2(x - w * 0.5, base - 62, w, 62)
	var main := Rect2(cards.position, Vector2(186, 62))
	var other := Rect2(cards.position + Vector2(190, 0), Vector2(78, 62))
	_plate(main, Color(Kit.METAL, 0.74))
	draw_rect(Rect2(main.position + Vector2(0, 59), Vector2(main.size.x, 3)), Kit.COPPER)
	_plate(other, Color(Kit.METAL, 0.5))
	if it:
		_shape(it.id, Rect2(main.position + Vector2(8, 4), Vector2(104, 34)), Color(Kit.BONE, 0.95))
		Kit.write(self, Kit.cond, main.position + Vector2(10, 53), _weapon_name(it.id).get_slice(" ", 0) if it.id != "knife" else "KNIFE", 16, Kit.FOG, 0)
		if it.id != "knife":
			var n := int(it.ammo)
			var cap: int = g.stats.mag
			var low := n <= cap * 0.25
			Kit.write(self, Kit.title, main.position + Vector2(178, 35), str(n), 38, Kit.foe() if low else Kit.BONE, 2)
			Kit.write(self, Kit.head, main.position + Vector2(178, 54), str(int(it.reserve)), 20, Kit.FOG if it.reserve > 0 else Kit.foe(), 2)
			if low and it.reserve > 0 and g.state != Arsenal.RELOAD and fmod(_tick, 0.9) < 0.6:
				Kit.write(self, Kit.head, Vector2(x, size.y * 0.5 + 92), "RELOAD", 22, Kit.BONE, 1)
			elif n == 0 and it.reserve <= 0:
				Kit.write(self, Kit.head, Vector2(x, size.y * 0.5 + 92), "NO AMMUNITION", 22, Kit.foe(), 1)
	var second: Dictionary = g.items[1 - g.cur]
	if second:
		_shape(second.id, Rect2(other.position + Vector2(7, 8), Vector2(64, 28)), Color(Kit.FOG, 0.9))
		if second.id != "knife":
			Kit.write(self, Kit.head, other.position + Vector2(39, 54), str(int(second.ammo)), 18, Kit.FOG, 1)
	if g.state == Arsenal.RELOAD and g.stats.style != "shell":
		draw_arc(size * 0.5, 30, -PI * 0.5, -PI * 0.5 + TAU * g.phase(), 40, Color(Kit.BONE, 0.85), 3.0, true)
	if a.move in [Actor.Move.TAC] or a.tac_left < 0.98:
		draw_rect(Rect2(x - w * 0.5, y - 7, w * a.tac_left, 3), Color(Kit.ally(), 0.9))


func _shape(id: String, r: Rect2, col: Color) -> void:
	var t := Kit.shape(id)
	if t == null:
		return
	var s := t.get_size()
	var k := minf(r.size.x / s.x, r.size.y / s.y)
	draw_texture_rect(t, Rect2(r.position + (r.size - s * k) * 0.5, s * k), false, col)
