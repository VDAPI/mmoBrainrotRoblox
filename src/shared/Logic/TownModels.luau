--!strict
-- 2026-12-16: the whole Blender buildings of the city (Data/Town/models.luau and the generated Data/Town/Models/*) on
-- the plan: the ground under and around them (TownTerrain takes it into the plan's height), their footprints (no
-- lamp, decoration or logout spot inside), their sign and arrival points. Pure; Util/TownModels places the models.
--
-- The ground: inside a model's grid the height is the grid's (bilinear between its nodes, y + Blender z); outside it
-- the plan's height comes back over `blend` studs (smoothstep), from the grid's nearest edge.

local ModelFrame = require("./ModelFrame")
local TerrainLayers = require("./TerrainLayers")
local Town = require("../Data/Town")

local TownModels = {}

type Model = Town.TownModel

-- 2026-12-23 (miasto-lzejsze): a statue lower than this stands in a wall's niche and takes its class's `small` figure
TownModels.SMALL_STATUE = 6

-- The figure for a spot `height` studs tall: the class's small one (nil when it has none or the spot is a big one).
function TownModels.smallStatue(kind: Town.ModelStatueKind, height: number)
	return if height < TownModels.SMALL_STATUE then kind.small else nil
end

-- 2026-12-16 (miasto-R03): a node the model does not shape (Data/Town/Models, tools/kit/town_models.py NONE)
local NONE = -900

-- The grid's height at the Blender point (bilinear between its nodes; a NONE node counts as `plan`, the plan's
-- height there relative to the model) and whether any of the four nodes is the model's own.
local function gridAt(model: Model, bx: number, by: number, plan: number): (number, boolean)
	local g = model.geo.grid
	local fx = math.clamp((bx - g.x0) / g.step, 0, g.nx - 1)
	local fy = math.clamp((by - g.y0) / g.step, 0, g.ny - 1)
	local i0, j0 = math.min(math.floor(fx), g.nx - 2), math.min(math.floor(fy), g.ny - 2)
	local tx, ty = fx - i0, fy - j0
	local own = false
	local function h(i: number, j: number): number
		local v = g.h[j * g.nx + i + 1]
		if v <= NONE then
			return plan
		end
		own = true
		return v
	end
	local a = h(i0, j0) + (h(i0 + 1, j0) - h(i0, j0)) * tx
	local b = h(i0, j0 + 1) + (h(i0 + 1, j0 + 1) - h(i0, j0 + 1)) * tx
	return a + (b - a) * ty, own
end

-- Studs from the Blender point to the grid's cells (0 inside; the cells reach half a step past the outer nodes).
local function gridDist(model: Model, bx: number, by: number): number
	local g = model.geo.grid
	local half = g.step / 2
	local x0, x1 = g.x0 - half, g.x0 + (g.nx - 1) * g.step + half
	local y0, y1 = g.y0 - half, g.y0 + (g.ny - 1) * g.step + half
	local dx = math.max(x0 - bx, 0, bx - x1)
	local dy = math.max(y0 - by, 0, by - y1)
	return math.sqrt(dx * dx + dy * dy)
end

-- How far from its origin a model's grid and blend reach (a quick test before turning a point into its frame).
local reach: { [Model]: number } = {}
for _, model in Town.models do
	local g = model.geo.grid
	local far = 0
	for _, x in { g.x0 - g.step, g.x0 + g.nx * g.step } do
		for _, y in { g.y0 - g.step, g.y0 + g.ny * g.step } do
			far = math.max(far, math.sqrt(x * x + y * y))
		end
	end
	reach[model] = far + model.blend
end

-- The ground at the map point (x, z) where a model shapes it, given the plan's height `h` there: (height, inside the
-- grid) or nil when no model reaches the point.
function TownModels.ground(x: number, z: number, h: number): (number?, boolean)
	-- 2026-12-16: a model's own grid wins over a neighbour's blend (the arena's wide blend reaches the Champions'
	-- Square); else the first model whose blend reaches the point, as before
	local blended: number? = nil
	for _, model in Town.models do
		local far = reach[model]
		if (x - model.x) ^ 2 + (z - model.z) ^ 2 > far * far then
			continue
		end
		local bx, by = ModelFrame.toLocal(model, x, z)
		local d = gridDist(model, bx, by)
		local rel, own = gridAt(model, bx, by, h - model.y)
		-- 2026-12-16 (Studio, plan B: the Cloth Hall's grid of plan A fell to the river, under the water of the Isle's
		-- edge): a `raise` model's ground never goes below the plan's
		if (model :: any).raise then
			rel = math.max(rel, h - model.y)
		end
		if not own then
			continue -- only nodes the model leaves to the plan (round a building without its own ground)
		elseif d <= 0 then
			return model.y + rel, true
		elseif d < model.blend and blended == nil then
			local edge = model.y + rel
			blended = edge + (h - edge) * TerrainLayers.smoothstep(d / model.blend)
		end
	end
	return blended, false
end

-- Is the map point inside a model's footprint (its core rects, grown by `margin` studs)?
function TownModels.inCore(x: number, z: number, margin: number?): boolean
	local m = margin or 0
	for _, model in Town.models do
		local bx, by = ModelFrame.toLocal(model, x, z)
		for _, r in model.geo.core do
			if bx >= r[1] - m and bx <= r[3] + m and by >= r[2] - m and by <= r[4] + m then
				return true
			end
		end
	end
	return false
end

-- The footprint rects of a model as map quads ({ {x, z} x 4 }).
function TownModels.corePolys(model: Model): { { { number } } }
	local out = {}
	for _, r in model.geo.core do
		local poly = {}
		for _, c in { { r[1], r[2] }, { r[3], r[2] }, { r[3], r[4] }, { r[1], r[4] } } do
			local x, z = ModelFrame.point(model, c[1], c[2])
			table.insert(poly, { x, z })
		end
		table.insert(out, poly)
	end
	return out
end

-- 2026-12-22 (R15 audit): the client behaviour (Fx) of a model's light holder (Util/TownModels): warm lanterns and
-- fires are "lamp" (on at night, TownFxController), cold and coloured glows "light" (on all day); both go through the
-- light budget (RegionLightController, Util/LightBudget) and count in tools/PerfCells.
function TownModels.lightTag(color: string): string
	local r = tonumber(string.sub(color, 2, 3), 16) or 0
	local b = tonumber(string.sub(color, 6, 7), 16) or 0
	return if r >= 0xE0 and b < 0x90 then "lamp" else "light"
end

-- Map point (x, z) of a model's Blender point.
function TownModels.point(model: Model, p: { number }): (number, number)
	return ModelFrame.point(model, p[1], p[2])
end

-- Where a model's signpost stands: (x, z, facing = the building's front).
function TownModels.sign(model: Model): (number, number, number)
	-- R06: a placement may move the sign (the cathedral's and the guildhall's stood on their own stairs)
	local p = (model :: any).sign or model.geo.sign
	local x, z = ModelFrame.point(model, p[1], p[2])
	return x, z, model.rot
end

-- 2026-12-16 (Studio, plan B: the cathedral's, the guildhall's and the infirmary's signs stood on their stairs): the
-- way in before a model in Blender units { x0, y0, x1, y1 }: its core rect nearest the arrival point (the stairs or
-- the porch), stretched out to `LANE_AHEAD` studs past the arrival. A front wider than LANE_WIDE (a yard's whole side)
-- keeps only its middle LANE_DOOR studs. No signpost board and no street lamp stands in it (tests/townmodels).
TownModels.LANE_AHEAD = 4
TownModels.LANE_WIDE = 30
TownModels.LANE_DOOR = 12
function TownModels.entranceLane(model: Model): { number }
	local ax, ay = model.geo.arrive[1], model.geo.arrive[2]
	local best, bestD = model.geo.core[1], math.huge
	for _, r in model.geo.core do
		local cx, cy = math.clamp(ax, r[1], r[3]), math.clamp(ay, r[2], r[4])
		local d = (cx - ax) ^ 2 + (cy - ay) ^ 2
		if d < bestD then
			best, bestD = r, d
		end
	end
	local r = best
	local cx, cy = (r[1] + r[3]) / 2, (r[2] + r[4]) / 2
	local ahead = TownModels.LANE_AHEAD
	local function narrow(a: number, b: number): (number, number)
		if b - a > TownModels.LANE_WIDE then
			local mid = (a + b) / 2
			return mid - TownModels.LANE_DOOR / 2, mid + TownModels.LANE_DOOR / 2
		end
		return a, b
	end
	if math.abs(ax - cx) > math.abs(ay - cy) then
		local y0, y1 = narrow(r[2], r[4])
		if ax < cx then
			return { math.min(ax - ahead, r[1]), y0, r[3], y1 }
		end
		return { r[1], y0, math.max(ax + ahead, r[3]), y1 }
	end
	local x0, x1 = narrow(r[1], r[3])
	if ay < cy then
		return { x0, math.min(ay - ahead, r[2]), x1, r[4] }
	end
	return { x0, r[2], x1, math.max(ay + ahead, r[4]) }
end

-- Is the map point in the way in before any model (TownModels.entranceLane, grown by `margin` studs)?
function TownModels.inEntrance(x: number, z: number, margin: number?): boolean
	local m = margin or 0
	for _, model in Town.models do
		local bx, by = ModelFrame.toLocal(model, x, z)
		local r = TownModels.entranceLane(model)
		if bx >= r[1] - m and bx <= r[3] + m and by >= r[2] - m and by <= r[4] + m then
			return true
		end
	end
	return false
end

-- The arrival point before the building (Map Stone, /tp) and the point to face (its origin).
function TownModels.arrive(model: Model): (number, number, number, number)
	local x, z = ModelFrame.point(model, model.geo.arrive[1], model.geo.arrive[2])
	return x, z, model.x, model.z
end

return TownModels
