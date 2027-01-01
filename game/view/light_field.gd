class_name LightField
extends Resource
## Baked light in mid-air, for everything that moves. First-order harmonics on a grid: about 1.9 m apart, on levels 1.5 m apart.

@export var origin := Vector3.ZERO
@export var step := Vector3.ONE
@export var size := Vector3i.ONE
@export var grid: PackedInt32Array = []  ## cell -> probe, or -1 inside walls
@export var sh: PackedFloat32Array = []  ## probe -> red xyzw, green xyzw, blue xyzw
@export var gain := 1.0


## Returns three Vector4 (one per colour channel): xyz points to the light, w is the average.
func sample(p: Vector3) -> Array[Vector4]:
	var q := (p - origin) / step
	var base := Vector3i(q.floor())
	var f := q - Vector3(base)
	var acc := PackedFloat32Array()
	acc.resize(12)
	var total := 0.0
	for i in 8:
		var d := Vector3i(i & 1, (i >> 1) & 1, (i >> 2) & 1)
		var c := (base + d).clamp(Vector3i.ZERO, size - Vector3i.ONE)
		var k := grid[(c.y * size.z + c.z) * size.x + c.x]
		if k < 0:
			continue
		var w := (f.x if d.x else 1.0 - f.x) * (f.y if d.y else 1.0 - f.y) * (f.z if d.z else 1.0 - f.z) + 0.0005
		total += w
		for j in 12:
			acc[j] += sh[k * 12 + j] * w
	var s := gain / total if total > 0.0 else 0.0
	return [Vector4(acc[0], acc[1], acc[2], acc[3]) * s, Vector4(acc[4], acc[5], acc[6], acc[7]) * s, Vector4(acc[8], acc[9], acc[10], acc[11]) * s]
