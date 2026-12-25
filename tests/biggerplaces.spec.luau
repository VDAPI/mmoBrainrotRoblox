--!strict
-- 2026-12-23: the enlarged places of the open world (Data/WorldModels `scale`, `fill`) and the elites' own places in the
-- monster camps (`camp.elite`): Logic/WorldModels hands a placement out in world studs whatever its scale, an Elite of
-- the camp's kind stands in its free circle at the top of its area's levels and comes back slowly, nobody else spawns
-- there; an Elite II only as the area's hideout moved into the model (docs/zespol/swiat/WIEKSZE-MIEJSCA.md).

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Combat = require("../src/shared/Data/Combat")
local DrawnGround = require("./DrawnGround")
local ModelFloor = require("./ModelFloor")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Monsters = require("../src/shared/Data/Monsters")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function near(a: number?, b: number?): boolean
	return a ~= nil and b ~= nil and math.abs(a - b) < 1e-6
end

-- Every number of `big` is `s` times the one of `small`, but those under the keys of `same`.
local function times(small: any, big: any, s: number, same: { [string]: boolean }, at: string)
	expect(`{at} {typeof(big)}`).toBe(`{at} {typeof(small)}`)
	if type(small) == "table" then
		for key, v in small do
			if same[key] then
				expect({ at, big[key] }).toEqual({ at, v })
			else
				times(v, big[key], s, same, `{at}.{key}`)
			end
		end
	elseif type(small) == "number" then
		expect(`{at} {near(small * s, big)}`).toBe(`{at} true`)
	else
		expect(big).toBe(small)
	end
end

local ENLARGED: { any } = {}
for _, p in WorldModelsData.placements do
	if (p.scale or 1) ~= 1 then
		table.insert(ENLARGED, p)
	end
end

describe("enlarged world models (2026-12-23)", function()
	it("take their numbers `scale` times: the geometry, a set's piece, the placement", function()
		local s = 1.5
		-- (a yaw and a speed are no lengths; a light's range ends at 60)
		local same = { yaw = true, speed = true, nx = true, tris = true, meshMax = true }
		for name, geo in WorldModelsData.geo do
			local big = WorldModels.scaledGeo(geo, s)
			expect(big.scale).toBe(s)
			expect(WorldModels.scaledGeo(geo, 1)).toBe(geo)
			times({ box = geo.box, collide = geo.collide, fx = geo.fx, spin = geo.spin }, big, s, same, name)
			for i, l in geo.lights do
				times({ p = l.p }, big.lights[i], s, same, `{name} light`)
				expect(big.lights[i].brightness).toBe(l.brightness)
				expect(near(big.lights[i].range, math.min(60, l.range * s))).toBe(true)
			end
			if geo.relief then
				local r = assert(big.relief, name)
				times(geo.relief, r, s, same, `{name} relief`)
				-- the ground keeps its slope: `s` times as high at the same point of the art, RELIEF_UNDER under it
				local under = WorldModels.RELIEF_UNDER
				for i = 1, 40 do
					local x, y = geo.relief.x + i * 1.7, geo.relief.y + i * 1.3
					local h, h2 = WorldModels.reliefHeight(geo.relief, x, y), WorldModels.reliefHeight(r, x * s, y * s)
					expect(if h and h2 then near((h + under) * s, h2 + under) else h == h2).toBe(true)
				end
			end
			for piece in geo.pieces or {} :: any do
				local a = assert(WorldModels.pieceGeo(name, piece), piece)
				local b = assert(WorldModels.pieceGeo(name, piece, s), piece)
				times({ box = a.box, origin = a.origin, collide = a.collide }, b, s, same, `{name} {piece}`)
				expect(b.piece).toBe(a.piece)
			end
		end
		for _, p in WorldModelsData.placements do
			if p.scale == nil then
				expect(WorldModels.scaledPlacement(p)).toBe(p)
				local data = table.clone(p)
				data.scale = s
				local big = WorldModels.scaledPlacement(data)
				expect(big.scale).toBeNil()
				-- (where it stands, its turn, a hole's `edge` share and the roads it names are no lengths of the art)
				local fixed = { at = false, y = false, yaw = true, edge = true }
				times({ pads = p.pads, holes = p.holes, gate = p.gate, clear = p.clear }, big, s, fixed, p.id)
				times({ clears = p.clears, keep = p.keep }, big, s, fixed, p.id)
				times({ camp = p.camp, fishing = p.fishing, pieces = p.pieces, deck = p.deck }, big, s, fixed, p.id)
				expect(big.at).toBe(p.at)
				expect(big.rot).toBe(p.rot)
				expect(big.ground.y).toBe(p.ground.y)
				times({ samples = p.ground.samples, sink = p.ground.sink }, big.ground, s, fixed, `{p.id} ground`)
			end
		end
	end)

	it("stand in the world as they are drawn: every point of the art `scale` times as far from the middle", function()
		expect(#ENLARGED > 0).toBe(true)
		for _, data in ENLARGED do
			local s = data.scale
			local art = WorldModelsData.geo[data.model]
			expect(`{data.id} {s > 1 and s <= 2 and data.role ~= "hall"}`).toBe(`{data.id} true`)
			if art.pieces then
				continue
			end
			local entry = ModelFloor.entry(data.id)
			local place = entry.place
			expect(place.scale).toBe(s)
			local x, z = WorldModels.artPoint(place, 10, -20)
			local x1, z1 = ModelFrame.point(place, 10 * s, -20 * s)
			expect(near(x, x1) and near(z, z1)).toBe(true)
			local bx, by = WorldModels.artLocal(place, x, z)
			expect(near(bx, 10) and near(by, -20)).toBe(true)
			expect(ModelFloor.art(entry, { { 1, -2, 3 } })).toEqual({ { s, -2 * s, 3 * s } })
			-- the outline of its walls: the art's, `scale` times as far from the middle and as high
			local small = WorldModels.footprint(art, place)
			local big = WorldModels.footprint(entry.geo, place)
			expect(#big).toBe(#small + #(data.fill or {}))
			for i, piece in small do
				expect(near(piece.z[2] * s, big[i].z[2])).toBe(true)
				for k, pt in piece.pts do
					local q = big[i].pts[k]
					expect(near((pt[1] - place.x) * s, q[1] - place.x) and near((pt[2] - place.z) * s, q[2] - place.z)).toBe(
						true
					)
				end
			end
			-- the generators' clearing round it takes in every wall
			for _, piece in big do
				for _, pt in piece.pts do
					local d = math.sqrt((pt[1] - place.x) ^ 2 + (pt[2] - place.z) ^ 2)
					expect(`{data.id} {d <= (entry.placement.clear or math.huge)}`).toBe(`{data.id} true`)
				end
			end
		end
	end)
end)

describe("the elites' places in the camps (2026-12-23)", function()
	local function each(fn: (e: WorldModels.CampElite, def: any, entry: any, ox: number, oz: number) -> ())
		for mapId, def in Areas.byMap do
			local offset = WorldLayout.offset(mapId)
			for _, e in WorldModels.elites(mapId) do
				assert(offset, mapId)
				fn(e, def, ModelFloor.entry(e.placement), offset.x, offset.z)
			end
		end
	end

	it("are open ground, 18 studs round at least, clear of the camp's plazas", function()
		local n = 0
		each(function(e, _, entry, ox, oz)
			n += 1
			expect(`{e.placement} {e.r >= 18}`).toBe(`{e.placement} true`)
			local own = entry.placement.camp.elite
			for _, q in entry.placement.camp.plaza do
				local d = math.sqrt((q[1] - own.x) ^ 2 + (q[2] - own.y) ^ 2)
				expect(`{e.placement} plaza {d >= q[3] + own.r}`).toBe(`{e.placement} plaza true`)
			end
			-- a body anywhere in the circle has nothing of the model higher than a step in its way
			local base, ground = DrawnGround.of(entry, ox, oz)
			expect(base == base).toBe(true)
			-- a shore's model has its base on the water and its beach over it (ground.y): there the circle is level with its
			-- own middle, and the middle is dry and no higher than the beach (3 in the art)
			local level = 0
			if entry.placement.map == "coast" and entry.placement.ground.y then
				level = ground(own.x, own.y)
				local beach = 3 * (entry.place.scale or 1) + 0.5
				expect(`{e.placement} dry {level > 0.5 and level <= beach}`).toBe(`{e.placement} dry true`)
			end
			-- the wyrms' lair stands on its plateau's level, the brood's hollow in it is a bowl of the terrain 3.6 under it
			if e.placement == "wyrm_lair" then
				level = ground(own.x, own.y)
				expect(`{e.placement} bowl {math.abs(level + 3.6) < 0.3}`).toBe(`{e.placement} bowl true`)
			end
			for dx = -own.r + 1, own.r - 1, 2 do
				for dy = -own.r + 1, own.r - 1, 2 do
					if dx * dx + dy * dy > (own.r - 1) ^ 2 then
						continue
					end
					local x, y = own.x + dx, own.y + dy
					local feet = ground(x, y)
					expect(`{e.placement} ground {math.abs(feet - level) <= 2.5}`).toBe(`{e.placement} ground true`)
					for _, c in entry.geo.collide do
						local lo, hi = ModelFloor.span(c, x, y, 0)
						local free = lo == nil or hi <= feet + ModelFloor.STEP or lo >= feet + 9
						expect(`{e.placement} ({x // 1}, {y // 1}) {free}`).toBe(
							`{e.placement} ({x // 1}, {y // 1}) true`
						)
					end
				end
			end
		end)
		expect(n > 0).toBe(true)
	end)

	it("hold one Elite of the camp's kind at the top of the area's levels, back like every Elite", function()
		for mapId, def in Areas.byMap do
			local mine: { [string]: number } = {}
			for _, s in Spawns.byMap[mapId] do
				local id = string.match(s.id, "^(.+)_elite$")
				if id and s.variant == "elite" then
					mine[id] = (mine[id] or 0) + 1
				end
			end
			expect(#AreaSpawns.placeElites(def) <= #WorldModels.elites(mapId)).toBe(true)
			for _, s in AreaSpawns.placeElites(def) do
				local id = assert(string.match(s.id, "^(.+)_elite$"), s.id)
				expect(`{id} {mine[id]}`).toBe(`{id} 1`)
				local area = assert(Areas.areaById(s.areaId :: string), s.id)
				local kind = assert(Monsters.get(s.monster), s.monster)
				expect(`{id} {kind.elites} {table.find(area.kinds, s.monster) ~= nil}`).toBe(`{id} true true`)
				expect(s.count).toBe(1)
				expect(s.post).toBe(true)
				expect(s.level.min).toBe(s.level.max)
				expect(s.level.max).toBe(AreaSpawns.levelRange(area.lv, { s.monster }).max)
				expect(s.respawn).toEqual(Combat.eliteRespawn)
			end
		end
	end)

	it("keep every other group out of their circle", function()
		each(function(e, def, _, ox, oz)
			for _, g in SpawnerPlan.map(def.map, Spawns.byMap[def.map]) do
				local id = (g.data :: any).id
				if id == `{e.placement}_elite` or g.data.lair ~= nil then
					continue
				end
				local d = math.sqrt((g.origin.x - ox - e.x) ^ 2 + (g.origin.z - oz - e.z) ^ 2)
				expect(`{e.placement} {id} {d >= e.r}`).toBe(`{e.placement} {id} true`)
			end
		end)
	end)

	it("let an Elite II in only as the area's hideout, on the place's circle", function()
		each(function(e, def)
			local found = 0
			for _, lair in (def.lairs or {}) :: { any } do
				if lair.place == e.placement then
					found += 1
					expect(lair.area).toBe(e.area)
					expect(math.abs(lair.x - e.x) <= 0.5 and math.abs(lair.z - e.z) <= 0.5).toBe(true)
				end
			end
			expect(`{e.placement} {found}`).toBe(`{e.placement} {if e.variant == "elite2" then 1 else 0}`)
		end)
		local lair = WorldModels.hideoutIn(
			{ placement = "x", area = "a", kind = "k", variant = "elite2", x = 10.4, z = -3.6, r = 31.2 },
			{ id = "a_ring", rot = 90 }
		)
		expect(lair).toEqual({ id = "a_ring", rot = 90, place = "x", x = 10, z = -4, r = WorldModels.HIDEOUT_R })
		expect(pcall(WorldModels.hideout, "duskwood", "no such camp", {})).toBe(false)
	end)

	-- 2026-12-24: the two landmarks that are a hunting ground's seat too: the cult's yard behind the misty crossroads,
	-- the witches' mud island round their hut
	it("seat the ground's monsters by a landmark: room, off the roads, the water, the NPCs and quest places", function()
		for id, area in { misty_crossroads = "duskwood_cultvillage", witch_hut = "duskwood_witchmarsh" } do
			local entry = ModelFloor.entry(id)
			local map = entry.placement.map
			local def, offset = Areas.byMap[map], assert(WorldLayout.offset(map))
			expect(entry.placement.role).toBe("landmark")
			-- (2026-12-25: the crossroads a second seat of the cultists' larger ground)
			local camp: any = nil
			for _, c in WorldModels.camps(area) do
				camp = if c.entry.placement.id == id then c else camp
			end
			assert(camp, `{id} is no seat of {area}`)
			local ground = assert(Areas.areaById(area))
			expect(camp.kind == ground.kinds[1] or table.find(ground.kinds, camp.kind) ~= nil).toBe(true)
			local plaza = camp.plazas[1]
			local elite: any = nil
			for _, e in WorldModels.elites(map) do
				elite = if e.placement == id then e else elite
			end
			expect(`{id} {plaza[3] >= 24 and elite.r >= 18}`).toBe(`{id} true`)
			local base, floor = DrawnGround.of(entry, offset.x, offset.z)
			for _, c in { plaza, { elite.x, elite.z, elite.r } } do
				local x, z, r = c[1], c[2], c[3]
				expect(`{id} road {AreaSpawns.nearRoad(def.roads, x, z, r + 8)}`).toBe(`{id} road false`)
				for name, spot in def.npcSpots do
					expect(`{id} {name} {(spot.x - x) ^ 2 + (spot.z - z) ^ 2 > (r + 20) ^ 2}`).toBe(`{id} {name} true`)
				end
				for _, a in def.questAnchors do
					expect(`{id} {a.id} {(a.x - x) ^ 2 + (a.z - z) ^ 2 > (r + 10) ^ 2}`).toBe(`{id} {a.id} true`)
				end
				-- level dry ground, nothing of the generator's that collides on it
				for dx = -r, r, 3 do
					for dz = -r, r, 3 do
						if dx * dx + dz * dz <= r * r then
							local bx, by = WorldModels.toLocal(entry.place, x + dx + offset.x, z + dz + offset.z)
							local h = base + floor(bx, by)
							local water = MapTerrain.water(map, x + dx, z + dz)
							expect(`{id} dry {water == nil or h > water + 0.8}`).toBe(`{id} dry true`)
							expect(
								`{id} level {math.abs(
									h
										- (
											base
											+ floor(entry.placement.camp.plaza[1][1], entry.placement.camp.plaza[1][2])
										)
								) < 1.5}`
							).toBe(`{id} level true`)
						end
					end
				end
				for _, b in WorldGen.get(map).all() do
					if table.find(entry.placement.replacesBuilds, b.name) then
						continue
					end
					local cs, sn = math.cos(math.rad(b.at.rot)), math.sin(math.rad(b.at.rot))
					for _, piece in b.bp.pieces do
						if piece.lod == "shell" then
							local px = b.at.x + cs * piece.p[1] + sn * piece.p[3]
							local pz = b.at.z - sn * piece.p[1] + cs * piece.p[3]
							if (px - x) ^ 2 + (pz - z) ^ 2 < r * r then
								error(`{id}: {b.name} stands in its open ground`)
							end
						end
					end
				end
			end
			-- its group stands there, led by its kind
			local home = 0
			for _, g in SpawnerPlan.map(map, Spawns.byMap[map]) do
				local data: any = g.data
				local d = math.sqrt((g.origin.x - offset.x - plaza[1]) ^ 2 + (g.origin.z - offset.z - plaza[2]) ^ 2)
				-- (2026-12-25: the cultists' ground keeps another group at its first seat, the village)
				local here = #WorldModels.camps(area) == 1 or d <= plaza[3]
				if g.area and g.area.id == area and data.post and here then
					home += 1
					expect(d + data.radius <= plaza[3]).toBe(true)
					expect(data.kind).toBe(camp.kind)
				end
			end
			expect(`{id} {home}`).toBe(`{id} 1`)
		end
	end)
end)
