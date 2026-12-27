# Medieval village demo: module contract

Godot 4.8, `gl_compatibility`, landscape 1280x720, Android. GDScript with static types where cheap.
No `class_name` (load with `preload`). No third-party addons. Headless tests must not print ERROR or SCRIPT ERROR.

`studio/build_demo.py` assembles `build/medieval-village/`:
`res://framework/` <- `game-core/godot/framework/`, `res://procgen/` <- `game-core/godot/procgen/`,
`res://fx/` <- `game-core/godot/feel/`, `res://assets/` <- `game-assets/medieval-demo/`, `res://` <- this folder.

Every module folder has `module.json` (name, version, files, depends, engine, platforms, config, interface,
performance, limitations, license "MIT-studio", tests, compatible) and a headless test `*_test.gd`
(`extends SceneTree`, prints `N checks, 0 failures`, `quit(1)` on failure). Tests preload with relative paths.

## framework/
- `event_bus.gd` RefCounted: `on(event,cb)`, `off(event,cb)`, `emit_event(event, data:={})`
- `state_machine.gd` RefCounted: `add_state(name, enter:=Callable(), update:=Callable(), exit:=Callable())`, `go(name)`, `update(dt)`, `state:String`, `time_in_state:float`
- `object_pool.gd` RefCounted: `_init(factory:Callable, reset:=Callable())`, `acquire()`, `release(obj)`, `size()`
- `inventory.gd` RefCounted: `add(id,n:=1)`, `remove(id,n:=1)->bool`, `count(id)->int`, `items()->Dictionary`, `to_dict()`, `from_dict(d)`
- `health.gd` RefCounted: `_init(max_hp:=100, armor:=0)`, `hp`, `max_hp`, `damage(amount, blocking:=false)->int` (dealt), `heal(n)`, `is_dead()`, `to_dict()`, `from_dict(d)`
- `cooldown.gd` RefCounted: `_init(seconds)`, `tick(dt)`, `ready()->bool`, `use()->bool`
- `npc_brain.gd` static `choose(hour:float, npc:Dictionary, ctx:Dictionary)->Dictionary` = `{action, target:Vector3}`;
  actions `sleep work eat socialize wander flee`; `ctx={position, square, danger_at}` (`danger_at` Vector3 or null). Utility scoring using `npc.personality`.
- `day_night.gd` Node: `hour`, `day`, `day_length` (seconds), `setup(sun:DirectionalLight3D, env:Environment)`, `advance(dt)`, `is_night()`
- `quest_log.gd` RefCounted: `setup(quests:Array)`, `active()->Array`, `all()->Array`, `progress(type, target, n:=1)->Array` (ids completed now), `to_dict()`, `from_dict(d)`

## procgen/world_gen.gd
`static generate(seed:int, config:={})->Dictionary`, `static validate(world)->Array` (problem strings, empty = valid).
All positions are `Vector3` with y=0. Same seed gives an identical result.
```
{seed, size (half extent, about 42), square:Vector3, spawn:Vector3, roads:[[Vector3,...]],
 buildings:[{id, asset, kind, pos, rot_y, scale, radius}],
 props:[{asset, pos, rot_y, scale, radius}],            # radius 0 = walk through
 npcs:[{id, name, occupation, age, model, home, work, personality:{sociable,diligent,brave}, friends:[id], line}],
 animals:[{id, species, pos, home_radius}],             # sheep dog chicken
 camp:{pos, enemies:[{id, model, pos, hp, damage}]},    # Skeleton_Warrior, Skeleton_Minion
 loot:[{id, item, pos}], chest:{pos, loot:{coins, potion}},
 quests:[{id, title, giver (npc id), type: collect|defeat|talk|visit, target, count, reward:{coins}, requires:[id]}]}
```
`kind`: home tavern blacksmith church market windmill tower well. NPC `model`: Smith Mage Rogue Barbarian Knight.
`asset` = file name without extension in `assets/props/` (`building_tavern_red`, `tree_single_A`, `torch_lit`, ...).
Quest targets: collect = a loot `item`; defeat = `"skeleton"`; talk = npc id; visit = `"camp"` or a building kind.
Scales that match 1.8 m characters: buildings 4, trees 3.5, rocks 3, barrels/crates/sacks 5, fences 2.4,
tent 5, mountains 12 (place beyond `size`), chest 0.7, torch 1.2. `validate` checks building overlap, grid
reachability from `square` to spawn/camp/chest/loot/npc homes and work, and that every quest can be finished.

## fx/
- `game_feel.gd` Node: `reduced_motion:bool`, `hit_stop(s:=0.06)`, `shake(strength)`, `camera_offset()->Vector3`,
  `burst(parent:Node3D, at:Vector3, color:Color, amount:=16)` (pooled CPUParticles3D), `popup(parent, at, text, color)`, `haptic(ms)`
- `sfx.gd` Node: `play(name)` for swing hit hurt coin pickup chest quest step death bleat bark cluck anvil ui;
  `set_night(on:bool)`; `muted`. All sounds and a short looping ambience/music are synthesized into `AudioStreamWAV` (no files).
- `hud.gd` CanvasLayer: signals `attack_pressed interact_pressed inventory_pressed dodge_pressed save_pressed`;
  `move_vector()->Vector2` (virtual stick plus WASD/arrows; x right, y down); `set_health(hp,max)`, `set_coins(n)`,
  `set_quests(list of {title,progress,count,done})`, `set_clock(hour,day)`, `toast(text)`, `show_dialog(who,text)`,
  `set_prompt(text)`, `toggle_inventory(items:Dictionary)`, `show_banner(title,text)`.
  Keys: Space attack, E interact, I inventory, Shift dodge, F5 save. Multi-touch, safe margins, medieval theme.

## Model clips (models face +Z; character scale 0.75 in game, animals 1.0)
KayKit characters and skeletons: `Idle Walking_A Running_A 1H_Melee_Attack_Slice_Horizontal 1H_Melee_Attack_Chop Hit_A Death_A Cheer Interact PickUp Sit_Floor_Idle Dodge_Forward Block Unarmed_Idle`.
Smith: `kk_Idle kk_Walking_A kk_Cheer kk_Interact kk_1H_Melee_Attack_Chop talk`. Animals: `idle walk`.
