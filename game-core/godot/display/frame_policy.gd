extends RefCounted
static func screen_limit(hz:float) -> int:
	if hz>=119: return 120
	if hz>0 and hz<55: return 30
	return 60

static func sustainable(limit:int, fps:float) -> int:
	if fps<43: return 30
	if limit==120 and fps<90: return 60
	return limit
