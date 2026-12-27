extends Node
## Every sound is synthesized into AudioStreamWAV at runtime; there are no audio files.

const RATE := 22050
const VOICES := 8
const NAMES: Array[String] = [
	"swing", "hit", "hurt", "coin", "pickup", "chest", "quest",
	"step", "death", "bleat", "bark", "cluck", "anvil", "ui",
]
const LOOPS: Array[String] = ["day", "night"]
const VOLUMES := {
	"step": -14.0, "ui": -10.0, "swing": -6.0, "cluck": -9.0, "bleat": -9.0, "bark": -8.0,
}
const LOOP_DB := -12.0

var muted := false:
	set(value):
		muted = value
		if muted:
			for voice in _voices:
				voice.stop()
		_apply_loop_volume()

var _cache := {}
var _voices: Array[AudioStreamPlayer] = []
var _beds: Array[AudioStreamPlayer] = []  # day, night
var _next := 0
var _night := false
var _mix := 0.0  # 0 day, 1 night
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 7
	for i in VOICES:
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		_voices.append(voice)
	for i in 2:
		var bed := AudioStreamPlayer.new()
		add_child(bed)
		_beds.append(bed)
	if DisplayServer.get_name() == "headless":
		return
	for sound in NAMES:
		stream(sound)
	for i in 2:
		_beds[i].stream = stream(LOOPS[i])
		_beds[i].play()
	_apply_loop_volume()


func _process(delta: float) -> void:
	var goal := 1.0 if _night else 0.0
	if _mix != goal:
		_mix = move_toward(_mix, goal, delta * 0.4)
		_apply_loop_volume()


func play(sound: String) -> void:
	if muted or not NAMES.has(sound) or DisplayServer.get_name() == "headless" or _voices.is_empty():
		return
	var voice := _voices[_next]
	_next = (_next + 1) % _voices.size()
	voice.stream = stream(sound)
	voice.volume_db = VOLUMES.get(sound, -4.0)
	var spread := 0.14 if sound == "step" else 0.04
	voice.pitch_scale = _rng.randf_range(1.0 - spread, 1.0 + spread)
	voice.play()


func set_night(on: bool) -> void:
	_night = on


func is_night() -> bool:
	return _night


func _apply_loop_volume() -> void:
	for i in _beds.size():
		var share := _mix if i == 1 else 1.0 - _mix
		_beds[i].volume_db = -80.0 if muted or share <= 0.001 else LOOP_DB + linear_to_db(share)


## Returns the (cached) stream for a sound name or "day" / "night"; null if unknown.
func stream(sound: String) -> AudioStreamWAV:
	if _cache.has(sound):
		return _cache[sound]
	var data := PackedFloat32Array()
	match sound:
		"swing": data = _noise(0.22, 0.08, 0.45, 0.5, 0.55)
		"hit":
			data = _noise(0.16, 0.5, 0.15, 0.02, 0.6)
			_add(data, _tone(0.16, 150, 55, 0.8), 0)
		"hurt":
			data = _tone(0.28, 320, 140, 0.55, 0.35)
			_add(data, _noise(0.1, 0.3, 0.1, 0.02, 0.3), 0)
		"coin":
			data = _silence(0.34)
			_add(data, _bell(0.1, 988, 0.4), 0)
			_add(data, _bell(0.27, 1319, 0.45), int(0.07 * RATE))
		"pickup":
			data = _tone(0.18, 420, 900, 0.45)
		"chest":
			data = _silence(0.9)
			_add(data, _tone(0.3, 90, 140, 0.35, 0.6), 0)
			for i in 4:
				var note: float = [523.0, 659.0, 784.0, 1047.0][i]
				_add(data, _bell(0.45, note, 0.25), int((0.22 + i * 0.08) * RATE))
		"quest":
			data = _silence(1.3)
			for i in 4:
				_add(data, _bell(0.8, [392.0, 523.0, 659.0, 784.0][i], 0.3), int(i * 0.13 * RATE))
		"step": data = _noise(0.09, 0.18, 0.05, 0.05, 0.7)
		"death":
			data = _tone(0.75, 260, 50, 0.55, 0.3)
			_add(data, _noise(0.5, 0.12, 0.04, 0.05, 0.35), int(0.2 * RATE))
		"bleat": data = _voice_call(0.55, 420, 380, 17.0, 0.8, 0.4)
		"bark":
			data = _silence(0.36)
			_add(data, _voice_call(0.13, 480, 260, 40.0, 0.3, 0.55), 0)
			_add(data, _voice_call(0.14, 450, 230, 40.0, 0.3, 0.5), int(0.19 * RATE))
		"cluck":
			data = _silence(0.42)
			for i in 3:
				_add(data, _tone(0.06, 700 + i * 60, 420, 0.35, 0.4), int(i * 0.11 * RATE))
		"anvil":
			data = _bell(0.8, 1180, 0.4)
			_add(data, _bell(0.6, 1873, 0.25), 0)
			_add(data, _noise(0.04, 0.9, 0.5, 0.0, 0.4), 0)
		"ui": data = _bell(0.09, 660, 0.35)
		"day": data = _loop_day()
		"night": data = _loop_night()
		_: return null
	var wav := _wav(data, LOOPS.has(sound))
	_cache[sound] = wav
	return wav


func _silence(seconds: float) -> PackedFloat32Array:
	var data := PackedFloat32Array()
	data.resize(int(seconds * RATE))
	return data


## Pitch sweep from f0 to f1; grit mixes in a square wave.
func _tone(
		seconds: float, f0: float, f1: float,
		gain: float, grit: float = 0.0) -> PackedFloat32Array:
	var data := _silence(seconds)
	var n := data.size()
	var phase := 0.0
	for i in n:
		var t := float(i) / n
		phase += TAU * lerpf(f0, f1, t) / RATE
		var s := sin(phase)
		s = lerpf(s, signf(s) * 0.6, grit)
		var env := minf(1.0, i / (RATE * 0.006)) * (1.0 - t) * (1.0 - t)
		data[i] = s * env * gain
	return data


func _bell(seconds: float, freq: float, gain: float) -> PackedFloat32Array:
	var data := _silence(seconds)
	var n := data.size()
	for i in n:
		var t := float(i) / RATE
		var w := TAU * freq * t
		var s := sin(w) + 0.35 * sin(w * 2.76) * exp(-t * 9.0) + 0.2 * sin(w * 2.0)
		var env := minf(1.0, t / 0.003) * exp(-t * 5.0 / seconds) * minf(1.0, (n - i) / (RATE * 0.01))
		data[i] = s * env * gain / 1.4
	return data


## Low-passed noise. The filter opens from c0 to c1; attack is the fraction of fade in.
func _noise(
		seconds: float, c0: float, c1: float, attack: float, gain: float) -> PackedFloat32Array:
	var data := _silence(seconds)
	var n := data.size()
	var low := 0.0
	for i in n:
		var t := float(i) / n
		low += (_rng.randf_range(-1.0, 1.0) - low) * lerpf(c0, c1, t)
		var env := minf(1.0, t / maxf(attack, 0.005)) * (1.0 - t) * (1.0 - t)
		data[i] = low * env * gain * 1.6
	return data


## Animal voice: wavering saw with tremolo.
func _voice_call(
		seconds: float, f0: float, f1: float,
		rate: float, depth: float, gain: float) -> PackedFloat32Array:
	var data := _silence(seconds)
	var n := data.size()
	var phase := 0.0
	var low := 0.0
	for i in n:
		var t := float(i) / n
		var wobble := sin(TAU * rate * i / RATE)
		phase += lerpf(f0, f1, t) * (1.0 + 0.03 * wobble) / RATE
		low += ((fposmod(phase, 1.0) * 2.0 - 1.0) - low) * 0.35
		var env := sin(PI * t) * (1.0 - depth * 0.5 * (1.0 + wobble))
		data[i] = low * env * gain * 1.5
	return data


## Plucked string (Karplus-Strong), the lute of the music loops.
func _pluck(freq: float, seconds: float, gain: float) -> PackedFloat32Array:
	var data := _silence(seconds)
	var n := data.size()
	var period := maxi(2, int(RATE / freq))
	var ring := PackedFloat32Array()
	ring.resize(period)
	var low := 0.0
	for i in period:
		low += (_rng.randf_range(-1.0, 1.0) - low) * 0.5
		ring[i] = low
	for i in n:
		var j := i % period
		var s := ring[j]
		ring[j] = (s + ring[(j + 1) % period]) * 0.4975
		data[i] = s * gain * minf(1.0, (n - i) / (RATE * 0.05))
	return data


func _wind(data: PackedFloat32Array, gain: float) -> void:
	var n := data.size()
	var low := 0.0
	var lower := 0.0
	var fade := RATE
	var wind := PackedFloat32Array()
	wind.resize(n + fade)
	for i in wind.size():
		low += (_rng.randf_range(-1.0, 1.0) - low) * 0.05
		lower += (low - lower) * 0.05
		wind[i] = lower * gain * 4.0
	for i in n:
		var s := wind[i]
		if i < fade:
			# Crossfade the overhang into the start so the loop has no seam.
			s = lerpf(wind[n + i], s, float(i) / fade)
		data[i] += s * (0.7 + 0.3 * sin(TAU * 2.0 * i / n))


func _midi(note: int) -> float:
	return 440.0 * pow(2.0, (note - 69) / 12.0)


func _loop_day() -> PackedFloat32Array:
	var beat := 0.34
	var data := _silence(beat * 32)
	_wind(data, 0.12)
	var melody: Array[int] = [
		74, 0, 77, 79, 81, 0, 79, 77, 76, 0, 72, 0, 74, 76, 77, 0,
		74, 0, 77, 79, 81, 0, 84, 81, 79, 77, 76, 72, 74, 0, 0, 0,
	]
	for i in melody.size():
		if melody[i] > 0:
			_add(data, _pluck(_midi(melody[i]), 0.9, 0.22), int(i * beat * RATE), true)
	var bass: Array[int] = [50, 50, 48, 50, 50, 53, 48, 50]
	for i in bass.size():
		_add(data, _pluck(_midi(bass[i]), 1.3, 0.3), int(i * 4 * beat * RATE), true)
		_add(data, _pluck(_midi(bass[i] + 7), 1.0, 0.16), int((i * 4 + 2) * beat * RATE), true)
	for at: float in [1.3, 4.9, 5.2, 8.8]:
		_add(data, _tone(0.12, 2600, 3500, 0.06), int(at * RATE), true)
		_add(data, _tone(0.09, 3100, 2500, 0.05), int((at + 0.16) * RATE), true)
	return data


func _loop_night() -> PackedFloat32Array:
	var data := _silence(12.0)
	_wind(data, 0.16)
	var notes: Array[int] = [62, 69, 65, 64, 60, 62]
	for i in notes.size():
		_add(data, _pluck(_midi(notes[i]), 2.2, 0.18), int(i * 2.0 * RATE), true)
	var chirp := _silence(0.22)
	for i in chirp.size():
		var t := float(i) / RATE
		chirp[i] = sin(TAU * 4300.0 * t) * maxf(0.0, sin(TAU * 27.0 * t)) * 0.05
	var at := 0.2
	while at < 12.0:
		_add(data, chirp, int(at * RATE), true)
		at += _rng.randf_range(0.45, 0.8)
	return data


func _add(
		into: PackedFloat32Array, part: PackedFloat32Array,
		offset: int, wrap: bool = false) -> void:
	# Packed arrays are passed by reference in GDScript 4, so this writes into the caller's array.
	var n := into.size()
	for i in part.size():
		var j := offset + i
		if j >= n:
			if not wrap:
				return
			j %= n
		into[j] += part[i]


func _wav(data: PackedFloat32Array, loop: bool) -> AudioStreamWAV:
	var peak := 0.0
	for s in data:
		peak = maxf(peak, absf(s))
	var scale := 32000.0 * minf(1.0, 0.9 / maxf(peak, 0.001))
	var bytes := PackedByteArray()
	bytes.resize(data.size() * 2)
	for i in data.size():
		bytes.encode_s16(i * 2, int(data[i] * scale))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = bytes
	if loop:
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		# loop_end is inclusive: the mixer reads that frame, so it must be the last one.
		wav.loop_end = data.size() - 1
	return wav


func _exit_tree() -> void:
	for player in _voices + _beds:
		player.stop()
		player.stream = null
	_cache.clear()
