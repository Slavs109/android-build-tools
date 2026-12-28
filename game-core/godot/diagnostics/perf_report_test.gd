extends SceneTree
const P := preload("perf_report.gd")
func _initialize() -> void:
	var ok := true
	var values: Array[float] = []
	for i in 95: values.append(16.0)
	for i in 5: values.append(50.0)
	var r: Dictionary = P.stats(values)
	ok = ok and r.median_ms == 16.0 and r.p95_ms == 16.0 and r.p99_ms == 50.0 and r.percent_at_60 == 95.0
	ok = ok and P.stats([] as Array[float]).is_empty() and P.thermal_name(-1) == "not reported"
	ok = ok and (OS.get_name() == "Android" or P.device_state().is_empty())
	print("perf_report ", "ok" if ok else "FAILED")
	quit(0 if ok else 1)
