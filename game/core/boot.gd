extends Node
## Entry point. Everything else hangs off the App autoload, so tests and tools can run without an interface.


func _ready() -> void:
	App.start()
