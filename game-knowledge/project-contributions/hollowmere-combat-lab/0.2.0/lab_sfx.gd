extends Node
## Small subset of exact original Hollowmere fx/sfx.gd procedural effect
## waveforms, adapted to a bounded four-voice duel. No songs/music/ambience.
const RATE:=22050
const NAMES:=["swing","hit","hurt","dodge","death"]
var voices:Array[AudioStreamPlayer]=[]
var streams:Dictionary={}
var enabled:=true
var played:Dictionary={}
var rng:=RandomNumberGenerator.new()
var cursor:=0
func _ready()->void:
	for i in 4:
		var player:=AudioStreamPlayer.new();player.volume_db=-14.0;add_child(player);voices.append(player)
	for key:String in NAMES:streams[key]=_stream(key)
func enable(value:bool)->void:
	enabled=value
	if not value:stop()
func stop()->void:
	for p:AudioStreamPlayer in voices:
		p.stop();p.stream=null
func cue(key:String,pitch:=1.0)->void:
	if not enabled or not streams.has(key):return
	played[key]=int(played.get(key,0))+1
	# Dummy headless mixer is not acoustic proof; keep only cue dispatch/PCM
	# checks there and avoid engine audio teardown retaining playback refs.
	if DisplayServer.get_name()=="headless":return
	var player:AudioStreamPlayer=voices[cursor];cursor=(cursor+1)%voices.size()
	for voice:AudioStreamPlayer in voices:
		if not voice.playing:player=voice;break
	player.stop();player.stream=streams[key];player.pitch_scale=clampf(pitch,0.75,1.25);player.play()
func _stream(sound:String)->AudioStreamWAV:
	rng.seed=sound.hash()+1701
	var data:=PackedFloat32Array()
	match sound:
		"swing":
			data=_noise(0.22,0.04,0.28,0.34,0.62)
			_add(data,_noise(0.09,0.40,0.08,0.12,0.25),int(0.045*RATE))
		"hit":
			data=_noise(0.19,0.60,0.08,0.02,0.5)
			_add(data,_tone(0.18,165,60,0.8),0)
			_add(data,_bell(0.13,735,0.28),0)
			_add(data,_noise(0.07,0.15,0.05,0.04,0.22),int(0.05*RATE))
		"hurt":
			data=_tone(0.28,320,140,0.55,0.35)
			_add(data,_noise(0.1,0.3,0.1,0.02,0.3),0)
		"dodge":
			data=_noise(0.27,0.035,0.18,0.18,0.55)
			_add(data,_tone(0.11,160,75,0.16),int(0.08*RATE))
		"death":
			data=_tone(0.75,260,50,0.55,0.3)
			_add(data,_noise(0.5,0.12,0.04,0.05,0.35),int(0.2*RATE))
	var peak:=0.0
	for s in data:peak=maxf(peak,absf(s))
	var scale:=32000.0*minf(1.0,0.9/maxf(peak,0.001))
	var bytes:=PackedByteArray();bytes.resize(data.size()*2)
	for i in data.size():bytes.encode_s16(i*2,int(data[i]*scale))
	var wav:=AudioStreamWAV.new();wav.format=AudioStreamWAV.FORMAT_16_BITS;wav.mix_rate=RATE;wav.data=bytes;wav.set_meta("peak_bound",peak*scale/32768.0);return wav
func _silence(seconds:float)->PackedFloat32Array:
	var data:=PackedFloat32Array();data.resize(int(seconds*RATE));return data
func _tone(seconds:float,f0:float,f1:float,gain:float,grit:=0.0)->PackedFloat32Array:
	var data:=_silence(seconds);var n:=data.size();var phase:=0.0
	for i in n:
		var t:=float(i)/n;phase+=TAU*lerpf(f0,f1,t)/RATE
		var s:=sin(phase);s=lerpf(s,signf(s)*0.6,grit)
		var env:=minf(1.0,i/(RATE*0.006))*(1.0-t)*(1.0-t);data[i]=s*env*gain
	return data
func _bell(seconds:float,freq:float,gain:float)->PackedFloat32Array:
	var data:=_silence(seconds);var n:=data.size()
	for i in n:
		var t:=float(i)/RATE;var w:=TAU*freq*t
		var s:=sin(w)+0.35*sin(w*2.76)*exp(-t*9.0)+0.2*sin(w*2.0)
		var env:=minf(1.0,t/0.003)*exp(-t*5.0/seconds)*minf(1.0,(n-i)/(RATE*0.01));data[i]=s*env*gain/1.4
	return data
func _noise(seconds:float,c0:float,c1:float,attack:float,gain:float)->PackedFloat32Array:
	var data:=_silence(seconds);var n:=data.size();var low:=0.0
	for i in n:
		var t:=float(i)/n;low+=(rng.randf_range(-1.0,1.0)-low)*lerpf(c0,c1,t)
		var env:=minf(1.0,t/maxf(attack,0.005))*(1.0-t)*(1.0-t);data[i]=low*env*gain*1.6
	return data
func _add(data:PackedFloat32Array,other:PackedFloat32Array,offset:int)->void:
	for i in mini(other.size(),maxi(0,data.size()-offset)):
		data[i+offset]+=other[i]

func _exit_tree()->void:stop()
