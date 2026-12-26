extends RefCounted
## Versioned JSON save with a checksum, temp-file write and one backup.

static func save_data(path: String, data: Dictionary) -> Error:
	var payload := JSON.stringify(data)
	var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify({"version": 1, "sha256": payload.sha256_text(), "payload": payload}))
	file.close()
	if _read(path + ".tmp") == null:
		return ERR_FILE_CORRUPT
	# Keep the last good save, never overwrite a good backup with a damaged file.
	if _read(path) != null:
		DirAccess.copy_absolute(path, path + ".bak")
	return DirAccess.rename_absolute(path + ".tmp", path)

static func load_data(path: String, fallback: Dictionary) -> Dictionary:
	for candidate in [path, path + ".bak"]:
		var data: Variant = _read(candidate)
		if data != null:
			return data
	return fallback.duplicate(true)

static func _read(path: String) -> Variant:
	if not FileAccess.file_exists(path):
		return null
	var outer: Variant = _parse(FileAccess.get_file_as_string(path))
	if not outer is Dictionary or not outer.get("payload") is String:
		return null
	if outer.payload.sha256_text() != outer.get("sha256"):
		return null
	var data: Variant = _parse(outer.payload)
	return data if data is Dictionary else null

## JSON.parse_string logs an engine error on damaged text; a damaged save is an expected case here.
static func _parse(text: String) -> Variant:
	var json := JSON.new()
	return json.data if json.parse(text) == OK else null
