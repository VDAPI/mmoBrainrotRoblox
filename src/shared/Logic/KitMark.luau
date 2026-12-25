--!strict
-- 2026-12-25 (owner: the Royal Ramp's paving 3.5 times too large, through the houses): the marker cube of a Blender kit
-- model. Its GLB's `<name>__ref`, 1 stud a side, counts in every size the data gives; the sorted import has none
-- (tools/studio/sort_imports.luau). Where it reached past the model, its centre from the middle of the model's own box
-- is the import's attribute `Mark`, or stands in Data/KitMarks for those sorted before. Pure; Util/KitAssets uses it.

local KitMarks = require("../Data/KitMarks")

local KitMark = {}

KitMark.ATTRIBUTE = "Mark"
KitMark.SIZE = 1

-- The marker's centre from the middle of the model's own box, or nil when it lies inside it.
function KitMark.of(name: string): { number }?
	return KitMarks[name]
end

-- The size the data means: a box `size` with the marker at `mark`, and how far its middle moves.
function KitMark.box(size: { number }, mark: { number }): ({ number }, { number })
	local full, shift = {}, {}
	for i = 1, 3 do
		local lo = math.min(-size[i] / 2, mark[i] - KitMark.SIZE / 2)
		local hi = math.max(size[i] / 2, mark[i] + KitMark.SIZE / 2)
		full[i] = hi - lo
		shift[i] = (lo + hi) / 2
	end
	return full, shift
end

return KitMark
