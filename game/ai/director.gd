class_name Director
extends RefCounted
## Watches how the humans are doing and nudges the bots, slowly. It also rations how many bots may shoot at one person at once
## and passes sightings between teammates. Runs entirely on the host from match telemetry; no cloud, no model.

const BASE := [0.10, 0.30, 0.55, 0.84]  ## Recruit, Regular, Hardened, Veteran
const MERCY := [0.36, 0.48, 0.70, 1.0]  ## share of its damage a bot's bullet does to a person: time to turn round, find cover and answer
const SWING := 0.20  ## the most adaptation may move skill either way
const TARGET := 0.60  ## share of duels a human should be winning

var m: Match
var level := 1
var adaptive := true
var drift := 0.0  ## current adaptation, -SWING..SWING
var people := {}  ## human id -> telemetry
var calls := {}  ## team -> [[enemy id, position, time, caller id], ...]
var attackers := {}  ## human id -> {bot id: last shot time}
var _t := 0.0


func _init(match_: Match) -> void:
	m = match_
	level = clampi(int(m.cfg.get("diff", 1)), 0, 3)
	adaptive = m.cfg.get("adaptive", true)
	drift = clampf(float(m.cfg.get("drift", 0.0)), -SWING, SWING)


func _person(id: int) -> Dictionary:
	return people.get_or_add(id, {"shots": 0, "hits": 0, "heads": 0, "won": 1.1, "lost": 0.9, "range": 15.0, "still": 0.0, "speed": 3.0, "at": Vector3.ZERO, "camp": 0.0})


func tick(dt: float) -> void:
	_t += dt
	for team: int in calls:
		var l: Array = calls[team]
		while l and l[0][2] < m.time() - 4.0:
			l.pop_front()
	if _t < 1.0:
		return
	_t = 0.0
	var win := 0.0
	var n := 0
	for id: int in m.actors:
		var a := m.actors[id]
		if a.bot or not a.alive():
			continue
		var p := _person(id)
		p.speed = lerpf(p.speed, Vector2(a.velocity.x, a.velocity.z).length(), 0.08)
		if a.global_position.distance_to(p.at) < 6.0:
			p.camp = minf(p.camp + 1.0, 60.0)
		else:
			p.at = a.global_position
			p.camp = maxf(p.camp - 8.0, 0.0)
		# duels fade, so the estimate follows the current form and not the whole session
		p.won *= 0.995
		p.lost *= 0.995
		win += p.won / (p.won + p.lost)
		n += 1
	if n and adaptive and m.phase == Match.Phase.LIVE:
		var want := clampf((win / n - TARGET) * 1.1, -SWING, SWING)
		drift = move_toward(drift, want, 0.006 if want < drift else 0.0025)  # easier comes sooner than harder, and neither is felt as a switch


func skill_for(b: Bot) -> float:
	return clampf(BASE[level] + drift + b.talent, 0.05, 0.98)


func mercy(v: Actor, by: Actor, weapon: String) -> float:
	if v.bot or v == by:
		return 1.0
	if weapon == "infected":
		return 0.75
	return MERCY[level] if by and by.bot else 1.0


func on_shot(a: Actor, hit: bool) -> void:
	if not a.bot:
		var p := _person(a.id)
		p.shots += 1
		p.hits += int(hit)


func on_hit_bot(by: Actor, _amount: float, part: String) -> void:
	_person(by.id).heads += int(part == "head")


func on_kill(v: Actor, by: Actor, _weapon: String) -> void:
	if by == null or by == v:
		return
	if not by.bot:
		var p := _person(by.id)
		p.won += 1.0
		p.range = lerpf(p.range, by.global_position.distance_to(v.global_position), 0.25)
	if not v.bot:
		_person(v.id).lost += 1.0
		attackers.erase(v.id)


## How many bots may fire at one human at the same time.
func may_attack(b: Bot, target: Actor) -> bool:
	if target.bot:
		return true
	var d: Dictionary = attackers.get_or_add(target.id, {})
	var now := m.time()
	var active := 0
	for id: int in d.keys():
		if now - d[id] > 1.2:
			d.erase(id)
		elif id != b.a.id:
			active += 1
	var cap: int = [1, 1, 2, 3][level]
	if active >= cap and b.a.global_position.distance_to(target.global_position) > 6.0:
		return false
	d[b.a.id] = now
	return true


func call_out(b: Bot, enemy: int, pos: Vector3) -> void:
	if b.a.team > 0:
		calls.get_or_add(b.a.team, []).append([enemy, pos, m.time(), b.a.id])


## Habits worth answering: someone holding one spot gets flanked and flushed out; long-range players get smoke and cover use.
func habit(id: int) -> String:
	var p: Dictionary = people.get(id, {})
	if not p:
		return ""
	if p.camp > 14.0:
		return "camping"
	if p.range > 32.0:
		return "sniping"
	return "rushing" if p.speed > 4.4 and p.range < 14.0 else ""


func report() -> Dictionary:
	return {"drift": drift, "people": people}
