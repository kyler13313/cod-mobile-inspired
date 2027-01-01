class_name Store
## Small JSON files that survive a crash mid-write: the new file is written beside the old one, then swapped in, and the old one kept as a backup.


static func write(path: String, data: Variant) -> bool:
	var body := JSON.stringify(data)
	var f := FileAccess.open(path + ".new", FileAccess.WRITE)
	if f == null:
		push_error("cannot write %s: %s" % [path, error_string(FileAccess.get_open_error())])
		return false
	f.store_string(JSON.stringify({"sum": body.md5_text(), "body": body}))
	f.close()
	if FileAccess.file_exists(path):
		DirAccess.rename_absolute(path, path + ".bak")
	return DirAccess.rename_absolute(path + ".new", path) == OK


## Returns null when neither the file nor its backup is readable and intact.
static func read(path: String) -> Variant:
	for p: String in [path, path + ".bak"]:
		if not FileAccess.file_exists(p):
			continue
		var j := JSON.new()
		if j.parse(FileAccess.get_file_as_string(p)) == OK and j.data is Dictionary and j.data.get("body") is String and j.data.get("sum") == (j.data.body as String).md5_text():
			return JSON.parse_string(j.data.body)
		push_warning("damaged save ignored: " + p)
	return null
