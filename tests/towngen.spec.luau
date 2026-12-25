--!strict
-- City building generator (S21): every Build is finite, deterministic and inside its part budget, and the special
-- hooks the client animates (portal, wheel, sails) exist. Budgets: docs/miasto/MIASTO.md §5.

local WorldLayout = require("../src/shared/Data/WorldLayout")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

local function ground(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end

type Item = { name: string, tag: string, bp: any, at: { x: number, y: number, z: number, rot: number } }

local function everything(): { Item }
	return TownGen.all(city, ground) :: any
end

local function finite(v: number): boolean
	return v == v and v ~= math.huge and v ~= -math.huge
end

-- Upper limits per Build kind: { shell, detail, fine }.
local BUDGET: { [string]: { number } } = {
	house = { 24, 260, 90 },
	special = { 80, 340, 140 },
	garden = { 0, 120, 40 },
	stall = { 14, 40, 12 },
	market = { 1, 0, 0 }, -- R06 follow-up: a market prop (its kit model, else one stand-in block)
	race = { 3, 14, 0 }, -- 2026-12-16: the mill race to the Forge's wheel
	plaza = { 6, 4, 0 }, -- 2026-12-16: the Rynek's planters (a tree), benches, cart, barrels and crates
	waterwheel = { 2, 40, 0 }, -- R06 follow-up: the Forge's water wheel; miasto R22: its axle's anchor and stone pier
	field = { 60, 20, 0 },
	farmland = { 60, 140, 0 }, -- owner 2026-12-17: one furlong (Logic/FarmBuild): its strips, hedges, walls and oaks
	forest = { 140, 0, 0 },
	outside = { 80, 260, 120 },
	cemetery = { 215, 120, 90 }, -- miasto R20: a collision box under each of the 82 graves, 35 wall pieces, fences...
	fame = { 60, 300, 140 }, -- S124: the Hall of Fame board and four plinths with statues (S156: marble heroes)
}

T.describe("Town generator", function()
	local all = everything()

	T.it("produces finite pieces with a positive size", function()
		for _, b in all do
			T.expect(finite(b.at.x) and finite(b.at.y) and finite(b.at.z) and finite(b.at.rot)).toBe(true)
			for _, p in b.bp.pieces do
				for k = 1, 3 do
					if not (finite(p.p[k]) and finite(p.size[k]) and p.size[k] > 0) then
						error(`{b.name}: bad piece {p.s} {p.c}`)
					end
				end
				for k = 1, 9 do
					T.expect(finite(p.r[k])).toBe(true)
				end
			end
		end
	end)

	T.it("is deterministic", function()
		local again = everything()
		T.expect(#again).toBe(#all)
		for i, b in all do
			local a = again[i]
			T.expect(a.name).toBe(b.name)
			T.expect(#a.bp.pieces).toBe(#b.bp.pieces)
			local p, q = a.bp.pieces[#a.bp.pieces], b.bp.pieces[#b.bp.pieces]
			if p then
				T.expect(p.p[1]).toBe(q.p[1])
				T.expect(p.c).toBe(q.c)
			end
		end
	end)

	T.it("stays within the part budgets", function()
		local total = { shell = 0, detail = 0, fine = 0 }
		for _, b in all do
			local bp = b.bp
			total.shell += bp.shell
			total.detail += bp.detail
			total.fine += bp.fine
			local limit = BUDGET[b.tag]
			if limit then
				if bp.shell > limit[1] or bp.detail > limit[2] or bp.fine > limit[3] then
					error(
						`{b.name} ({b.tag}) has {bp.shell}/{bp.detail}/{bp.fine} parts, limit {table.concat(limit, "/")}`
					)
				end
			end
		end
		-- the server builds every shell part; a client near the busiest spot builds most of the detail
		T.expect(total.shell <= 6500).toBe(true)
		-- R06 (plan B, 2.2x the area; docs/DECYZJE.md): the client builds the detail only within Config.TownDetailRadius
		-- of the camera, so the whole city's detail may grow with its area while one spot's stays the same
		T.expect(total.detail <= 36000).toBe(true)
		T.expect(total.fine <= 9000).toBe(true)
	end)

	T.it("builds every special building and the animated hooks", function()
		local names = {}
		local tags: { [string]: number } = {}
		for _, b in all do
			names[b.name] = true
			for _, p in b.bp.pieces do
				if p.tag then
					tags[p.tag] = (tags[p.tag] or 0) + 1
				end
			end
		end
		for _, sp in city.specials do
			T.expect(names[sp.id]).toBe(true)
		end
		-- 2026-12-17 (one world): no gate has a portal field; the gates a way leads out of are open, the others keep
		-- their barrier (none since the Rabbit Postern's path, 2026-12-25)
		local closed = 0
		for _, gate in city.gates do
			if not WorldLayout.gateOpen(gate.id) then
				closed += 1
			end
		end
		T.expect(tags.portal).toBe(nil)
		T.expect(closed).toBe(0)
		-- miasto R19: and the plates over the grates of the two water gates; miasto R22: two boxes for each of the castle
		-- rock's four runs and seven buttresses; miasto R28: four boxes for each of the two fountains' niches
		T.expect(tags.barrier).toBe(closed + 2 + 22 + 8)
		-- the mill's wheel and (R06 follow-up) the Forge's by the Water Gate
		T.expect(tags.wheelAxle).toBe(2)
		T.expect((tags.wheel or 0) > 8).toBe(true)
		T.expect(tags.sailAxle).toBe(1)
		T.expect((tags.sail or 0) >= 8).toBe(true)
		T.expect((tags.smoke or 0) > 20).toBe(true)
		T.expect((tags.window or 0) > 500).toBe(true)
		-- S124: the Hall of Fame writing surfaces, built on the server (shell) so World/Layouts/city can tag them
		T.expect(names.FameHall).toBe(true)
		T.expect(tags.fameBoard).toBe(1)
		T.expect(tags.famePlinth).toBe(#Town.fame.plinths)
		for _, b in all do
			if b.name == "FameHall" then
				for _, p in b.bp.pieces do
					if p.tag == "fameBoard" or p.tag == "famePlinth" then
						T.expect(p.lod).toBe("shell")
					end
				end
			end
		end
	end)

	T.it("builds the hunters' lodge and the mages' tower (S95)", function()
		local byName: { [string]: Item } = {}
		for _, b in all do
			byName[b.name] = b
		end
		-- the round top of a door leaf (Parts.door): a 0.3-thick plank cylinder
		local function hasDoor(bp: any): boolean
			for _, p in bp.pieces do
				if p.s == "cyl" and math.abs(p.size[1] - 0.3) < 1e-6 and p.m == "WoodPlanks" then
					return true
				end
			end
			return false
		end
		local kinds: { [string]: string } = {}
		for _, sp in city.specials do
			kinds[sp.id] = sp.kind
		end
		T.expect(kinds.loza).toBe("hunterLodge")
		T.expect(kinds.wieza).toBe("mageTower")
		local lodge, tower = byName.loza, byName.wieza
		T.expect(lodge ~= nil and tower ~= nil).toBe(true)
		local flag = false
		for _, p in lodge.bp.pieces do
			flag = flag or p.tag == "flag"
		end
		T.expect(flag).toBe(true)
		local crystal, topY = false, -math.huge
		for _, p in tower.bp.pieces do
			crystal = crystal or (p.m == "Neon" and p.tag == "glow")
			topY = math.max(topY, p.p[2] + p.size[2] / 2)
		end
		T.expect(crystal).toBe(true)
		local light = false
		for _, l in tower.bp.lights do
			light = light or l.tag == "glow"
		end
		T.expect(light).toBe(true)
		-- local y = 0 is the floor (at.y), on the plateau's ground
		T.expect(topY >= 25).toBe(true)
		T.expect(hasDoor(lodge.bp) and hasDoor(tower.bp)).toBe(true)
	end)

	T.it("reports a reach for every build", function()
		for _, b in all do
			local r = TownGen.radius(b :: any)
			T.expect(r > 0 and r < 400).toBe(true)
		end
	end)

	T.it("keeps scenery outside the walls from colliding", function()
		for _, b in all do
			if b.tag == "forest" or b.tag == "field" then
				for _, p in b.bp.pieces do
					T.expect(p.col).toBe(false)
				end
			end
		end
	end)

	-- W28: the Ristalle is a stone colosseum on its own floor: nothing else (gardens, trees, tufts, props) is drawn
	-- in its square plus the paved forecourt, the floor lies over the ground everywhere, the sand covers the yellow
	-- zone, both gates carry a server-built "Arena" sign and the 12-stud passages stay free of anything solid.
	T.it("W28: builds the Ristalle as a colosseum with nothing else in its footprint", function()
		local a = city.arena
		local R = a.half + a.stands
		local margin = TownTerrain.ARENA_MARGIN
		local arena: Item? = nil
		for _, b in all do
			if b.name == "arena" then
				arena = b
				continue
			end
			local r = math.rad(b.at.rot)
			local c, s = math.cos(r), math.sin(r)
			for _, p in b.bp.pieces do
				local x = b.at.x + p.p[1] * c + p.p[3] * s
				local z = b.at.z - p.p[1] * s + p.p[3] * c
				-- the town wall passes 4 studs off the south-east corner: only scenery is kept off the forecourt
				local m = if b.tag == "wall" or b.tag == "tower" then 0 else margin
				if TownTerrain.inArena(x, z, m) then
					error(`{b.name} ({b.tag}) draws a piece at {x}, {z} on the Ristalle`)
				end
			end
		end
		T.expect(arena ~= nil).toBe(true)
		local bp = (arena :: Item).bp
		local at = (arena :: Item).at
		T.expect(at.x).toBe(a.x)
		T.expect(at.z).toBe(a.z)
		for x = -R, R, 6 do
			for z = -R, R, 6 do
				T.expect(at.y > TownTerrain.heightAt(a.x + x, a.z + z)).toBe(true)
			end
		end
		local signs, sand = 0, false
		for _, p in bp.pieces do
			if p.tag == "arenaSign" then
				signs += 1
				T.expect(p.lod).toBe("shell")
			end
			if p.m == "Sand" and p.lod == "shell" and p.size[1] >= 2 * a.half and p.size[3] >= 2 * a.half then
				sand = true
			end
			local x, z = p.p[1], p.p[3]
			-- inside the square of half + stands (a hair over for the outer face's trim, banners and torches)
			T.expect(math.abs(x) <= R + 1.5 and math.abs(z) <= R + 1.5).toBe(true)
			-- the gate passages (z-axis sides, |x| < 6) hold no colliding piece above the floor
			if p.col and p.p[2] > 0.5 and math.abs(z) > a.half + 0.5 and math.abs(z) < R then
				T.expect(math.abs(x) - p.size[1] / 2 >= 5.9 or math.abs(p.p[2]) > 7).toBe(true)
			end
		end
		T.expect(signs).toBe(2)
		T.expect(sand).toBe(true)
		T.expect(#bp.lights >= 8).toBe(true)
		for x = -R - margin, R + margin, 4 do
			for z = -R - margin, R + margin, 4 do
				local m = TownTerrain.materialAt(a.x + x, a.z + z, TownTerrain.heightAt(a.x + x, a.z + z), 0)
				if m == "Grass" or m == "LeafyGrass" then
					error(`grass at {a.x + x}, {a.z + z} under the Ristalle`)
				end
			end
		end
	end)
end)

-- miasto R20 (art/zespol/miasto/cmentarz v5): the graveyard by the cathedral
T.describe("Graveyard", function()
	local b = TownGen.Graveyard.build(city, ground)
	local keys: { [string]: number } = {}
	for _, slot in b.bp.kits do
		keys[slot.key] = (keys[slot.key] or 0) + 1
	end
	local function kindOf(piece: any): string
		return if piece.k then b.bp.kits[piece.k].key else ""
	end
	local function isGrave(key: string): boolean
		return string.match(key, "^prop:grave%u$") ~= nil
	end
	-- the ground plan of a slot's frame: a rectangle x0..x1, z0..z1 turned with the slot
	local function plan(slot: any, x0: number, x1: number, z0: number, z1: number): { { number } }
		local r = math.rad(slot.ry or 0)
		local out = {}
		for _, c in { { x0, z0 }, { x1, z0 }, { x1, z1 }, { x0, z1 } } do
			table.insert(out, {
				slot.p[1] + c[1] * math.cos(r) + c[2] * math.sin(r),
				slot.p[3] - c[1] * math.sin(r) + c[2] * math.cos(r),
			})
		end
		return out
	end
	local function apart(p: { { number } }, q: { { number } }): boolean
		for _, poly in { p, q } do
			for i, a in poly do
				local e = poly[i % #poly + 1]
				local nx, nz = e[2] - a[2], a[1] - e[1]
				local lo, hi, lo2, hi2 = math.huge, -math.huge, math.huge, -math.huge
				for _, v in p do
					local d = v[1] * nx + v[2] * nz
					lo, hi = math.min(lo, d), math.max(hi, d)
				end
				for _, v in q do
					local d = v[1] * nx + v[2] * nz
					lo2, hi2 = math.min(lo2, d), math.max(hi2, d)
				end
				if hi <= lo2 or hi2 <= lo then
					return true
				end
			end
		end
		return false
	end

	T.it("stands complete: the wall, the buildings, 82 graves, the lights", function()
		T.expect(keys).toEqual({
			["prop:graveWall"] = 35,
			["prop:graveCorner"] = 8,
			["prop:graveGate"] = 1,
			["prop:graveCrypt"] = 1,
			["prop:graveMausoleum"] = 1,
			["prop:graveOak"] = 1,
			["prop:graveWatcher"] = 1,
			["prop:graveColumbarium"] = 5,
			["prop:graveLantern"] = 17,
			["prop:graveFence"] = 12,
			["prop:graveA"] = 27,
			["prop:graveB"] = 10,
			["prop:graveC"] = 24,
			["prop:graveD"] = 13,
			["prop:graveE"] = 8,
			["tree:yew"] = 5,
		})
		T.expect(#b.bp.lights).toBe(5 + 17) -- 2026-12-24: each grave lantern has its own
		for _, l in b.bp.lights do
			T.expect(l.tag).toBe("lamp")
		end
		local near = { ["prop:graveWatcher"] = true, ["prop:graveLantern"] = true, ["prop:graveFence"] = true }
		for _, slot in b.bp.kits do
			local detail = isGrave(slot.key) or near[slot.key]
			T.expect({ slot.key, slot.lod }).toEqual({ slot.key, if detail then "detail" else "shell" })
		end
	end)

	T.it("closes the plot with the wall pieces, their fronts outwards, but for the gate", function()
		local poly = city.cemetery
		for i, a in poly do
			local c = poly[i % #poly + 1]
			local len = math.sqrt((c[1] - a[1]) ^ 2 + (c[2] - a[2]) ^ 2)
			local ux, uz = (c[1] - a[1]) / len, (c[2] - a[2]) / len
			local spans = {}
			for _, slot in b.bp.kits do
				local half = if slot.key == "prop:graveWall"
					then (slot.x :: number) / 2
					elseif slot.key == "prop:graveGate" then TownGen.Graveyard.GATE_HALF
					else nil
				local rx, rz = b.at.x + slot.p[1] - a[1], b.at.z + slot.p[3] - a[2]
				if half and math.abs(rx * uz - rz * ux) < 0.01 then
					local t = rx * ux + rz * uz
					table.insert(spans, { t - half, t + half })
					local r = math.rad(slot.ry :: number)
					local fx, fz = b.at.x + slot.p[1] + math.sin(r) * 2, b.at.z + slot.p[3] + math.cos(r) * 2
					T.expect(TownGeom.inPoly(poly, fx, fz)).toBe(false)
				end
			end
			table.sort(spans, function(p, q)
				return p[1] < q[1]
			end)
			local reach = 0
			for _, s in spans do
				T.expect(math.abs(s[1] - reach) < 0.01).toBe(true)
				reach = s[2]
			end
			T.expect(math.abs(reach - len) < 0.01).toBe(true)
		end
	end)

	T.it("keeps the gate's passage free, 6 wide and 8 high, and faces it to the cathedral", function()
		for _, slot in b.bp.kits do
			if slot.key == "prop:graveGate" then
				local gx, gz, y = b.at.x + slot.p[1], b.at.z + slot.p[3], slot.p[2]
				T.expect({ gx, gz, slot.ry }).toEqual({ -127.5, -87.6, 0 })
				for _, p in b.bp.pieces do
					local dx, dz = math.abs(p.p[1] - slot.p[1]), p.p[3] - slot.p[3]
					local hy = p.size[2] / 2
					-- before and behind the gate too (nothing within 4 studs of the way in)
					if
						p.col
						and dx - p.size[1] / 2 < 3
						and math.abs(dz) - p.size[3] / 2 < 4
						and p.p[2] - hy < y + 8
					then
						error(`a {p.s} of {kindOf(p)} in the passage`)
					end
				end
			end
		end
	end)

	-- the ground plans (local x0, x1, z0, z1) of everything inside the wall
	local half = TownGen.Graveyard.GRAVE_HALF
	local PLANS: { [string]: { number } } = {
		["prop:graveCrypt"] = { -4.75, 4.75, -4.85, 5.05 },
		["prop:graveMausoleum"] = { -6, 6, -7.2, 7.3 },
		["prop:graveColumbarium"] = { -4.1, 4.1, -1.05, 1.35 },
		["prop:graveWatcher"] = { -3, 3, -3.3, 3 },
		["prop:graveOak"] = { -3.2, 3.2, -3.2, 3.2 },
		["prop:graveLantern"] = { -0.7, 0.7, -0.7, 0.7 },
		["prop:graveFence"] = { -2.8, 2.8, -0.3, 0.3 },
		["tree:yew"] = { -1, 1, -1, 1 },
	}
	T.it("keeps every piece inside the wall and off the others", function()
		local placed: { any } = {}
		for _, slot in b.bp.kits do
			local p = if isGrave(slot.key) then { -half[1], half[1], -half[2], half[2] } else PLANS[slot.key]
			if p then
				local shape = plan(slot, p[1], p[2], p[3], p[4])
				for _, v in shape do
					local x, z = b.at.x + v[1], b.at.z + v[2]
					if not TownGeom.inPoly(city.cemetery, x, z) or TownGeom.edgeDist(city.cemetery, x, z) < 0.8 then
						error(`{slot.key} at {x}, {z} in the wall`)
					end
				end
				for _, other in placed do
					-- (the fence's pieces share their posts)
					local fences = slot.key == "prop:graveFence" and other.key == slot.key
					if not fences and not apart(shape, other.shape) then
						error(`{slot.key} at {slot.p[1]}, {slot.p[3]} on {other.key}`)
					end
				end
				table.insert(placed, { key = slot.key, shape = shape })
			end
		end
	end)

	T.it("collides only inside each model's ground plan", function()
		for _, p in b.bp.pieces do
			local slot = if p.k then b.bp.kits[p.k] else nil
			local area = if slot then PLANS[slot.key] else nil
			if slot and area and p.col then
				local r = math.rad(slot.ry or 0)
				local dx, dz = p.p[1] - slot.p[1], p.p[3] - slot.p[3]
				local lx, lz = dx * math.cos(r) - dz * math.sin(r), dx * math.sin(r) + dz * math.cos(r)
				local hx, hz = p.size[if p.s == "cyl" then 2 else 1] / 2, p.size[3] / 2
				if
					lx - hx < area[1] - 0.2
					or lx + hx > area[2] + 0.2
					or lz - hz < area[3] - 0.2
					or lz + hz > area[4] + 0.2
				then
					error(`{slot.key}: a solid {p.s} past the model ({lx}, {lz})`)
				end
			end
		end
	end)

	T.it("leaves 5 studs to walk along every gravel path, from the gate to every building", function()
		-- the distance of (x, z) to a solid piece's box in plan (the frames turn about Y but for a few leaning stones)
		local function gap(p: any, x: number, z: number): number
			local dx, dz = x - b.at.x - p.p[1], z - b.at.z - p.p[3]
			local hx, hz = p.size[1] / 2, p.size[3] / 2
			local lx, lz
			if p.s == "cyl" then
				return math.max(0, math.sqrt(dx * dx + dz * dz) - p.size[3] / 2)
			else
				lx, lz = dx * p.r[1] + dz * p.r[7], dx * p.r[3] + dz * p.r[9]
			end
			return math.sqrt(math.max(0, math.abs(lx) - hx) ^ 2 + math.max(0, math.abs(lz) - hz) ^ 2)
		end
		local paths = 0
		for _, v in city.paving :: { any } do
			local pts = v.pts
			if v.mat ~= "Ground" or not pts then
				continue
			end
			paths += 1
			for i = 1, #pts - 1 do
				local p, q = pts[i], pts[i + 1]
				local len = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
				for t = 0, len, 0.5 do
					local x, z = p[1] + (q[1] - p[1]) * t / len, p[2] + (q[2] - p[2]) * t / len
					T.expect(TownTerrain.materialAt(x, z, 14, 0)).toBe("Ground")
					-- (a path's last studs lead up to what it serves)
					local first, last = pts[1], pts[#pts]
					local ends = math.min(
						math.sqrt((x - first[1]) ^ 2 + (z - first[2]) ^ 2),
						math.sqrt((x - last[1]) ^ 2 + (z - last[2]) ^ 2)
					)
					if ends < 3 then
						continue
					end
					-- the middle of a 5-stud walkway within 1 stud of the path's middle line
					local best = 0
					for _, ox in { 0, -1, 1 } do
						for _, oz in { 0, -1, 1 } do
							local least = math.huge
							for _, piece in b.bp.pieces do
								if piece.col and piece.p[2] - piece.size[2] / 2 < 6 then
									least = math.min(least, gap(piece, x + ox, z + oz))
								end
							end
							best = math.max(best, least)
						end
					end
					if best < 2.5 then
						error(`only {best * 2} studs at {x}, {z}`)
					end
				end
			end
		end
		T.expect(paths).toBe(7)
	end)

	T.it("has its plot free of the plan's houses, gardens, greens, fillers, lamps and furniture", function()
		local function off(what: string, x: number, z: number)
			if TownGeom.inPoly(city.cemetery, x, z) or TownGeom.edgeDist(city.cemetery, x, z) < 1.5 then
				error(`{what} in the graveyard at {x}, {z}`)
			end
		end
		for _, lot in city.lots do
			for _, v in TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot) do
				off(lot.id, v[1], v[2])
			end
		end
		for _, g in city.gardens do
			for _, v in g.poly do
				off(g.id, v[1], v[2])
			end
		end
		for _, list in { city.greens, city.fillers, city.lamps, city.furniture } :: { { any } } do
			for _, s in list do
				off(s.id, s.x, s.z)
			end
		end
		for _, spot in Town.allNpcSpots() do
			off("an NPC", spot.x, spot.z)
		end
	end)

	T.it("draws no cross: no upright with a bar across it, in any stand-in of the graveyard", function()
		for i, p in b.bp.pieces do
			for j, q in b.bp.pieces do
				-- `p` the upright, `q` the bar: it reaches past both sides, the upright over and under it
				if i ~= j and p.k == q.k and kindOf(p) ~= "tree:yew" and p.p[2] + p.size[2] / 2 > 1 then
					for axis = 1, 3, 2 do
						local across = q.p[axis] - q.size[axis] / 2 < p.p[axis] - p.size[axis] / 2
							and q.p[axis] + q.size[axis] / 2 > p.p[axis] + p.size[axis] / 2
						local through = q.p[2] + q.size[2] / 2 < p.p[2] + p.size[2] / 2 - 0.3
							and q.p[2] - q.size[2] / 2 > p.p[2] - p.size[2] / 2 + 0.6
						if across and through and q.size[axis] < 4 * p.size[axis] and p.size[2] > p.size[axis] then
							error(`{kindOf(p)} reads as a cross`)
						end
					end
				end
			end
		end
	end)
end)
