# Game clock plus sun and ambient lighting. The owner calls advance(dt) each frame.
extends Node

const DAY_SKY := Color(0.55, 0.75, 0.95)
const NIGHT_SKY := Color(0.04, 0.06, 0.14)
const DUSK_SUN := Color(1.0, 0.6, 0.35)
const NOON_SUN := Color(1.0, 0.95, 0.85)
const MOON := Color(0.45, 0.55, 0.85)

var hour: float = 8.0
var day: int = 1
var day_length: float = 600.0

var _sun: DirectionalLight3D
var _env: Environment


func setup(sun: DirectionalLight3D, env: Environment) -> void:
	_sun = sun
	_env = env
	if _env:
		_env.background_mode = Environment.BG_COLOR
		_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	advance(0.0)


func advance(dt: float) -> void:
	if dt > 0.0 and is_finite(dt) and day_length > 0.0:
		hour += dt * 24.0 / day_length
	day += floori(hour / 24.0)
	hour = fposmod(hour, 24.0)
	_apply_light()


func is_night() -> bool:
	return hour < 6.0 or hour >= 20.0


func _apply_light() -> void:
	# 0 at night, 1 in daytime, blending over two hours at dawn and dusk.
	var light := smoothstep(5.0, 7.0, hour) * (1.0 - smoothstep(19.0, 21.0, hour))
	if is_instance_valid(_sun):
		var arc := clampf((hour - 6.0) / 14.0, 0.0, 1.0)
		var height := sin(arc * PI)
		var sun_color := DUSK_SUN.lerp(NOON_SUN, height)
		if is_night():
			_sun.rotation_degrees = Vector3(-50.0, 30.0, 0.0)
		else:
			_sun.rotation_degrees = Vector3(-(12.0 + 50.0 * height), lerpf(-70.0, 70.0, arc), 0.0)
		_sun.light_color = MOON.lerp(sun_color, light)
		_sun.light_energy = lerpf(0.25, 1.1, light)
	if _env:
		_env.background_color = NIGHT_SKY.lerp(DAY_SKY, light)
		_env.ambient_light_color = MOON.lerp(Color(0.8, 0.82, 0.9), light)
		_env.ambient_light_energy = lerpf(0.35, 0.7, light)
