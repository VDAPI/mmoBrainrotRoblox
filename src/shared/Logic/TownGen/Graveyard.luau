--!strict
-- The graveyard by the cathedral (miasto R20, 2026-12-23, art/zespol/miasto/cmentarz v5): a low wall with urn niches to
-- the inside, a lych gate in the middle of the edge nearest the cathedral (Katedralna), corner posts, a crypt, an
-- eight-sided mausoleum, walls of urns down the plot's arm, a raven on its pedestal, an old oak with a round bench, stone
-- lanterns, two fenced family plots, 82 graves of five kinds and five yews (Data/Town/graveyard, drawn for the plan's
-- concave `cemetery` plot). One Build; every piece is a kit slot "prop:grave<Kind>" (Data/Kit, 1:1, front local +Z): the
-- wall, the gate, the buildings and the oak on the server's shell level; the graves, fences, lanterns and the raven on the
-- client's detail level. The generator's pieces stand in while a model is not imported and are its collision after
-- (Kit.KEEP_PIECES "prop:grave"): plain boxes, no crossbars anywhere (no real religious symbols in the game). Five
-- lights: the gate's two lanterns, the crypt's, the mausoleum's and one at the end of the urns' walk. Pure.

local Blueprint = require("./Blueprint")
local Fill = require("./Fill")
local Palette = require("./Palette")
local Parts = require("./Parts")
local Structures = require("./Structures")
local layout = require("../../Data/Town/graveyard")

type BP = Blueprint.Blueprint
type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Graveyard = {}

Graveyard.PIECE = 10 -- the wall model's length
Graveyard.GATE_HALF = 6.4 -- the gate's half width, its piers included (the wall ends there)
Graveyard.PASSAGE_HALF = 3.1 -- half its free passage
Graveyard.LANTERN = "#FFBA6E"

local STONE = { c = "#6F6B63", m = "Slate" }
local DARK = { c = "#504D47", m = "Slate" }
local COPING = { c = "#343B47", m = "Slate" }
local WOOD = { c = "#3B2A1F", m = "Wood" }
local BARK = { c = "#3F352B", m = "Wood" }
local LEAVES = { c = "#3E5733", m = "LeafyGrass" }
local EARTH = { c = "#4E4234", m = "Ground" }

-- The stand-in and collision of each kind of grave: `size` width, height, depth and `z` of its middle.
export type Stone = { size: { number }, z: number, look: { c: string, m: string } }
Graveyard.STONES = table.freeze({
	A = { size = { 1.7, 2.6, 0.7 }, z = -1.45, look = STONE },
	B = { size = { 0.9, 2.8, 0.9 }, z = -1, look = STONE },
	C = { size = { 2, 2.7, 1.1 }, z = -1.35, look = STONE },
	D = { size = { 1.4, 1.5, 1.1 }, z = -1.25, look = STONE },
	E = { size = { 0.9, 2.9, 0.5 }, z = -1.5, look = WOOD },
}) :: { [string]: Stone }
-- the ground a grave takes, half its width and depth
Graveyard.GRAVE_HALF = table.freeze({ 1.05, 1.9 })

local function solid(bp: BP, sx: number, sy: number, sz: number, x: number, y: number, z: number, look: any)
	bp:box(sx, sy, sz, x, y, z, o(look, "shell", { q = true }))
end

-- Two roof plates, the ridge along local X.
local function roof(bp: BP, w: number, half: number, eaves: number, ridge: number, look: any)
	local pitch = math.deg(math.atan2(ridge - eaves, half))
	local len = math.sqrt((ridge - eaves) ^ 2 + half ^ 2)
	for _, s in { -1, 1 } do
		bp:rbox(w, 0.3, len, 0, (eaves + ridge) / 2, s * half / 2, s * pitch, 0, 0, o(look))
	end
end

local function wallPiece(bp: BP, len: number)
	bp:beginProp("prop:graveWall", 0, 0, 0, 1, "shell", len)
	solid(bp, len, 2.8, 1.2, 0, 1.1, 0, STONE)
	bp:box(len, 0.25, 1.6, 0, 2.45, 0, o(COPING))
	bp:endKit()
end

local function gate(bp: BP)
	bp:beginProp("prop:graveGate", 0, 0, 0, 1, "shell")
	local inner, outer = Graveyard.PASSAGE_HALF, Graveyard.GATE_HALF
	for _, s in { -1, 1 } do
		solid(bp, outer - inner, 8, 2.5, s * (inner + outer) / 2, 3.5, 0, STONE)
		bp:box(0.5, 1.8, 2, s * 3.85, 8.4, 0, o(WOOD))
		-- the lantern on the pier's outer half (its Neon takes this piece's colour and dims by day)
		bp:box(0.7, 1.1, 0.7, s * 5.75, 8.35, 0, {
			c = "#FFD08A",
			m = "Neon",
			lod = "detail",
			t = 0.2,
			tag = "lamp",
		})
		bp:light(s * 5.75, 8.4, 0, Graveyard.LANTERN, 14, 0.8, "lamp")
	end
	roof(bp, 10, 2.75, 9.3, 13, Palette.shingles[1])
	bp:endKit()
end

local function crypt(bp: BP)
	bp:beginProp("prop:graveCrypt", 0, 0, 0, 1, "shell")
	solid(bp, 7.6, 6.6, 7.4, 0, 2.7, -0.65, STONE)
	solid(bp, 4.6, 0.9, 1.8, 0, 0.05, 3.9, DARK) -- the steps
	solid(bp, 1, 2.9, 1, 3.45, 1.1, 4.1, DARK) -- the lantern's post
	bp:push(0, 0, -0.65, 0, 90, 0)
	roof(bp, 7.8, 4.3, 5.9, 11.6, Palette.slateRoof[1])
	bp:pop()
	bp:box(2.8, 4.8, 0.2, 0, 3.1, 3.05, { c = "#12110F", m = "Slate", lod = "detail" })
	bp:endKit()
	-- no "lamp" piece: the candlelight inside the model keeps its own colour
	bp:light(3.45, 3.3, 4.1, Graveyard.LANTERN, 14, 0.8, "lamp")
end

local function watcher(bp: BP)
	bp:beginProp("prop:graveWatcher", 0, 0, 0, 1, "detail")
	bp:add("cyl", 4.4, 4, 4, 0, 1.8, 0, 0, 0, 90, o(STONE, "shell", { q = true }))
	bp:add("ball", 2.4, 5, 2.8, 0, 6.6, 0, 0, 0, 0, o({ c = "#4C525B", m = "Slate" }))
	bp:endKit()
end

-- Eight-sided, 11 across, its doorway and porch to +Z; the open doors show a shallow niche (the body closes it).
local function mausoleum(bp: BP)
	bp:beginProp("prop:graveMausoleum", 0, 0, 0, 1, "shell")
	solid(bp, 11, 8.3, 4.6, 0, 3.85, -1.6, STONE)
	solid(bp, 4.6, 8.3, 11, 0, 3.8, -1.6, STONE)
	solid(bp, 8, 8.3, 8, 0, 3.75, -1.6, STONE)
	solid(bp, 6.6, 1.2, 2.8, 0, 0.3, 4.8, DARK) -- the porch and its two steps
	solid(bp, 4.9, 0.9, 0.55, 0, 0.15, 6.45, DARK)
	solid(bp, 5.5, 0.6, 1.1, 0, 0, 6.75, DARK)
	for _, s in { -1, 1 } do
		solid(bp, 1.1, 5, 1.1, s * 2.45, 3.4, 5.5, STONE)
		solid(bp, 1.6, 2.9, 1.6, s * 4.35, 1.15, 5.6, DARK) -- a fire bowl
	end
	bp:box(6.4, 1.2, 3, 0, 6.5, 4.8, o(COPING))
	bp:box(2.6, 4.4, 0.2, 0, 3.1, 4, { c = "#12110F", m = "Slate", lod = "detail" })
	-- the roof in three tiers
	bp:add("cyl", 1.6, 12.6, 12.6, 0, 8.7, -1.6, 0, 0, 90, o(COPING))
	bp:add("cyl", 2.4, 8.6, 8.6, 0, 10.6, -1.6, 0, 0, 90, o(COPING))
	bp:add("cyl", 2.6, 4.2, 4.2, 0, 13, -1.6, 0, 0, 90, o(COPING))
	bp:endKit()
	bp:light(0, 3.5, 8, Graveyard.LANTERN, 14, 0.8, "lamp")
end

-- A wall of urns with its bench in front.
local function columbarium(bp: BP)
	bp:beginProp("prop:graveColumbarium", 0, 0, 0, 1, "shell")
	solid(bp, 8.2, 5.3, 1.8, 0, 2.35, -0.2, STONE)
	solid(bp, 7, 1.15, 0.8, 0, 0.275, 1, DARK)
	roof(bp, 8.6, 1.4, 4.9, 6.2, COPING)
	bp:endKit()
end

-- The old oak in its round bench (low enough to step on); the crown starts about 7 over the ground.
local function oak(bp: BP)
	bp:beginProp("prop:graveOak", 0, 0, 0, 1, "shell")
	bp:add("cyl", 7.3, 3, 3, 0, 3.35, 0, 0, 0, 90, o(BARK, "shell", { q = true }))
	bp:add("cyl", 1.58, 6.4, 6.4, 0, 0.49, 0, 0, 0, 90, o(DARK, "shell", { q = true }))
	bp:add("ball", 16, 9.6, 16, 0, 11.8, 0.8, 0, 0, 0, o(LEAVES))
	bp:endKit()
end

local function lantern(bp: BP)
	bp:beginProp("prop:graveLantern", 0, 0, 0, 1, "detail")
	solid(bp, 1.2, 4.8, 1.2, 0, 2.1, 0, STONE)
	-- lit at night, dim by day (the model's glass takes the tag, Util/BlueprintBuild)
	bp:box(1.3, 1, 1.3, 0, 3.7, 0, { c = "#FFB35C", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
	bp:box(1.5, 0.3, 1.5, 0, 4.6, 0, o(COPING))
	bp:endKit()
	bp:light(0, 5, 0, Graveyard.LANTERN, 18, 1.4, "lamp") -- 2026-12-24: the paths were black at night
end

local function fence(bp: BP)
	bp:beginProp("prop:graveFence", 0, 0, 0, 1, "detail")
	solid(bp, 5, 2.1, 0.5, 0, 0.75, 0, DARK)
	bp:endKit()
end

local function grave(bp: BP, kind: string)
	local spec = Graveyard.STONES[kind]
	bp:beginProp("prop:grave" .. kind, 0, 0, 0, 1, "detail")
	local w, h, d = spec.size[1], spec.size[2], spec.size[3]
	solid(bp, w, h + 0.3, d, 0, h / 2 - 0.15, spec.z, spec.look)
	bp:box(1.6, 0.35, 2.4, 0, 0.1, 0.4, o(EARTH, "fine"))
	bp:endKit()
end

-- The edge of the plot the gate stands in: the nearest to the cathedral.
function Graveyard.gateEdge(city: any): number
	local poly = city.cemetery
	local tx, tz = Fill.centroid(poly)
	for _, sp in city.specials do
		if sp.kind == "temple" then
			tx, tz = sp.x, sp.z
		end
	end
	local edge, best = 1, math.huge
	for i, a in poly do
		local b = poly[i % #poly + 1]
		local d = ((a[1] + b[1]) / 2 - tx) ^ 2 + ((a[2] + b[2]) / 2 - tz) ^ 2
		if d < best then
			best, edge = d, i
		end
	end
	return edge
end

function Graveyard.build(city: any, ground: Ground): Build
	local poly = city.cemetery
	local cx, cz = Fill.centroid(poly)
	local y0 = ground(cx, cz)
	local bp = Blueprint.new(6660)
	-- a frame at the map's (x, z) on the ground there, turned `ry`; `reach` studs either way along its X
	-- the lowest ground counts (a wall piece on a slope)
	local function at(x: number, z: number, ry: number, reach: number?)
		local r = math.rad(ry)
		local low = ground(x, z)
		for _, s in { -(reach or 0), reach or 0 } do
			low = math.min(low, ground(x + math.cos(r) * s, z - math.sin(r) * s))
		end
		bp:push(x - cx, low - y0, z - cz, 0, ry, 0)
	end
	-- which side of an edge is outside: the way round the plot (it is concave, its middle does not tell)
	local round = 0
	for i, a in poly do
		local b = poly[i % #poly + 1]
		round += a[1] * b[2] - b[1] * a[2]
	end
	local out = if round > 0 then 1 else -1
	local gateEdge = Graveyard.gateEdge(city)
	for i, a in poly do
		local b = poly[i % #poly + 1]
		local dx, dz = b[1] - a[1], b[2] - a[2]
		local len = math.sqrt(dx * dx + dz * dz)
		local ux, uz = dx / len, dz / len
		-- the front (+Z) out of the plot, the niches to the inside
		local ry = math.deg(math.atan2(uz * out, -ux * out))
		local spans = { { 0, len } }
		if i == gateEdge then
			spans = { { 0, len / 2 - Graveyard.GATE_HALF }, { len / 2 + Graveyard.GATE_HALF, len } }
			at(a[1] + dx / 2, a[2] + dz / 2, ry, Graveyard.GATE_HALF)
			gate(bp)
			bp:pop()
		end
		for _, span in spans do
			local n = math.max(1, math.floor((span[2] - span[1]) / Graveyard.PIECE + 0.5))
			local piece = (span[2] - span[1]) / n
			for k = 1, n do
				local t = span[1] + (k - 0.5) * piece
				at(a[1] + ux * t, a[2] + uz * t, ry, piece / 2)
				wallPiece(bp, piece)
				bp:pop()
			end
		end
		at(a[1], a[2], 0)
		bp:beginProp("prop:graveCorner", 0, 0, 0, 1, "shell")
		solid(bp, 1.8, 3.8, 1.8, 0, 1.4, 0, DARK)
		bp:endKit()
		bp:pop()
	end
	local function spot(s: { x: number, z: number, ry: number }, draw: (bp: BP) -> ())
		at(s.x, s.z, s.ry)
		draw(bp)
		bp:pop()
	end
	spot(layout.crypt, crypt)
	spot(layout.mausoleum, mausoleum)
	spot(layout.watcher, watcher)
	spot(layout.oak, oak)
	for _, s in layout.columbaria do
		spot(s, columbarium)
	end
	-- the light at the end of the urns' walk, before the last wall of urns
	local last = layout.columbaria[#layout.columbaria]
	spot(last, function(b: BP)
		b:light(0, 4, 3, Graveyard.LANTERN, 14, 0.8, "lamp")
	end)
	for _, s in layout.fences do
		spot(s, fence)
	end
	for _, s in layout.lanterns do
		spot(s, lantern)
	end
	for _, s in layout.yews do
		Parts.tree(bp, s.x - cx, ground(s.x, s.z) - y0, s.z - cz, "yew", 0.8, "shell")
	end
	for _, g in layout.graves do
		at(g.x, g.z, g.ry)
		local lean = g.lean
		if lean then
			bp:push(0, -0.05, 0, 0, 0, lean)
			grave(bp, g.kind)
			local slot = bp.kits[#bp.kits]
			slot.ry, slot.tilt = g.ry, lean -- the model leans with its box
			bp:pop()
		else
			grave(bp, g.kind)
		end
		bp:pop()
	end
	return { name = "Cemetery", bp = bp, at = { x = cx, y = y0, z = cz, rot = 0 }, tag = "cemetery" }
end

return Graveyard
