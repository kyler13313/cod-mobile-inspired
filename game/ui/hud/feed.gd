class_name Feed
extends Control
## Things that happened: eliminations (top right), points earned (beside the crosshair), announcements (upper centre).

const WHY := {
	"kill": "ELIMINATION", "headshot": "HEADSHOT", "assist": "ASSIST", "streak3": "3 IN A ROW", "streak5": "5 IN A ROW", "streak8": "8 IN A ROW",
	"capture": "POSITION TAKEN", "defend": "DEFENDED", "assault": "ASSAULT", "bomb_taken": "CHARGE PICKED UP", "plant": "CHARGE PLANTED", "defuse": "CHARGE DEFUSED",
	"demoted": "SET BACK ONE WEAPON", "poor": "NOT ENOUGH POINTS", "perk": "AUGMENT ACTIVE", "paper": "PAPER COLLECTED",
}
## line -> [headline, detail, tone]   tone: 0 neutral, 1 good, 2 bad, 3 copper
const LINES := {
	"go": ["ENGAGE", "", 0], "attack": ["ATTACK", "Plant the charge at site A or B", 3], "defend": ["DEFEND", "Keep the charge away from both sites", 1],
	"captured_a": ["A SECURED", "", 1], "captured_b": ["B SECURED", "", 1], "captured_c": ["C SECURED", "", 1],
	"lost_a": ["A LOST", "", 2], "lost_b": ["B LOST", "", 2], "lost_c": ["C LOST", "", 2],
	"bomb_dropped": ["CHARGE DROPPED", "Pick it up", 2], "planted": ["CHARGE PLANTED", "40 seconds", 3],
	"round_won": ["ROUND WON", "", 1], "round_lost": ["ROUND LOST", "", 2], "sides": ["SWITCHING SIDES", "", 0],
	"final_weapon": ["FINAL WEAPON", "One player is a single elimination from victory", 3],
	"round": ["", "", 2], "round_clear": ["ROUND CLEARED", "Regroup and resupply", 1], "boss": ["HEAVY CONTACT", "A Brute is loose", 2],
	"down": ["OPERATOR DOWN", "Reach them before they bleed out", 2], "power": ["POWER RESTORED", "Dispensers are online", 1],
	"box_moved": ["CACHE SEALED", "Another supply cache has unlocked", 0],
	"egg_cores": ["ALL CORES RECOVERED", "The terminal will take them", 3], "egg_pylons": ["PYLONS EXPOSED", "Feed them: eliminate infected nearby", 3],
	"egg_ready": ["PYLONS CHARGED", "The terminal can open containment", 3], "egg_boss": ["SUBJECT ZERO", "Containment is open", 2], "egg_done": ["SUBJECT ZERO IS DEAD", "Sublevel 9 falls silent", 1],
	"drop_resupply": ["RESUPPLY", "Ammunition restored", 1], "drop_overkill": ["OVERKILL", "Any hit is lethal", 3], "drop_windfall": ["WINDFALL", "Double points", 3], "drop_purge": ["PURGE", "", 3],
}

var m: Match
var margin := Vector4(18, 10, 18, 10)
var _kills: Array = []  ## [killer, tone, weapon, head, victim, tone, age]
var _points: Array = []  ## [text, amount, age, important]
var _sum := 0
var _sum_t := 99.0
var _news: Array = []  ## [headline, detail, tone, age]


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE


func kill(v: Actor, by: Actor, weapon: String, head: bool) -> void:
	var me := m.me()
	var tone := func(a: Actor) -> int: return 3 if a == me else (1 if me == null or not m.hostile(me, a) else 2)
	_kills.push_front([by.display if by and by != v else "", tone.call(by) if by else 0, weapon, head, v.display, tone.call(v), 0.0, by == me or v == me])
	if _kills.size() > 5:
		_kills.pop_back()


func points(amount: int, why: String) -> void:
	if amount > 0:
		_sum = (_sum if _sum_t < 2.0 else 0) + amount
		_sum_t = 0.0
	_points.push_front([WHY.get(why, why.to_upper()), 0.0, why in ["kill", "headshot", "capture", "plant", "defuse"], why in ["poor", "demoted"]])
	if _points.size() > 4:
		_points.pop_back()


func news(line: String) -> void:
	var l: Array = LINES.get(line, [])
	if l.is_empty() or l[0] == "":
		return
	_news.append([l[0], l[1], l[2], 0.0])
	if _news.size() > 3:
		_news.pop_front()


func banner(a: String, b: String, tone: int) -> void:
	_news = [[a, b, tone, 0.0]]


func _process(dt: float) -> void:
	_sum_t += dt
	for k: Array in _kills:
		k[6] += dt
	while _kills and _kills[-1][6] > 6.5:
		_kills.pop_back()
	for p: Array in _points:
		p[1] += dt
	while _points and _points[-1][1] > 2.6:
		_points.pop_back()
	if _news:
		_news[0][3] += dt * (1.0 if _news.size() == 1 else 1.8)
		if _news[0][3] > 2.8:
			_news.pop_front()
	queue_redraw()


func _tone(i: int) -> Color:
	return [Kit.BONE, Kit.ally(), Kit.foe(), Kit.COPPER][i]


func _draw() -> void:
	# eliminations
	var y := margin.y + 66
	for k: Array in _kills:
		var a: float = clampf((6.5 - k[6]) * 2.0, 0.0, 1.0) * clampf(k[6] * 8.0 + 0.3, 0.0, 1.0)
		var x := size.x - margin.z
		var w1 := Kit.head.get_string_size(k[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
		var w2 := Kit.head.get_string_size(k[4], HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
		var gun := Kit.shape(k[2])
		var gw := 24.0
		if gun:
			gw = clampf(gun.get_width() / float(gun.get_height()) * 20.0, 24.0, 76.0)
		var full: float = w1 + w2 + gw + 40 + (24 if k[3] else 0)
		draw_rect(Rect2(x - full, y, full, 28), Color(Kit.INK, (0.78 if k[7] else 0.5) * a))
		if k[7]:
			draw_rect(Rect2(x - 3, y, 3, 28), Color(Kit.COPPER, a))
		var at := x - 12 - w2
		Kit.write(self, Kit.head, Vector2(at, y + 21), k[4], 19, Color(_tone(k[5]), a))
		at -= 10
		if k[3]:
			Kit.glyph(self, "headshot", Vector2(at - 11, y + 14), 20, Color(Kit.BONE, a))
			at -= 24
		if gun:
			draw_texture_rect(gun, Rect2(at - gw, y + 4, gw, 20), false, Color(Kit.BONE, a))
		else:
			Kit.glyph(self, {"knife": "knife", "frag": "frag", "charge": "bomb"}.get(k[2], "skull"), Vector2(at - gw * 0.5, y + 14), 22, Color(Kit.BONE, a))
		if k[0]:
			Kit.write(self, Kit.head, Vector2(at - gw - 10 - w1, y + 21), k[0], 19, Color(_tone(k[1]), a))
		y += 31
	# points
	var o := Vector2(size.x * 0.5 + 62, size.y * 0.5 + 34)
	if _sum_t < 2.2 and _sum > 0:
		var a := clampf((2.2 - _sum_t) * 2.5, 0.0, 1.0)
		var pop := 1.0 + 0.25 * exp(-_sum_t * 14.0)
		Kit.write(self, Kit.title, o + Vector2(0, -12), "+%d" % _sum, int(30 * pop), Color(Kit.COPPER, a))
	for i in _points.size():
		var p: Array = _points[i]
		var a := clampf((2.6 - p[1]) * 2.5, 0.0, 1.0)
		Kit.write(self, Kit.head, o + Vector2(0, 12 + i * 23), p[0], 20 if p[2] else 18, Color(Kit.foe() if p[3] else (Kit.BONE if p[2] else Kit.FOG), a))
	# announcements
	if _news:
		var n: Array = _news[0]
		var a := clampf(n[3] * 7.0, 0.0, 1.0) * clampf((2.8 - n[3]) * 3.0, 0.0, 1.0)
		var at := Vector2(size.x * 0.5, size.y * 0.235)
		var w := Kit.title.get_string_size(n[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 46).x
		var open := 1.0 - exp(-n[3] * 9.0)
		draw_rect(Rect2(at.x - (w * 0.5 + 44) * open, at.y - 15, 30 * open, 3), Color(_tone(n[2]), a))
		draw_rect(Rect2(at.x + (w * 0.5 + 14) * open, at.y - 15, 30 * open, 3), Color(_tone(n[2]), a))
		Kit.write(self, Kit.title, at, n[0], 46, Color(_tone(n[2]), a), 1)
		if n[1]:
			Kit.write(self, Kit.body, at + Vector2(0, 28), n[1], 20, Color(Kit.BONE, a * 0.9), 1)
