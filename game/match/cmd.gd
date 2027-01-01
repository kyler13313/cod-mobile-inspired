class_name Cmd
extends RefCounted
## One tick of player intent. Humans, bots and remote clients all drive actors through this and nothing else.

const FIRE := 1
const ADS := 2
const JUMP := 4
const CROUCH := 8
const PRONE := 16
const SPRINT := 32
const TAC := 64
const RELOAD := 128
const MELEE := 256
const LETHAL := 512
const TACTICAL := 1024
const USE := 2048
const LEAN_L := 4096
const LEAN_R := 8192
const INSPECT := 16384
const MOUNT := 32768
const SIZE := 17

var seq := 0
var mx := 0.0
var my := 0.0
var yaw := 0.0
var pitch := 0.0
var btn := 0
var slot := 0
var rt := 0  ## server tick the player was looking at, for lag compensation


func has(b: int) -> bool:
	return btn & b != 0


func put(b: PackedByteArray, o: int) -> void:
	b.encode_u32(o, seq)
	b.encode_s8(o + 4, roundi(clampf(mx, -1, 1) * 127))
	b.encode_s8(o + 5, roundi(clampf(my, -1, 1) * 127))
	b.encode_u16(o + 6, roundi(fposmod(yaw, TAU) / TAU * 65536) & 0xffff)
	b.encode_s16(o + 8, roundi(clampf(pitch, -1.55, 1.55) * 20000))
	b.encode_u16(o + 10, btn)
	b.encode_u8(o + 12, slot)
	b.encode_u32(o + 13, rt)


static func take(b: PackedByteArray, o: int) -> Cmd:
	var c := Cmd.new()
	c.seq = b.decode_u32(o)
	c.mx = b.decode_s8(o + 4) / 127.0
	c.my = b.decode_s8(o + 5) / 127.0
	c.yaw = b.decode_u16(o + 6) / 65536.0 * TAU
	c.pitch = clampf(b.decode_s16(o + 8) / 20000.0, -1.55, 1.55)
	c.btn = b.decode_u16(o + 10)
	c.slot = b.decode_u8(o + 12) & 1
	c.rt = b.decode_u32(o + 13)
	return c


## Round-trips through the wire format so a client predicts with exactly the values the host will receive.
func quantized() -> Cmd:
	var b := PackedByteArray()
	b.resize(SIZE)
	put(b, 0)
	return take(b, 0)
