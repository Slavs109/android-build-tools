extends RefCounted
## One-metre grid navigation over circular blockers.

var grid := AStarGrid2D.new()
var half := 0

func setup(size: float, blockers: Array, margin := 0.45) -> void:
	half = int(ceil(size))
	grid.region = Rect2i(-half, -half, half * 2 + 1, half * 2 + 1)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for b in blockers:
		var r: float = b.radius + margin
		for x in range(int(floor(b.pos.x - r)), int(ceil(b.pos.x + r)) + 1):
			for z in range(int(floor(b.pos.z - r)), int(ceil(b.pos.z + r)) + 1):
				var cell := Vector2i(x, z)
				if grid.is_in_boundsv(cell) and Vector2(x - b.pos.x, z - b.pos.z).length() < r:
					grid.set_point_solid(cell)

func open_cell(p: Vector3) -> Vector2i:
	var c := Vector2i(clampi(roundi(p.x), -half, half), clampi(roundi(p.z), -half, half))
	for r in range(0, 10):
		for dx in range(-r, r + 1):
			for dz in range(-r, r + 1):
				var n := c + Vector2i(dx, dz)
				if grid.is_in_boundsv(n) and not grid.is_point_solid(n):
					return n
	return c

func path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	for id in grid.get_id_path(open_cell(from), open_cell(to), true):
		out.append(Vector3(id.x, 0, id.y))
	if out.size() > 1:
		out.remove_at(0)
	return out
