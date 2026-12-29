extends RefCounted
## Four original licensed native Hollowmere avatars. The lab is a melee
## training duel, not a claim of full RPG class, magic or ranged progression.
const ORDER:=["knight","barbarian","rogue","mage"]
const PROFILES:Dictionary={
	"knight":{"name":"Knight","weapon":"Sword & shield","subtitle":"Balanced duelist","file":"res://assets/characters/Knight.glb","art_role":"hero","mount_sword":false,"hp":100,"armor":2,"speed":4.0,"reach":2.6,"damage_min":16,"damage_max":24,"attack_rate":1.0,"dodge_cd":1.2,"detail":"Steady defense, familiar reach and timing."},
	"barbarian":{"name":"Barbarian","weapon":"One-handed axe","subtitle":"Power fighter","file":"res://assets/characters/Barbarian.glb","art_role":"Barbarian","mount_sword":false,"hp":110,"armor":0,"speed":3.7,"reach":2.6,"damage_min":18,"damage_max":26,"attack_rate":0.94,"dodge_cd":1.3,"detail":"More health and heavy hits, slower recovery."},
	"rogue":{"name":"Rogue","weapon":"Practice blade","subtitle":"Swift duelist","file":"res://assets/characters/Rogue.glb","art_role":"Rogue","mount_sword":true,"hp":85,"armor":1,"speed":4.5,"reach":2.4,"damage_min":14,"damage_max":22,"attack_rate":1.13,"dodge_cd":1.0,"detail":"Quick swings and evasion, lighter protection."},
	"mage":{"name":"Mage","weapon":"Training sword","subtitle":"Melee practice","file":"res://assets/characters/Mage.glb","art_role":"Mage","mount_sword":true,"hp":90,"armor":1,"speed":4.15,"reach":2.6,"damage_min":15,"damage_max":23,"attack_rate":1.04,"dodge_cd":1.1,"detail":"Light melee practice; spellcasting is not in this lab."}
}
static func has(id:String)->bool:
	return PROFILES.has(id) and ResourceLoader.exists(PROFILES[id].file)
static func profile(id:String)->Dictionary:
	return PROFILES[id].duplicate(true) if PROFILES.has(id) else {}
