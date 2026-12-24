--!strict
-- City view, step 3 (docs/MAPA-KODU.md "Przegląd miasta"): everything the game places in the city of Vaelthorn as one
-- JSON file for tools/cityview/render.py. The game's own code does the placing: this tool loads the real
-- Util/KitAssets, Util/BlueprintBuild, Util/TownModels and World/ChampionSquare with stand-ins for the Roblox API (the
-- datatypes of @lune/roblox, recording Instances) and the template boxes measured in the GLB files
-- (tools/cityview/sizes.json), so a model's fit, turn, stretch, sink and colours are the game's by construction.
--
--     lune run tools/cityview/export.luau [out.json] [hour]     (default /home/user/cache/kit/city.json, 18.5)
--
-- Every model counts as imported when its GLB is in sizes.json; a slot whose model has none (the old library packs)
-- keeps the generator's pieces and is listed in `missing`. World axes and studs of the map (y up, north -z).

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox: any = require("@lune/roblox")
local serde = require("@lune/serde")

local OUT = process.args[1] or "/home/user/cache/kit/city.json"
local HOUR = tonumber(process.args[2] or "") or 18.5
local SHARED = "src/shared"

local SIZES: { [string]: any } = serde.decode("json", fs.readFile("tools/cityview/sizes.json")) :: any

-- Stand-ins for the Roblox API ------------------------------------------------------------------------------------

local Vector3, CFrame, Color3, Enum = roblox.Vector3, roblox.CFrame, roblox.Color3, roblox.Enum

local parts: { any } = {} -- every part made
local lights: { any } = {}
local models: { any } = {} -- every KitAssets.place
local current: { [string]: any } = {} -- the Build being made

local Fake: any = {}
Fake.__index = Fake
-- (a SpecialMesh marks the part it is put in: an uneven ball)
function Fake.__newindex(self: any, key: string, value: any)
	rawset(self, key, value)
	if key == "Parent" and rawget(self, "ClassName") == "SpecialMesh" then
		rawset(value, "specialMesh", "ball")
	end
end
local function fake(class: string): any
	return setmetatable({ ClassName = class, Name = class, attributes = {} }, Fake)
end
function Fake.IsA(self: any, class: string): boolean
	return self.ClassName == class or (class == "BasePart" and string.find(self.ClassName, "Part", 1, true) ~= nil)
end
function Fake.SetAttribute(self: any, key: string, value: any)
	self.attributes[key] = value
end
function Fake.GetAttribute(self: any, key: string): any
	return self.attributes[key]
end
function Fake.GetAttributeChangedSignal(): any
	return { Connect = function() end }
end
function Fake.GetDescendants(): { any }
	return {}
end
Fake.GetChildren = Fake.GetDescendants
function Fake.FindFirstChild(): any
	return nil
end
function Fake.Destroy(self: any)
	self.destroyed = true
end
function Fake.Clone(self: any): any
	return self
end
function Fake.GetBoundingBox(self: any): (any, any)
	return CFrame.new(0, self.size.Y / 2, 0), self.size
end

local Instance = {
	new = function(class: string): any
		local it = fake(class)
		if class == "Part" or class == "WedgePart" or class == "CornerWedgePart" then
			it.build = current.name
			it.tag = current.tag
			it.Transparency = 0
			table.insert(parts, it)
		elseif class == "PointLight" or class == "SpotLight" then
			table.insert(lights, it)
		end
		return it
	end,
}

-- a template of Assets.Kit: its box only
local function template(name: string): any
	local size = SIZES[name]
	if not size then
		return nil
	end
	local it = fake("Model")
	it.Name = name
	it.size = Vector3.new(size.size[1], size.size[2], size.size[3])
	return it
end

local folders: any = {
	FindFirstChild = function(_: any, _prefix: string)
		return {
			FindFirstChild = function(_: any, name: string)
				return template(name)
			end,
		}
	end,
}
local assets = {
	FindFirstChild = function(): any
		return folders
	end,
}

-- a script of the repository by its path (Shared.Util.KitAssets, script.Parent.X)
local function at(path: string): any
	return setmetatable({ path = path }, {
		__index = function(_: any, key: string): any
			if key == "Parent" then
				return at(string.match(path, "^(.*)/[^/]+$") :: string)
			end
			return at(`{path}/{key}`)
		end,
	})
end
local services: { [string]: any } = {
	ReplicatedStorage = {
		Shared = at(SHARED),
		FindFirstChild = function(): any
			return assets
		end,
	},
	CollectionService = { AddTag = function() end },
}
local game = {
	GetService = function(_: any, name: string): any
		return services[name] or {}
	end,
}
local workspace = {
	GetAttribute = function(): any
		return nil
	end,
}

-- `require` as the game's: a module with the Roblox API runs here with the stand-ins, a pure one as Lune's own
local loaded: { [string]: any } = {}
local function load(ref: any): any
	local path: string = ref.path
	if loaded[path] then
		return loaded[path]
	end
	local file = `{path}.luau`
	local source = if fs.isFile(file) then fs.readFile(file) else ""
	if not string.find(source, "game:GetService", 1, true) then
		loaded[path] = (require :: any)(`../../{path}`)
		return loaded[path]
	end
	local chunk = luau.load(
		source,
		{
			debugName = path,
			environment = {
				game = game,
				workspace = workspace,
				script = at(path),
				require = load,
				Instance = Instance,
				Vector3 = Vector3,
				CFrame = CFrame,
				Color3 = Color3,
				Enum = Enum,
				ColorSequence = { new = function() end },
				NumberSequence = { new = function() end },
				typeof = typeof,
				warn = function() end,
				task = { wait = function() end },
			},
			injectGlobals = true,
		} :: any
	)
	loaded[path] = chunk()
	return loaded[path]
end

local Shared = at(SHARED)
local KitAssets = load(Shared.Util.KitAssets)
local KitColors = load(Shared.Data.KitColors)
local Kit = load(Shared.Data.Kit)

-- the placing itself: recorded instead of cloned; `look` = the paint the callers add (colours by part name, hidden
-- parts, transparency)
function KitAssets.place(p: any, _parent: any): any
	local it = fake("Model")
	it.size = p.template.size
	it.placement = p
	it.build = current.name
	it.tag = current.tag
	it.look = {}
	table.insert(models, it)
	return it
end
function KitAssets.paintNamed(model: any, colors: any, hide: any, transparent: any)
	if model.placement then
		model.look = { colors = colors, hide = hide, transparent = transparent }
	end
end

local BlueprintBuild = load(Shared.Util.BlueprintBuild)
local TownModels = load(Shared.Util.TownModels)
local KitPick = load(Shared.Logic.KitPick)
local KitShadow = load(Shared.Logic.KitShadow)
local Town = load(Shared.Data.Town)
local TownGen = load(Shared.Logic.TownGen)
local TownTerrain = load(Shared.Logic.TownTerrain)
local TownSigns = load(Shared.Logic.TownSigns)
local MapLooks = load(Shared.Data.MapLooks)
local Maps = load(Shared.Data.Maps)
local DayCycle = load(Shared.Logic.DayCycle)
local WorldModels = load(Shared.Logic.WorldModels)
local ChampionSquare = load(at("src/server/World/ChampionSquare"))

-- The city as World/Layouts/city and the client's detail level (every level near, "high") build it ------------------

local origin = Vector3.zero
local resolver = KitAssets.resolver("city")
local lost: { [string]: any } = {} -- the slots whose model has no GLB here: { model, slots, at (the first one) }
for _, build in TownModels.skip(TownGen.all(Town.city, TownTerrain.heightAt)) do
	current = { name = build.name, tag = build.tag or "misc" }
	local first = #models
	local function kit(slot: any, base: any): any
		local p = resolver(slot, base)
		if p then
			p.slot = slot
		elseif slot.key then
			-- which model it would have been
			local q = slot.p
			local foot = base * Vector3.new(q[1], q[2], q[3])
			local choice = KitPick.pick(slot.key, "city", foot.X, foot.Z, slot.s, slot.x, slot.room)
			if choice then
				local name = choice.variant.model
				local row = lost[name] or { model = name, slots = 0, at = { math.round(foot.X), math.round(foot.Z) } }
				row.slots += 1
				lost[name] = row
			end
		end
		return p
	end
	BlueprintBuild.build(
		build,
		origin,
		{ shell = true, detail = true, near = true, fine = true },
		fake("Folder"),
		nil,
		kit,
		nil
	)
	for i = first + 1, #models do
		local model = models[i]
		local slot = model.placement.slot
		if not slot then
			continue
		end
		model.key = slot.key
		-- BlueprintBuild gives a lamp's glowing parts the lamp piece's colour
		if slot.fx then
			local index = table.find(build.bp.kits, slot)
			for _, piece in build.bp.pieces do
				if piece.k == index and piece.tag == "lamp" then
					model.lamp = piece.c
					break
				end
			end
		end
	end
end
current = { name = "TownModels", tag = "model" }
local n = #models
for id in TownModels.place(origin, fake("Folder")) do
	current.id = id
end
TownModels.placeBridges(origin, fake("Folder"))
for i = n + 1, #models do
	models[i].build = models[i].Name
end
n = #models
for _, spot in TownModels.statueSpots(origin) do
	spot.make(fake("Folder"))
end
for i = n + 1, #models do
	models[i].build = `arena {models[i].Name}`
end
current = { name = "ChampionSquareFame", tag = "model" }
ChampionSquare.build(origin, fake("Folder"))

-- the service signs (Prefabs.signpost; the names on the boards are the client's, not drawn here)
current = { name = "Signpost", tag = "sign" }
local signHeight = 8.46
do
	local source = fs.readFile("src/server/World/Prefabs.luau")
	signHeight = tonumber(string.match(source, "SIGN_MODEL_HEIGHT = ([%d%.]+)")) :: number
	local model, height = KitAssets.model("city_signpost_04")
	for _, sign in TownSigns.list() do
		current.name = `Signpost_{sign.at}`
		if model then
			KitAssets.place({
				template = model,
				cframe = CFrame.new(sign.x, TownTerrain.heightAt(sign.x, sign.z), sign.z)
					* CFrame.Angles(0, math.rad(sign.rot), 0),
				scale = signHeight / height,
				extent = height,
			}, nil)
		end
	end
end

-- the field watch on the Merchant Road and anything else the open world stands on the city's square (as
-- World/WorldModelWriter.placeOne; the ground under it: the city's height at its place)
for _, entry in WorldModels.active() do
	local p, place, geo = entry.placement, entry.place, entry.geo
	if math.abs(place.x) > 640 or math.abs(place.z) > 640 or not TownModels.present(geo.model) then
		continue
	end
	local model, height = KitAssets.model(geo.model)
	local lo, hi = geo.box.min, geo.box.max
	local function pos(q: { number }): any
		return Vector3.new(-q[1], q[3], q[2])
	end
	local frame = CFrame.new(
		place.x,
		TownTerrain.heightAt(place.x, place.z) - (p.ground and p.ground.sink or 0),
		place.z
	) * CFrame.Angles(0, math.rad(place.rot), 0)
	local pivot = CFrame.new(pos({ (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, lo[3] }))
	if geo.piece and geo.origin then
		local o = geo.origin
		pivot = CFrame.Angles(0, -math.rad(geo.yaw or 0), 0) * CFrame.new(pos({ -o[1], -o[2], -o[3] })) * pivot
	end
	current = { name = `WorldModel_{p.id}`, tag = "world" }
	local placed = KitAssets.place(
		{ template = model, cframe = frame * pivot, scale = (hi[3] - lo[3]) / height, extent = height },
		nil
	)
	placed.look = { colors = geo.colors, hide = geo.hide, transparent = geo.transparent, only = geo.piece }
end

-- JSON -----------------------------------------------------------------------------------------------------------

local function r4(v: number): number
	return math.floor(v * 10000 + 0.5) / 10000
end
local function matrix(cf: any): { number }
	local out = {}
	for _, v in { cf:GetComponents() } do
		table.insert(out, r4(v))
	end
	return out
end
local function vec(v: any): { number }
	return { r4(v.X), r4(v.Y), r4(v.Z) }
end
local function hexOf(c: any): string
	return string.format(
		"#%02X%02X%02X",
		math.floor(c.R * 255 + 0.5),
		math.floor(c.G * 255 + 0.5),
		math.floor(c.B * 255 + 0.5)
	)
end

local out: { [string]: any } = { hour = HOUR }

-- the looks (colours, hidden parts, transparency) once each
local looks: { any } = {}
local lookIds: { [string]: number } = {}
local function lookId(it: any): number
	local p = it.placement
	local own = KitColors[p.template.Name]
	local look = it.look
	local colors = table.clone(own or {})
	for k, v in look.colors or {} do
		colors[k] = v
	end
	-- the parts that cast no shadow (Logic/KitShadow, Util/KitAssets.paintNamed)
	local flat = {}
	for _, part in SIZES[p.template.Name].parts do
		local name: string = part[1]
		if not KitShadow.casts(name) or string.find(name, "fuga", 1, true) or string.find(name, "mgla", 1, true) then
			table.insert(flat, name)
		end
	end
	local row = {
		flat = flat,
		model = p.template.Name,
		colors = colors,
		words = p.colors,
		hide = look.hide,
		only = look.only,
		transparent = look.transparent or Kit.TRANSPARENT,
		lamp = it.lamp,
		tint = p.tint and hexOf(p.tint) or nil,
		paint = p.paint and { color = hexOf(p.paint.color), material = p.paint.material.Name } or nil,
	}
	local keys = {}
	for k, v in colors do
		table.insert(keys, `{k}={v}`)
	end
	for k, v in p.colors or {} do
		table.insert(keys, `w{k}={v}`)
	end
	table.sort(keys)
	local id = `{row.model}|{table.concat(keys, ",")}|{it.lamp}|{look.only}|{row.tint}|{look.hide ~= nil}`
	if not lookIds[id] then
		table.insert(looks, row)
		lookIds[id] = #looks
	end
	return lookIds[id]
end

local placedOut = {}
for _, it in models do
	local p = it.placement
	table.insert(placedOut, {
		look = lookId(it),
		build = it.build,
		tag = it.tag,
		key = it.key,
		cf = matrix(p.cframe),
		scale = r4(p.scale),
		stretch = p.stretch and r4(p.stretch) or nil,
		axis = p.axis and vec(p.axis) or nil,
		grow = p.grow and { up = vec(p.grow.up), high = p.grow.high, across = vec(p.grow.across), wide = p.grow.wide }
			or nil,
		skirt = p.skirt and p.skirt > 0.05 and p.skirt or nil,
		plan = p.plan ~= nil or nil,
	})
end
out.looks, out.models = looks, placedOut
out.skirt = Kit.skirt

local night = HOUR >= MapLooks.NIGHT.from or HOUR < MapLooks.NIGHT.to
out.night = night
local piecesOut = {}
for _, it in parts do
	if it.destroyed or not it.CFrame or not it.Size or it.Name == "Light" then
		continue
	end
	local fx = it.attributes.Fx
	local fire = fx == "fire" or fx == "ember"
	if it.Transparency >= 0.98 and not fire then
		continue
	end
	local mesh = it.specialMesh
	local shape = if it.ClassName == "WedgePart"
		then "wedge"
		elseif it.ClassName == "CornerWedgePart" then "corner"
		elseif it.Shape == Enum.PartType.Cylinder then "cyl"
		elseif it.Shape == Enum.PartType.Ball then "ball"
		else mesh
	local material = it.Material and it.Material.Name or "Plastic"
	local color = it.Color and hexOf(it.Color) or "#A3A2A5"
	if
		night
		and fx == "window"
		and DayCycle.windowLit(it.CFrame.Position.X, it.CFrame.Position.Y, it.CFrame.Position.Z, MapLooks.windows.share)
	then
		material, color = "Neon", MapLooks.windows.color
	elseif fx == "lamp" then
		material = if night then "Neon" else "Glass"
	end
	table.insert(piecesOut, {
		s = shape,
		cf = matrix(it.CFrame),
		size = vec(it.Size),
		c = color,
		m = material,
		t = if it.Transparency > 0.001 and it.Transparency < 0.98 then r4(it.Transparency) else nil,
		fx = fx,
		fire = fire or nil,
		build = it.build,
		tag = it.tag,
	})
end
-- the far vistas of the horizon (Data/Horizons `far`; the rest of the ring lies under the neighbour maps)
local cityHorizon = load(Shared.Data.Horizons).get("city")
for _, mark in cityHorizon.landmarks do
	if mark.far then
		table.insert(looks, { model = mark.model, colors = KitColors[mark.model], transparent = {}, flat = {} })
		local a = math.rad((mark.turn or 0) - mark.deg)
		local c, si = math.cos(a), math.sin(a)
		local x, z = load(Shared.Logic.HorizonGen).at(mark.deg, mark.dist)
		table.insert(placedOut, {
			look = #looks,
			build = "Horizon",
			cf = { r4(x), r4(cityHorizon.groundY - mark.height * 0.04), r4(z), r4(c), 0, r4(si), 0, 1, 0, r4(-si), 0, r4(c) },
			scale = r4(mark.height / SIZES[mark.model].size[2]),
		})
	end
end
out.pieces = piecesOut

local lightsOut = {}
for _, l in lights do
	local holder = l.Parent
	if holder and holder.CFrame then
		table.insert(lightsOut, {
			p = vec(holder.CFrame.Position),
			color = hexOf(l.Color),
			range = l.Range,
			brightness = l.Brightness,
			spot = l.ClassName == "SpotLight" or nil,
			fx = holder.attributes.Fx,
			build = holder.attributes.Build,
		})
	end
end
out.lights = lightsOut

-- the terrain: the columns' heights and materials as World/TownTerrainWriter writes them (the drawn ground goes
-- through the columns' centres, Logic/KitSeat.drawn); outside the written square a coarse ring of the same function
local V = 4
local half = Town.city.size / 2 + 64
local count = 2 * half / V
local heights: { { number } } = {}
for i = 0, count + 1 do
	local row = table.create(count + 2)
	local x = -half + V * (i - 0.5)
	for k = 0, count + 1 do
		row[k] = TownTerrain.heightAt(x, -half + V * (k - 0.5))
	end
	heights[i] = row
end
local names: { string } = {}
local nameId: { [string]: number } = {}
local hs, ms = {}, {}
for i = 1, count do
	local x = -half + V * (i - 0.5)
	for k = 1, count do
		local h = heights[i][k]
		local gx = (heights[i + 1][k] - heights[i - 1][k]) / (2 * V)
		local gz = (heights[i][k + 1] - heights[i][k - 1]) / (2 * V)
		local mat = TownTerrain.materialAt(x, -half + V * (k - 0.5), h, math.sqrt(gx * gx + gz * gz))
		if not nameId[mat] then
			table.insert(names, mat)
			nameId[mat] = #names
		end
		table.insert(hs, math.floor(h * 100 + 0.5))
		table.insert(ms, nameId[mat] - 1)
	end
end
local farStep, farHalf = 32, 1600
local farN = 2 * farHalf / farStep + 1
local far = {}
for i = 0, farN - 1 do
	for k = 0, farN - 1 do
		table.insert(far, math.floor(TownTerrain.heightAt(-farHalf + i * farStep, -farHalf + k * farStep) * 100 + 0.5))
	end
end
out.terrain = {
	from = -half + V / 2,
	step = V,
	n = count,
	h = hs,
	m = ms,
	names = names,
	colors = MapLooks.terrainColorsOf("city"),
	water = TownTerrain.WATER_LEVEL,
	far = { from = -farHalf, step = farStep, n = farN, h = far },
}

local npcs = {}
for _, def in load(Shared.Data.Npcs).list do
	if def.map == "city" and def.body ~= "board" then
		local p = def.position
		table.insert(npcs, {
			id = def.id,
			p = { p.x, r4(p.floor or TownTerrain.heightAt(p.x, p.z)), p.z },
			facing = def.facing,
			body = def.colors.body,
			accent = def.colors.accent,
		})
	end
end
out.npcs = npcs

local map = Maps.get("city")
out.light =
	{ day = map.lighting, night = map.nightLighting, sun = MapLooks.sunAt(HOUR), nightness = DayCycle.nightness(HOUR) }
local without = {}
for _, row in lost do
	table.insert(without, row)
end
table.sort(without, function(a, b)
	return a.model < b.model
end)
out.missing = without
fs.writeFile(OUT, serde.encode("json", out, false))
print(`{#placedOut} models ({#looks} looks), {#piecesOut} pieces, {#lightsOut} lights, {#npcs} NPCs -> {OUT}`)
for _, row in without do
	print("no GLB:", row.model, row.slots, `first at {row.at[1]}, {row.at[2]}`)
end
