class_name Board
extends Control
## Scoreboard, used as an overlay during play and inside the results screen.

var rows: Array = []  ## [id, team, score, kills, deaths, assists, name, bot, ping]
var teams := 2
var mode := "tdm"
var score := [0, 0, 0]
var mine := 0
var extra := {}  ## actor id -> number shown in the mode's own column
var compact := false


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE


func read(m: Match) -> void:
	rows = []
	for id: int in m.actors:
		var a := m.actors[id]
		rows.append([id, a.team, a.score, a.kills, a.deaths, a.assists, a.display, a.bot, Net.ping_of(a.peer)])
	fill(rows, m.cfg.mode, m.team_score, m.local_id)
	if mode == "gun":
		for id: int in m.actors:
			extra[id] = m.mode.steps.get(id, 0) + 1


func fill(table: Array, mode_: String, teams_: Array, me: int) -> void:
	rows = table.duplicate()
	mode = mode_
	score = teams_
	mine = me
	teams = int(Data.meta.modes[mode].teams)
	rows.sort_custom(func(a: Array, b: Array) -> bool: return (extra.get(a[0], 0) > extra.get(b[0], 0)) if extra.get(a[0], 0) != extra.get(b[0], 0) else (a[2] > b[2] if a[2] != b[2] else a[3] > b[3]))
	custom_minimum_size.y = _height()
	queue_redraw()


func _height() -> float:
	if teams == 2:
		return 62.0 + 34.0 * maxi(rows.filter(func(r: Array) -> bool: return r[1] == 1).size(), rows.filter(func(r: Array) -> bool: return r[1] == 2).size())
	return 32.0 + 34.0 * rows.size()


func _draw() -> void:
	if rows.is_empty():
		return
	if teams == 2:
		var my := 1
		for r: Array in rows:
			if r[0] == mine:
				my = r[1]
		var w := (size.x - 20.0) * 0.5
		for k in 2:
			var t := my if k == 0 else 3 - my
			var col := Kit.ally() if k == 0 else Kit.foe()
			var x := k * (w + 20.0)
			draw_rect(Rect2(x, 0, w, 32), Color(col.darkened(0.5), 0.9))
			Kit.write(self, Kit.title, Vector2(x + 14, 24), "VESPER" if t == 1 else "HALCYON", 24, Kit.BONE)
			Kit.write(self, Kit.title, Vector2(x + w - 14, 25), str(int(score[t])), 28, Kit.BONE, 2)
			_table(rows.filter(func(r: Array) -> bool: return r[1] == t), x, 32, w, col)
	else:
		_table(rows, 0, 0, size.x, Kit.ally() if teams == 1 else Kit.COPPER)


func _table(list: Array, x: float, y: float, w: float, col: Color) -> void:
	var cols := [["SCORE", 0.98], ["A", 0.80], ["D", 0.715], ["K", 0.63]]
	if mode == "gun":
		cols.append(["STEP", 0.55])
	for c: Array in cols:
		Kit.write(self, Kit.head, Vector2(x + w * c[1] - 6, y + 21), c[0], 15, Kit.FOG, 2, 0.0)
	y += 29
	for r: Array in list:
		var me: bool = r[0] == mine
		draw_rect(Rect2(x, y, w, 32), Color(Kit.COPPER, 0.22) if me else Color(Kit.SLATE, 0.5))
		draw_rect(Rect2(x, y, 3, 32), Kit.COPPER if me else Color(col, 0.7))
		Kit.write(self, Kit.bold if me else Kit.body, Vector2(x + 16, y + 22), r[6], 18, Kit.BONE, 0, 0.0)
		if r[7]:
			Kit.glyph(self, "bot", Vector2(x + 30 + Kit.body.get_string_size(r[6], HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x, y + 16), 17, Color(Kit.FOG, 0.55))
		elif r[8] > 0:
			Kit.write(self, Kit.cond, Vector2(x + 24 + Kit.bold.get_string_size(r[6], HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x, y + 22), "%d ms" % r[8], 15, Kit.GOOD if r[8] < 80 else Kit.COPPER, 0, 0.0)
		var v := [r[2], r[5], r[4], r[3], extra.get(r[0], 0)]
		for i in cols.size():
			Kit.write(self, Kit.head, Vector2(x + w * cols[i][1] - 6, y + 23), str(int(v[i])), 21 if i == 0 else 19, Kit.BONE if i in [0, 3] else Kit.FOG, 2, 0.0)
		y += 34
