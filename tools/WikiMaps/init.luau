--!strict
-- Wiki map SVGs (S37, docs/WIKI.md): build(opts) -> { files = { [name]: svg }, stats } for the city, the four
-- regions, the twelve caves and the world overview, drawn from the same shared data as the game's map (Data/Areas,
-- Data/Maps, Data/Portals, Data/Npcs, Data/Spawns, Logic/CavePlan, Logic/AreaSpawns). Pure: the CLI
-- tools/wikimap.luau writes the files, tests/wikimap.spec.luau checks them.
--
-- Every file: viewBox in map studs (x right, z down = north up like the game), layers <g id="layer-…"> in a fixed
-- order, interactive elements with id + data-id (area-, cave-, portal-, npc-, group-, boss-, node-), label
-- pairs <text lang="pl|en"> with level-of-detail classes lod-1..3, markers in screen pixels scaled by --k.

local Areas = require("../src/shared/Data/Areas")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Bosses = require("../src/shared/Data/Bosses")
local CavePlan = require("../src/shared/Logic/CavePlan")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local Clean = require("./WikiData/Clean")
local WorldBossData = require("../src/shared/Data/WorldBoss")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldPicture = require("../src/shared/Data/WorldPicture")
local WorldWays = require("../src/shared/Data/WorldWays")
local Monsters = require("../src/shared/Data/Monsters")
local Names = require("./WikiData/Names")
local Npcs = require("../src/shared/Data/Npcs")
local Places = require("./WikiData/Places")
local Portals = require("../src/shared/Data/Portals")
local Svg = require("@self/Svg")
local Visibility = require("./WikiData/Visibility")
local World = require("./WikiData/World")

local WikiMap = {}

WikiMap.OUT_DIR = "wiki/public/img/maps"
WikiMap.WORLD = { w = 2048, h = 2560 } -- the painted picture: 4 studs a unit (Data/WorldPicture.FRAME)
-- Size budgets in bytes (docs/WIKI.md, S37).
WikiMap.BUDGET = { region = 120000, city = 150000, cave = 60000, world = 60000 }
-- Default on-screen width the --k fallback assumes (a file opened on its own).
WikiMap.VIEW_PX = 900
-- 2026-12-28: a region lies on a crop of the game's painted world map (<map>-painted.webp over Places.frame, docs/WIKI.md);
-- the picture has the land, the water, the roads and the buildings, so the SVG draws only what the wiki links to.
WikiMap.PICTURES = "/img/maps"

function WikiMap.pictureUrl(mapId: string): string
	return `{WikiMap.PICTURES}/{mapId}-painted.webp`
end

local FALLBACK_BG = "#3A3A3A"

export type Opts = { readText: ((path: string) -> string?)?, only: { string }? }

type Ctx = {
	maps: { [string]: any },
	colors: { [string]: string },
	placements: { [string]: { any } },
	groups: { [string]: { any } },
	areaNames: { [string]: any },
	profiles: { [string]: string },
	warnings: { string },
}

local function color(ctx: Ctx, token: string): string
	return `var(--vw-map-{token},{ctx.colors[token] or FALLBACK_BG})`
end

local function header(w: number, h: number, x0: number, z0: number, id: string, k: number, title: any): { string }
	return {
		`<svg xmlns="http://www.w3.org/2000/svg" viewBox="{Svg.n(x0)} {Svg.n(z0)} {Svg.n(w)} {Svg.n(h)}" `
			.. `data-map="{Svg.esc(id)}" class="vw-mapsvg" role="img">`,
		Svg.el("title", nil, `{title.pl} / {title.en}`),
		Svg.style(k),
	}
end

local function layer(name: string, children: { string }, cls: string?): string
	return Svg.group({ { "id", `layer-{name}` }, { "class", cls } }, children)
end

local function nameOf(key: string): any
	return Names.of(key)
end

local function levels(min: number, max: number): string
	return if min == max then tostring(min) else `{min}–{max}`
end

-- Shared parts ---------------------------------------------------------------------------------------------------

-- The map's ground colour over its square, then `extra` (a region's mountains and relief picture) in the same layer.
local function background(ctx: Ctx, map: any, extra: { string }?): string
	local sx, sz = map.size.x, map.size.z
	local children = {
		Svg.el("rect", {
			{ "class", "m-bg" },
			{ "x", Svg.n(-sx / 2) },
			{ "y", Svg.n(-sz / 2) },
			{ "width", Svg.n(sx) },
			{ "height", Svg.n(sz) },
			{ "style", `fill:{color(ctx, "bg-" .. map.biome)}` },
		}),
	}
	for _, e in extra or {} do
		table.insert(children, e)
	end
	return layer("bg", children)
end

local function shade(map: any): string
	local sx, sz = map.size.x, map.size.z
	return Svg.el("rect", {
		{ "class", "m-shade" },
		{ "x", Svg.n(-sx / 2) },
		{ "y", Svg.n(-sz / 2) },
		{ "width", Svg.n(sx) },
		{ "height", Svg.n(sz) },
	})
end

local function portalShape(kind: string): (string, number)
	if kind == "portal" then
		return "arch", 7
	elseif kind == "gate" then
		return "square", 6
	elseif kind == "dungeon" then
		return "diamond", 8
	end
	return "square", 5
end

local function portalMarkers(ctx: Ctx, mapId: string): { string }
	local out = {}
	for _, p in Portals.list do
		if p.map == mapId and p.kind ~= "cave" and ctx.maps[p.target] then
			local shape, r = portalShape(p.kind)
			table.insert(
				out,
				Svg.marker({
					id = `portal-{p.id}`,
					dataId = p.id,
					x = p.x,
					z = p.z,
					cls = `m-{p.kind}`,
					shape = shape,
					r = r,
					name = ctx.maps[p.target].name,
					labelCls = "lod-2",
					extra = { { "data-kind", p.kind }, { "data-target", p.target } },
				})
			)
		end
	end
	return out
end

-- 2026-12-28: the named passes to the other lands (Data/WorldWays), each where its road leaves the picture.
local PASS_INSET = 16 -- screen pixels between a pass's sign and the picture's edge

local function passMarkers(ctx: Ctx, mapId: string, x0: number, z0: number, w: number, h: number): { string }
	local out = {}
	local offset = WorldLayout.offset(mapId) or { x = 0, z = 0 }
	local inset = PASS_INSET * w / WikiMap.VIEW_PX
	for _, way in WorldWays do
		local key = `worldmap.pass.{way.id}`
		local other = if way.from == mapId then way.to elseif way.to == mapId then way.from else nil
		if other and ctx.maps[other] and Names.has(key) then
			local pts = table.clone(way.pts)
			if way.to == mapId then
				local n = #pts
				for i = 1, n do
					pts[i] = way.pts[n + 1 - i]
				end
			end
			local x, z = pts[1][1] - offset.x, pts[1][2] - offset.z
			for _, p in pts do
				local px, pz = p[1] - offset.x, p[2] - offset.z
				x, z = px, pz
				if px < x0 or px > x0 + w or pz < z0 or pz > z0 + h then
					break
				end
			end
			table.insert(
				out,
				Svg.marker({
					id = `portal-{way.id}_{mapId}`,
					dataId = `{way.id}_{mapId}`,
					x = math.clamp(x, x0 + inset, x0 + w - inset),
					z = math.clamp(z, z0 + inset, z0 + h - inset),
					cls = "m-pass",
					shape = "square",
					r = 6,
					name = Names.of(key),
					labelCls = "lod-2",
					extra = { { "data-kind", "pass" }, { "data-target", other } },
				})
			)
		end
	end
	return out
end

local function npcMarkers(mapId: string): { string }
	local out = {}
	for _, n in Npcs.list do
		-- S103: NPCs hidden from the wiki (wiki = false; none since S109) get no marker
		if n.map == mapId and not n.decoration and n.wiki ~= false then
			local px, pz = Places.onPicture(mapId, n.position.x, n.position.z)
			table.insert(
				out,
				Svg.marker({
					id = `npc-{n.id}`,
					dataId = n.id,
					x = px,
					z = pz,
					cls = "m-npc",
					shape = "circle",
					r = 7,
					glyph = if n.icon ~= "" then n.icon else nil,
					name = nameOf(n.nameKey),
					labelCls = "lod-3",
				})
			)
		end
	end
	return out
end

local function groupMarkers(ctx: Ctx, mapId: string): { string }
	local out = {}
	for _, g in ctx.groups[mapId] or {} do
		local cls, shape, r, lod = "m-group", "circle", 3, "lod-3"
		if g.variant == "elite" then
			cls, shape, r, lod = "m-elite", "diamond", 6, "lod-2"
		elseif g.variant == "elite2" then
			cls, shape, r, lod = "m-elite2", "diamond", 9, "lod-1"
		end
		table.insert(
			out,
			Svg.marker({
				id = `group-{g.id}`,
				dataId = g.id,
				x = g.x,
				z = g.z,
				cls = `{cls} {lod}`,
				shape = shape,
				r = r,
				extra = { { "data-variant", g.variant }, { "data-area", g.area } },
			})
		)
	end
	return out
end

-- Region map --------------------------------------------------------------------------------------------------------

local function gatherLayer(ctx: Ctx, mapId: string): { string }
	local out = {}
	local points: { [string]: { string } } = {}
	local families: { [string]: string } = {}
	for i, p in ctx.placements[mapId] or {} do
		local family = string.match(p.kind, "^(%a+)_") or "vein"
		families[p.kind] = family
		if p.rect then
			local r = p.rect
			table.insert(
				out,
				Svg.el("rect", {
					{ "class", `m-gather m-gather-rect m-{family} m-{p.kind} lod-2` },
					{ "x", Svg.n(math.min(r[1], r[3])) },
					{ "y", Svg.n(math.min(r[2], r[4])) },
					{ "width", Svg.n(math.abs(r[3] - r[1])) },
					{ "height", Svg.n(math.abs(r[4] - r[2])) },
					{ "data-kind", p.kind },
					{ "data-n", p.n },
					{ "data-i", i },
				})
			)
		elseif p.x and p.z then
			points[p.kind] = points[p.kind] or {}
			-- a line of no length: its round or square cap is the sign, as wide as the stroke (the same size at every zoom)
			table.insert(points[p.kind], `M{Svg.n(p.x)} {Svg.n(p.z)}h0`)
		end
	end
	-- one path a kind: a link from an ore or a herb dims the others (WorldMap.svelte)
	for _, kind in Clean.keys(points) do
		local family = families[kind]
		local d = table.concat(points[kind])
		table.insert(
			out,
			Svg.el("path", { { "class", `m-gather-rim m-{family}` }, { "d", d }, { "data-kind", kind } })
		)
		table.insert(
			out,
			Svg.el("path", {
				{ "class", `m-gather-pt m-{family} m-{kind}` },
				{ "d", d },
				{ "data-kind", kind },
				{ "data-n", #points[kind] },
			})
		)
	end
	return out
end

local function region(ctx: Ctx, mapId: string): string
	local map = ctx.maps[mapId]
	local data = Areas.byMap[mapId]
	local x0, z0, w0, h0 = Places.frame(mapId)
	local out = header(w0, h0, x0, z0, mapId, w0 / WikiMap.VIEW_PX, map.name)
	table.insert(
		out,
		layer("bg", {
			Svg.el("rect", {
				{ "class", "m-bg" },
				{ "x", Svg.n(x0) },
				{ "y", Svg.n(z0) },
				{ "width", Svg.n(w0) },
				{ "height", Svg.n(h0) },
				{ "style", `fill:{color(ctx, "bg-" .. map.biome)}` },
			}),
			Svg.el("image", {
				{ "class", "m-painted" },
				{ "href", WikiMap.pictureUrl(mapId) },
				{ "x", Svg.n(x0) },
				{ "y", Svg.n(z0) },
				{ "width", Svg.n(w0) },
				{ "height", Svg.n(h0) },
				{ "preserveAspectRatio", "none" },
			}),
		})
	)
	-- areas
	local areas, labels = {}, {}
	for _, a in data.areas do
		local r = a.rect
		local x1, z1 = math.min(r[1], r[3]) + 3, math.min(r[2], r[4]) + 3
		local w, h = math.abs(r[3] - r[1]) - 6, math.abs(r[4] - r[2]) - 6
		table.insert(
			areas,
			Svg.el("rect", {
				{ "id", `area-{a.id}` },
				{ "data-id", a.id },
				{ "class", "m-area" },
				{ "x", Svg.n(x1) },
				{ "y", Svg.n(z1) },
				{ "width", Svg.n(w) },
				{ "height", Svg.n(h) },
				{ "rx", "10" },
				{ "data-lv", `{a.lv[1]}-{a.lv[2]}` },
				{ "data-profile", a.profile },
			})
		)
		local lv = levels(a.lv[1], a.lv[2])
		table.insert(
			labels,
			Svg.group({
				{ "class", "m-al lod-1" },
				{ "data-for", `area-{a.id}` },
				{ "transform", `translate({Svg.n(x1 + w / 2)} {Svg.n(z1 + h / 2)})` },
			}, {
				Svg.group({ { "class", "k" } }, {
					Svg.label(ctx.areaNames[a.id], "m-alabel", 0, -3),
					Svg.el(
						"text",
						{ { "class", "m-alabel m-alv" }, { "y", "13" } },
						lv
					),
				}),
			})
		)
	end
	table.insert(out, layer("areas", areas))
	table.insert(out, layer("groups", groupMarkers(ctx, mapId)))
	table.insert(out, layer("gather", gatherLayer(ctx, mapId)))
	local ways = portalMarkers(ctx, mapId)
	table.move(passMarkers(ctx, mapId, x0, z0, w0, h0), 1, 99, #ways + 1, ways)
	table.insert(out, layer("portals", ways))
	local caves = {}
	for _, e in data.caves do
		local cave = Areas.caves.get(e.cave)
		if cave and ctx.maps[e.cave] then
			table.insert(
				caves,
				Svg.marker({
					id = `cave-{e.cave}`,
					dataId = e.cave,
					x = e.x,
					z = e.z,
					cls = "m-cave",
					shape = "diamond",
					r = 8,
					rot = e.rot,
					name = ctx.maps[e.cave].name,
					labelCls = "lod-2",
					extra = { { "data-target", e.cave } },
				})
			)
		end
	end
	table.insert(out, layer("caves", caves))
	table.insert(out, layer("npcs", npcMarkers(mapId)))
	-- the world boss wakes in the open: his place from the game (Data/WorldBoss)
	local bosses = {}
	local worldBoss = Bosses.get(WorldBossData.boss)
	if WorldBossData.map == mapId and worldBoss then
		local spot = WorldBossData.spots[1]
		table.insert(
			bosses,
			Svg.marker({
				id = `boss-{worldBoss.id}`,
				dataId = worldBoss.id,
				x = spot.x,
				z = spot.z,
				cls = "m-boss",
				shape = "diamond",
				r = 11,
				glyph = "☠",
				name = Names.of(spot.nameKey),
				labelCls = "lod-1",
			})
		)
	end
	table.insert(out, layer("bosses", bosses))
	table.insert(out, layer("labels", labels))
	table.insert(out, "</svg>")
	return table.concat(out)
end

-- City ------------------------------------------------------------------------------------------------------------

local function city(ctx: Ctx): string
	local map = ctx.maps.city
	local sx, sz = map.size.x, map.size.z
	local out = header(sx, sz, -sx / 2, -sz / 2, "city", sx / WikiMap.VIEW_PX, map.name)
	-- 2026-12-28: the city as the game's painted map shows it (public/img/maps/city-painted.webp, docs/WIKI.md) instead
	-- of the flat town sketch
	table.insert(
		out,
		background(ctx, map, {
			Svg.el("image", {
				{ "class", "m-painted" },
				{ "href", WikiMap.pictureUrl("city") },
				{ "x", Svg.n(-sx / 2) },
				{ "y", Svg.n(-sz / 2) },
				{ "width", Svg.n(sx) },
				{ "height", Svg.n(sz) },
			}),
		})
	)
	table.insert(out, layer("areas", {}))
	table.insert(out, layer("portals", portalMarkers(ctx, "city")))
	table.insert(out, layer("npcs", npcMarkers("city")))
	table.insert(out, layer("labels", {}))
	table.insert(out, "</svg>")
	return table.concat(out)
end

-- Caves -----------------------------------------------------------------------------------------------------------

-- Corridors of a hand-made boss cave are only in its server layout: join the rooms by a minimum spanning tree of
-- their centres (a schematic, docs/WIKI.md "Decyzje").
local function spanningTree(rooms: { any }): { any }
	local inTree = { [1] = true }
	local out = {}
	for _ = 2, #rooms do
		local best, bi, bj = math.huge, 0, 0
		for i in inTree do
			for j, b in rooms do
				if not inTree[j] then
					local a = rooms[i]
					local d = (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2
					if d < best then
						best, bi, bj = d, i, j
					end
				end
			end
		end
		if bj == 0 then
			break
		end
		inTree[bj] = true
		table.insert(out, { ax = rooms[bi].x, az = rooms[bi].z, bx = rooms[bj].x, bz = rooms[bj].z, w = 16 })
	end
	return out
end

local function cave(ctx: Ctx, caveId: string): string
	local map = ctx.maps[caveId]
	local def = Areas.caves.get(caveId) :: any
	local sx, sz = map.size.x, map.size.z
	local out = header(sx, sz, -sx / 2, -sz / 2, caveId, sx / 600, map.name)
	table.insert(out, background(ctx, map))
	local rooms = AreaSpawns.caveRooms(def)
	local corridors = if def.rooms or not def.seed then spanningTree(rooms) else CavePlan.plan(def).corridors
	local floor = {}
	local byWidth: { [number]: { string } } = {}
	for _, c in corridors do
		byWidth[c.w] = byWidth[c.w] or {}
		table.insert(byWidth[c.w], Svg.polyline({ c.ax, c.az, c.bx, c.bz }))
	end
	for _, w in Clean.keys(byWidth) do
		table.insert(
			floor,
			Svg.el(
				"path",
				{ { "class", "m-corr" }, { "d", table.concat(byWidth[w]) }, { "style", `stroke-width:{Svg.n(w)}` } }
			)
		)
	end
	local water = {}
	local engine = CaveTerrain.get(caveId)
	if engine then
		-- S48: the real floor of a cave on the cave engine (merged cells of the outline) and its liquids
		floor = {}
		local d = {}
		for _, rect in engine.outline(8) do
			table.insert(
				d,
				`M{Svg.n(rect.x - rect.w / 2)} {Svg.n(rect.z - rect.d / 2)}h{Svg.n(rect.w)}v{Svg.n(rect.d)}h{Svg.n(
					-rect.w
				)}z`
			)
		end
		table.insert(floor, Svg.el("path", { { "class", "m-floor" }, { "d", table.concat(d) } }))
		local wd = {}
		-- S50: lava orange (pools, channels, moats), water blue
		local lava, lavaLines = {}, {}
		for _, f in engine.shape.features do
			if f.kind == "pool" and f.liquid == "lava" then
				table.insert(lava, Svg.circlePath(f.x, f.z, f.r))
			elseif f.kind == "pool" then
				table.insert(wd, Svg.circlePath(f.x, f.z, f.r))
			elseif f.kind == "stream" and f.liquid == "lava" then
				table.insert(lavaLines, { Svg.polyline(f.points), f.width })
			elseif f.kind == "moat" then
				table.insert(lavaLines, { Svg.circlePath(f.x, f.z, (f.inner + f.outer) / 2), f.outer - f.inner })
			end
		end
		if #wd > 0 then
			table.insert(water, Svg.el("path", { { "class", "m-water" }, { "d", table.concat(wd) } }))
		end
		if #lava > 0 then
			table.insert(
				water,
				Svg.el("path", { { "class", "m-water" }, { "style", "fill:#E8541A" }, { "d", table.concat(lava) } })
			)
		end
		for _, l in lavaLines do
			table.insert(
				water,
				Svg.el("path", {
					{ "class", "m-stream" },
					{ "style", `stroke:#E8541A;stroke-width:{Svg.n(l[2])}` },
					{ "d", l[1] },
				})
			)
		end
	else
		local circles = {}
		for _, r in rooms do
			table.insert(circles, Svg.circlePath(r.x, r.z, r.r))
		end
		table.insert(floor, Svg.el("path", { { "class", "m-floor" }, { "d", table.concat(circles) } }))
	end
	table.insert(out, layer("water", water))
	table.insert(out, layer("roads", floor))
	table.insert(out, shade(map))
	local roomEls = {}
	for i, r in rooms do
		local kind = if i == 1 then "entrance" elseif def.boss and i == #rooms then "antechamber" else "room"
		table.insert(
			roomEls,
			Svg.el("circle", {
				{ "id", `room-{caveId}-{i}` },
				{ "class", `m-room m-room-{kind}` },
				{ "cx", Svg.n(r.x) },
				{ "cy", Svg.n(r.z) },
				{ "r", Svg.n(r.r) },
			})
		)
	end
	table.insert(out, layer("rooms", roomEls))
	table.insert(out, layer("groups", groupMarkers(ctx, caveId)))
	table.insert(out, layer("portals", portalMarkers(ctx, caveId)))
	local bosses = {}
	if def.boss then
		local boss = Bosses.forRegion(def.region)
		local gate = Portals.get(`dungeon_{def.region}`)
		if boss and gate then
			table.insert(
				bosses,
				Svg.marker({
					id = `boss-{boss.id}`,
					dataId = boss.id,
					x = gate.x - 24,
					z = gate.z + 40,
					cls = "m-boss",
					shape = "diamond",
					r = 11,
					glyph = "☠",
					name = Names.of(boss.nameKey),
					labelCls = "lod-1",
					extra = { { "data-target", `dungeon_{def.region}` } },
				})
			)
		end
	end
	table.insert(out, layer("npcs", {}))
	table.insert(out, layer("bosses", bosses))
	table.insert(out, layer("labels", {}))
	table.insert(out, "</svg>")
	return table.concat(out)
end

-- World -----------------------------------------------------------------------------------------------------------

-- 2026-12-28: the overview lies on the game's painted map of the one world (tools/worldmap, the picture of the map
-- window; wiki/public/img/maps/world-painted.webp): every marker stands where the place is in the world.
function WikiMap.worldPos(mapId: string, x: number, z: number): (number, number)
	local W, frame = WikiMap.WORLD, WorldPicture.FRAME
	local offset = WorldLayout.offset(mapId) or { x = 0, z = 0 }
	return (offset.x + x - frame.x) / frame.w * W.w, (offset.z + z - frame.z) / frame.h * W.h
end

-- The names of the lands stand clear of each other and of the cave mouths (studs from the map's middle).
local NAME_SHIFT: { [string]: { x: number, z: number } } = {
	city = { x = 0, z = -100 },
	meadows = { x = -250, z = 1000 },
	duskwood = { x = -900, z = 300 },
	ashen = { x = 600, z = 750 },
	frostpeak = { x = -800, z = 150 },
}

-- Where a map of the overview stands: the middle of a region or the city, a cave at its entrance on the region's land.
local function worldPlace(m: any): (number, number)
	if m.kind == "cave" then
		for region, data in Areas.byMap do
			for _, e in data.caves do
				if e.cave == m.id then
					return WikiMap.worldPos(region, e.x, e.z)
				end
			end
		end
	end
	local shift = NAME_SHIFT[m.id] or { x = 0, z = 0 }
	return WikiMap.worldPos(m.id, shift.x, shift.z)
end

local ZONE_GLOW = { green = "#5FCF6B", yellow = "#E8C25A", red = "#E0503F" }

local function world(ctx: Ctx): string
	local W = WikiMap.WORLD
	local out = header(W.w, W.h, 0, 0, "world", 1, { pl = "Mapa świata", en = "World map" })
	local defs = {}
	for _, zone in { "green", "yellow", "red" } do
		table.insert(
			defs,
			Svg.el("radialGradient", { { "id", `glow-{zone}` } }, {
				Svg.el("stop", { { "offset", "0" }, { "stop-color", ZONE_GLOW[zone] }, { "stop-opacity", ".32" } }),
				Svg.el("stop", { { "offset", "1" }, { "stop-color", ZONE_GLOW[zone] }, { "stop-opacity", "0" } }),
			})
		)
	end
	table.insert(out, Svg.el("defs", nil, defs))
	table.insert(
		out,
		layer("bg", {
			Svg.el(
				"rect",
				{ { "class", "m-wbg" }, { "x", "0" }, { "y", "0" }, { "width", Svg.n(W.w) }, { "height", Svg.n(W.h) } }
			),
			Svg.el("image", {
				{ "class", "m-painted" },
				{ "href", WikiMap.pictureUrl("world") },
				{ "x", "0" },
				{ "y", "0" },
				{ "width", Svg.n(W.w) },
				{ "height", Svg.n(W.h) },
			}),
		})
	)
	local ids = {}
	for _, id in Clean.keys(ctx.maps) do
		local m = ctx.maps[id]
		if m.worldMap.x ~= 0 or m.worldMap.y ~= 0 then
			table.insert(ids, id)
		end
	end
	-- zone glows of the city and the caves (the regions are all yellow: a glow over the whole picture says nothing)
	local glows = {}
	for _, id in ids do
		local m = ctx.maps[id]
		if m.kind == "region" then
			continue
		end
		local x, y = worldPlace(m)
		local r = if m.kind == "cave" then 60 else 170
		table.insert(
			glows,
			Svg.el("circle", {
				{ "class", `m-glow m-glow-{m.zone}` },
				{ "data-for", `node-{id}` },
				{ "cx", Svg.n(x) },
				{ "cy", Svg.n(y) },
				{ "r", Svg.n(r) },
				{ "fill", `url(#glow-{m.zone})` },
			})
		)
	end
	table.insert(out, layer("zones", glows))
	-- nodes: regions and the city as plates, caves as diamonds on top of them; bosses next to the cave with the gate
	local nodes, bosses = {}, {}
	local ordered = table.clone(ids)
	table.sort(ordered, function(a, b)
		local ca, cb = ctx.maps[a].kind == "cave", ctx.maps[b].kind == "cave"
		if ca ~= cb then
			return cb
		end
		return a < b
	end)
	for _, id in ordered do
		local m = ctx.maps[id]
		local x, y = worldPlace(m)
		local lv = levels(m.minLevel, m.maxLevel)
		if m.kind == "cave" then
			table.insert(
				nodes,
				Svg.marker({
					id = `node-{id}`,
					dataId = id,
					x = x,
					z = y,
					cls = "m-node m-cavenode",
					shape = "diamond",
					r = 7,
					name = m.name,
					labelCls = "lod-2",
					extra = { { "data-kind", m.kind }, { "data-zone", m.zone } },
				})
			)
			local def = Areas.caves.get(id)
			if def and def.boss then
				local boss = Bosses.forRegion(def.region)
				if boss then
					table.insert(
						bosses,
						Svg.marker({
							id = `boss-{boss.id}`,
							dataId = boss.id,
							x = x,
							z = y + 70,
							cls = "m-boss",
							shape = "diamond",
							r = 9,
							glyph = "☠",
							name = Names.of(boss.nameKey),
							labelCls = "lod-2",
							extra = { { "data-target", `dungeon_{def.region}` } },
						})
					)
				end
			end
		else
			local name = m.name
			local width = math.max(utf8.len(name.pl) or 10, utf8.len(name.en) or 10) * 11 + 34
			table.insert(
				nodes,
				Svg.group({
					{ "id", `node-{id}` },
					{ "data-id", id },
					{ "class", `mk m-node m-{m.kind}node` },
					{ "data-kind", m.kind },
					{ "data-zone", m.zone },
					{ "transform", `translate({Svg.n(x)} {Svg.n(y)})` },
				}, {
					Svg.group({ { "class", "k" } }, {
						Svg.el("rect", {
							{ "class", "m-plate" },
							{ "x", Svg.f(-width / 2) },
							{ "y", "-22" },
							{ "width", Svg.f(width) },
							{ "height", "46" },
						}),
						Svg.label(name, "m-node-name", 0, 2),
						Svg.label({ pl = `Poz. {lv}`, en = `Lv. {lv}` }, "m-node-lv", 0, 17),
					}),
				})
			)
		end
	end
	table.insert(out, layer("nodes", nodes))
	table.insert(out, layer("bosses", bosses))
	table.insert(out, "</svg>")
	return table.concat(out)
end

-- Build -----------------------------------------------------------------------------------------------------------

function WikiMap.context(opts: Opts?): Ctx
	local o: Opts = opts or {}
	local warnings = {}
	local hidden = Visibility.collect()
	local maps = {}
	for _, m in World.mapsData(hidden) do
		maps[m.id] = m
	end
	local colors = {}
	local sketchText = if o.readText then o.readText("src/client/UI/MapSketch.luau") else nil
	for _, c in Places.sketchColors(sketchText, warnings) do
		colors[c.name] = c.hex
	end
	local areaNames = {}
	for _, data in Areas.byMap do
		for _, a in data.areas do
			areaNames[a.id] = Names.of(a.nameKey)
		end
	end
	local profiles = {}
	local okProfiles, AreaProfiles = pcall(function()
		return require("../src/shared/Data/AreaProfiles")
	end)
	if okProfiles and AreaProfiles then
		for id, p in (AreaProfiles :: any).byId or {} do
			profiles[id] = p.icon
		end
	end
	local ctx: any = {
		maps = maps,
		colors = colors,
		placements = Places.gather(o.readText, warnings),
		groups = Places.groups(),
		areaNames = areaNames,
		profiles = profiles,
		warnings = warnings,
	}
	return ctx
end

-- Every file name (without .svg) and its builder.
function WikiMap.names(ctx: Ctx): { string }
	local names = { "world", "city" }
	for _, id in Places.REGION_MAPS do
		if ctx.maps[id] then
			table.insert(names, id)
		end
	end
	for _, c in Areas.caves.list do
		if ctx.maps[c.id] then
			table.insert(names, c.id)
		end
	end
	return names
end

function WikiMap.kindOf(name: string): string
	if name == "world" or name == "city" then
		return name
	end
	return if Areas.byMap[name] then "region" else "cave"
end

function WikiMap.build(opts: Opts?): { files: { [string]: string }, warnings: { string }, ctx: any }
	local o: Opts = opts or {}
	local ctx = WikiMap.context(o)
	local files = {}
	for _, name in WikiMap.names(ctx) do
		if not o.only or table.find(o.only, name) then
			local kind = WikiMap.kindOf(name)
			local svg
			if kind == "world" then
				svg = world(ctx)
			elseif kind == "city" then
				svg = city(ctx)
			elseif kind == "region" then
				svg = region(ctx, name)
			else
				svg = cave(ctx, name)
			end
			files[name] = svg .. "\n"
		end
	end
	return { files = files, warnings = ctx.warnings, ctx = ctx }
end

-- Monster names of a map's groups, for tests and the CLI table.
function WikiMap.monsterName(kind: string): any
	local def = Monsters.get(kind)
	return if def then Names.of(def.nameKeys.normal) else nil
end

return WikiMap
