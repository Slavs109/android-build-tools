extends SceneTree
## Standalone regression coverage for Tiny Kingdom's reusable canvas budget.
const VFX=preload("res://vfx_budget.gd")
var total:=0
var bad:=0

func check(ok:bool, what:String):
	total+=1
	if not ok:
		bad+=1
		print("FAILED ",what)

func particle(kind:String, number:=0) -> Array:
	return [Vector2(number,0),Vector2.ZERO,1.0,1.0,kind,8.0,0.0]

func _init():
	for low in [false,true]:
		var bits:Array=[]
		var cap:=VFX.capacity(low)
		var reserve:=VFX.LOW_RESERVE if low else VFX.HIGH_RESERVE
		for i in cap*3: VFX.push(bits,particle("dust",i),low)
		check(bits.size()==cap-reserve,"Decorative emissions leave room for important cues")
		for i in reserve: check(VFX.push(bits,particle("ring",i),low),"Critical cue admitted")
		check(bits.size()==cap,"Every reserved slot can be used")
		check(not VFX.push(bits,particle("smoke"),low),"Decorations cannot evict critical cues")
		for i in cap*3:
			check(VFX.push(bits,particle("fx:lightning",i),low),"New spell always admitted")
			check(bits.size()==cap,"Hard capacity enforced under critical storm")
		check(bits.all(func(p): return VFX.essential(p[4])),"Decorations evicted before cues")
		check(bits.back()[0]==Vector2(cap*3-1,0),"Most recent feedback survives")
	var crowded:Array=[]
	for i in VFX.HIGH_CAP: VFX.push(crowded,particle("ring",i),false)
	VFX.trim(crowded,true)
	check(crowded.size()==VFX.LOW_CAP,"Lowering quality trims immediately")
	check(crowded.back()[0]==Vector2(VFX.HIGH_CAP-1,0),"Newest critical cue survives downgrade")
	print("Standalone VFX budget: %d checks, %d failures"%[total,bad])
	quit(1 if bad else 0)
