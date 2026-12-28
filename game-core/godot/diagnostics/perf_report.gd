extends Node
## Opt-in, on-device frame, memory and thermal recording during ordinary play.
## Nothing is uploaded. The player can copy the finished report.
signal finished(report: Dictionary)
const DURATION := 180.0
const WINDOW := 10.0
const PATH := "user://performance-report.json"

var running := false
var windows: Array = []
var _frames: Array[float] = []
var _all: Array[float] = []
var _elapsed := 0.0
var _window := 0.0
var _last := 0
var _start_thermal := -1

func start() -> void:
	windows.clear()
	_frames.clear()
	_all.clear()
	_elapsed = 0.0
	_window = 0.0
	_last = 0
	_start_thermal = int(device_state().get("thermal_status",-1))
	running = true

## Menus and a hidden app are excluded instead of being counted as slow frames.
func sample(paused: bool) -> void:
	if not running:
		return
	var now := Time.get_ticks_usec()
	if paused or not DisplayServer.window_is_focused():
		_last = 0
		return
	if _last > 0:
		add_frame((now-_last)/1000.0)
	_last = now

func add_frame(ms: float) -> void:
	_frames.append(ms)
	_all.append(ms)
	_window += ms/1000.0
	_elapsed += ms/1000.0
	if _window >= WINDOW:
		_close_window()
	if _elapsed >= DURATION:
		_finish()

func remaining() -> int:
	return ceili(maxf(0.0,DURATION-_elapsed))

static func stats(values: Array[float]) -> Dictionary:
	if values.is_empty():
		return {}
	var sorted := values.duplicate()
	sorted.sort()
	var count := sorted.size()
	var total := 0.0
	var in60 := 0
	var in30 := 0
	for v: float in sorted:
		total += v
		in60 += int(v <= 18.5)
		in30 += int(v <= 35.0)
	var at := func(p: float) -> float: return snappedf(sorted[clampi(ceili(count*p)-1,0,count-1)],0.01)
	return {"frames":count,"average_fps":snappedf(count*1000.0/maxf(total,0.001),0.1),"median_ms":at.call(0.5),"p95_ms":at.call(0.95),
		"p99_ms":at.call(0.99),"worst_ms":snappedf(sorted[-1],0.01),"percent_at_60":snappedf(100.0*in60/count,0.1),"percent_at_30":snappedf(100.0*in30/count,0.1)}

func _close_window() -> void:
	var entry := stats(_frames)
	entry.at_seconds = snappedf(_elapsed,0.1)
	entry.static_mb = snappedf(Performance.get_monitor(Performance.MEMORY_STATIC)/1048576.0,0.1)
	entry.video_mb = snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)/1048576.0,0.1)
	entry.draw_calls = int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	entry.merge(device_state())
	windows.append(entry)
	_frames.clear()
	_window = 0.0

func _finish() -> void:
	if not _frames.is_empty():
		_close_window()
	running = false
	var report := {"schema":1,"app":str(ProjectSettings.get_setting("application/config/name","")),"version":str(ProjectSettings.get_setting("application/config/version","")),"device":OS.get_model_name(),"os":OS.get_name()+" "+OS.get_version(),
		"gpu":RenderingServer.get_video_adapter_name(),"screen":[DisplayServer.window_get_size().x,DisplayServer.window_get_size().y],
		"refresh_hz":DisplayServer.screen_get_refresh_rate(),"fps_cap":Engine.max_fps,"overall":stats(_all),"thermal_start":_start_thermal,"windows":windows}
	var file := FileAccess.open(PATH,FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report,"\t"))
		file.close()
	finished.emit(report)

## -1 / absent means the device did not provide the reading. Never estimated.
static func device_state() -> Dictionary:
	var result := {}
	if OS.get_name() != "Android" or not Engine.has_singleton("AndroidRuntime"):
		return result
	var context: Variant = Engine.get_singleton("AndroidRuntime").getApplicationContext()
	if context == null:
		return result
	var sdk := int(OS.get_version().get_slice(".",0))
	var power: Variant = context.getSystemService("power")
	if power != null and sdk >= 10:
		result.thermal_status = int(power.getCurrentThermalStatus())
	var debug: Variant = JavaClassWrapper.wrap("android.os.Debug")
	if debug != null:
		result.pss_mb = snappedf(float(debug.getPss())/1024.0,0.1)
	var battery: Variant = context.getSystemService("batterymanager")
	if battery != null:
		result.battery_percent = int(battery.getIntProperty(4))
	return result

static func thermal_name(status: int) -> String:
	return ["none","light","moderate","severe","critical","emergency","shutdown"][status] if status >= 0 and status <= 6 else "not reported"

static func summary(report: Dictionary) -> String:
	var o: Dictionary = report.get("overall",{})
	if o.is_empty():
		return "No frames were recorded."
	var peak := 0.0
	var thermal := -1
	for w: Dictionary in report.get("windows",[]):
		peak = maxf(peak,float(w.get("pss_mb",w.get("static_mb",0.0))))
		thermal = maxi(thermal,int(w.get("thermal_status",-1)))
	return "%.1f FPS average, %.1f ms at p95. %.0f%% of frames held 60 FPS. Peak memory %.0f MB, heat: %s." % [o.average_fps,o.p95_ms,o.percent_at_60,peak,thermal_name(thermal)]
