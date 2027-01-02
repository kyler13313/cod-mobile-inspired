class_name Rig
extends RefCounted
## Arms of the shared soldier skeleton: a two-bone solver that puts hands on things, and finger poses.
## Side 0 is left, 1 is right. All targets are in skeleton space.

const FINGERS := ["thumb", "index", "middle", "ring", "pinky"]
## Flexion in degrees per joint, finger by finger.
const POSES := {
	"grip": [[20, 22, 24], [30, 42, 18], [62, 68, 40], [64, 70, 42], [62, 72, 44]],
	"support": [[6, 12, 12], [34, 46, 26], [38, 50, 28], [40, 52, 30], [42, 52, 30]],
	"cup": [[24, 20, 14], [56, 62, 34], [58, 64, 36], [60, 66, 38], [60, 66, 40]],
	"vgrip": [[26, 26, 22], [56, 64, 36], [60, 66, 38], [62, 68, 40], [62, 70, 42]],
	"mag": [[14, 14, 12], [26, 30, 14], [28, 32, 16], [30, 34, 18], [32, 36, 20]],
	"pinch": [[26, 24, 18], [44, 46, 24], [56, 62, 34], [64, 70, 40], [66, 72, 42]],
	"ball": [[18, 22, 18], [30, 42, 24], [32, 44, 26], [36, 46, 28], [40, 48, 30]],
	"claw": [[6, 18, 24], [4, 30, 40], [8, 36, 42], [12, 40, 44], [18, 44, 44]],
	"open": [[4, 6, 6], [10, 14, 8], [12, 16, 10], [16, 20, 12], [20, 24, 14]],
}

var sk: Skeleton3D
var clav := [0, 0]
var up := [0, 0]
var lo := [0, 0]
var ha := [0, 0]
var l1 := [0.0, 0.0]
var l2 := [0.0, 0.0]
var slack := 0.05  ## how far a shoulder may follow a hand that is out of reach, in metres
var _off_u: Array[Basis] = [Basis(), Basis()]
var _off_l: Array[Basis] = [Basis(), Basis()]
var _wrist: Array[Basis] = [Basis(), Basis()]  ## hand relative to forearm at rest
var _hand: Array[Basis] = [Basis(), Basis()]  ## turns a (thumb, forward, palm) frame into the hand bone's basis
var _joints := [[], []]  ## [bone, rest rotation, flex axis in bone space]
var _pose := ["", ""]


func _init(skeleton: Skeleton3D) -> void:
	sk = skeleton
	for s in 2:
		var x: String = ["l", "r"][s]
		clav[s] = sk.find_bone("clavicle_" + x)
		up[s] = sk.find_bone("upperarm_" + x)
		lo[s] = sk.find_bone("lowerarm_" + x)
		ha[s] = sk.find_bone("hand_" + x)
		var u := sk.get_bone_global_rest(up[s])
		var l := sk.get_bone_global_rest(lo[s])
		var h := sk.get_bone_global_rest(ha[s])
		l1[s] = u.origin.distance_to(l.origin)
		l2[s] = l.origin.distance_to(h.origin)
		var du := (l.origin - u.origin).normalized()
		var dl := (h.origin - l.origin).normalized()
		var n := du.cross(dl).normalized()
		_off_u[s] = _frame(du, n).transposed() * u.basis.orthonormalized()
		_off_l[s] = _frame(dl, n).transposed() * l.basis.orthonormalized()
		_wrist[s] = l.basis.orthonormalized().transposed() * h.basis.orthonormalized()
		var at := func(b: String) -> Vector3: return sk.get_bone_global_rest(sk.find_bone(b + "_" + x)).origin
		var fwd: Vector3 = (at.call("middle_01") - h.origin).normalized()
		var thumb: Vector3 = at.call("index_01") - at.call("pinky_01")
		thumb = (thumb - fwd * thumb.dot(fwd)).normalized()
		var palm := thumb.cross(fwd) if s == 1 else fwd.cross(thumb)
		_hand[s] = Basis(thumb, fwd, palm).transposed() * h.basis.orthonormalized()
		for f: String in FINGERS:
			for j in 3:
				var b := sk.find_bone("%s_0%d_%s" % [f, j + 1, x])
				var g := sk.get_bone_global_rest(b)
				var d := g.basis.y.normalized()
				var to := palm if f != "thumb" else (palm * 0.75 - thumb * 0.66).normalized()
				_joints[s].append([b, sk.get_bone_rest(b).basis.get_rotation_quaternion(), (g.basis.orthonormalized().transposed() * d.cross(to)).normalized()])


static func _frame(d: Vector3, n: Vector3) -> Basis:
	return Basis(n, d, n.cross(d))


## Orientation of a hand whose knuckles point to fwd and whose thumb side points to thumb.
func hand_basis(s: int, fwd: Vector3, thumb: Vector3) -> Basis:
	var f := fwd.normalized()
	var t := (thumb - f * thumb.dot(f)).normalized()
	return Basis(t, f, t.cross(f) if s == 1 else f.cross(t)) * _hand[s]


## Where the wrist goes so that the middle of the palm touches `at`.
func hand_on(s: int, at: Vector3, fwd: Vector3, thumb: Vector3, reach := 0.088, depth := 0.030) -> Transform3D:
	var f := fwd.normalized()
	var t := (thumb - f * thumb.dot(f)).normalized()
	var p := t.cross(f) if s == 1 else f.cross(t)
	return Transform3D(hand_basis(s, fwd, thumb), at - f * reach - p * depth)


## Bends the arm so that the hand bone takes the target transform. pole: where the elbow should point.
func reach(s: int, target: Transform3D, pole: Vector3) -> void:
	var c := sk.get_bone_global_pose(clav[s])
	var from := c * sk.get_bone_rest(up[s]).origin
	var to := target.origin - from
	var over := clampf(to.length() - (l1[s] + l2[s]) * 0.965, 0.0, slack)
	from += to.normalized() * over
	to = target.origin - from
	sk.set_bone_pose_position(up[s], c.affine_inverse() * from)
	var d := clampf(to.length(), absf(l1[s] - l2[s]) + 0.02, l1[s] + l2[s] - 0.003)
	var dir := to.normalized()
	var a: float = (l1[s] * l1[s] + d * d - l2[s] * l2[s]) / (2.0 * d)
	var side := (pole - dir * pole.dot(dir)).normalized()
	var elbow := from + dir * a + side * sqrt(maxf(l1[s] * l1[s] - a * a, 0.0001))
	var du := (elbow - from).normalized()
	var dl := (from + dir * d - elbow).normalized()
	var n := du.cross(dl).normalized()
	var bu := _frame(du, n) * _off_u[s]
	var bl := _frame(dl, n) * _off_l[s]
	# part of the wrist's twist belongs in the forearm
	var q := (target.basis * (bl * _wrist[s]).transposed()).get_rotation_quaternion()
	var tw := wrapf(2.0 * atan2(Vector3(q.x, q.y, q.z).dot(dl), q.w), -PI, PI)
	bl = Basis(dl, tw * 0.6) * bl
	sk.set_bone_pose_rotation(up[s], (c.basis.orthonormalized().transposed() * bu).get_rotation_quaternion())
	sk.set_bone_pose_rotation(lo[s], (bu.transposed() * bl).get_rotation_quaternion())
	sk.set_bone_pose_rotation(ha[s], (bl.transposed() * target.basis).get_rotation_quaternion())


## Finger pose, optionally blended from another one.
func fingers(s: int, pose: String, from := "", k := 1.0) -> void:
	var key := "%s%s%.2f" % [pose, from, k]
	if _pose[s] == key:
		return
	_pose[s] = key
	var p: Array = POSES[pose]
	var o: Array = POSES[from] if from else p
	for i in 15:
		var j: Array = _joints[s][i]
		var deg := lerpf(o[i / 3][i % 3], p[i / 3][i % 3], k)
		sk.set_bone_pose_rotation(j[0], j[1] * Quaternion(j[2], deg_to_rad(deg)))
