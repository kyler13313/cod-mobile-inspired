extends Node
## Moves the player between menu, loading, match and results. Owns the running match and the picture of it.

signal screen_changed

var match_: Match
var maps := {}  ## map id -> PackedScene, kept so a rematch starts quickly
var headless := DisplayServer.get_name() == "headless"
