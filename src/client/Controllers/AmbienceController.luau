--!strict
-- Mood of the area the player stands in (S26, Data/Ambience): light and sound.
--   * light: the area's modulation (fog, tint, saturation, brightness, haze) blends from the previous one over
--     Ambience.BLEND seconds and goes to WorldController.SetModulation, which applies it on top of the map's light
--     and the day and night cycle (never replacing them),
--   * sound: the area's day or night loops (night from Logic/DayCycle on maps with the cycle), at most
--     Ambience.MAX_LOOPS of a mood at a time, crossfaded (Util/SoundFader: a fade waits for its file, a loop that comes
--     back goes on where it was); positional loops of the map (waterfall, fires, drums) as 3D sounds.
--     In a cave (2026-12-23, Logic/CaveAmbience) the rooms blend by the distance to their walls over the cave's own
--     bed, which never stops; a cave's walk-in passage on a region map fades into that bed before the portal.
--     All through the "VaelthornAmbientGroup" SoundGroup (the "Ambience" option). Entries without an id are skipped.
-- Open world (S1 prototype, Data/WorldLayout): on a walked way (WorldController.WayBlend) the moods of the way's two
-- maps blend by its weight, and so do their loops (each side's loops at its share of the volume); the positional loops
-- of every open map stay built (they fade with distance by themselves). Off: as before.
-- Admin /ambience <area|off> forces a mood (AdminClient "ambience").
-- S105: in the city the character's season (Logic/CitySeason, forced by /season through UI/CitySeasonState) picks the
-- mood: snow after the dragon, the first spring after the finale; summer = the city as before.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Ambience = require(ReplicatedStorage.Shared.Data.Ambience)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local AreaState = require(script.Parent.Parent.UI.AreaState)
local CaveAmbience = require(ReplicatedStorage.Shared.Logic.CaveAmbience)
local CaveTerrain = require(ReplicatedStorage.Shared.Logic.CaveTerrain)
local CitySeasonState = require(script.Parent.Parent.UI.CitySeasonState)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local DayCycle = require(ReplicatedStorage.Shared.Logic.DayCycle)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LightBlend = require(ReplicatedStorage.Shared.Logic.LightBlend)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local SoundFader = require(script.Parent.Parent.Util.SoundFader)
local SoundMix = require(ReplicatedStorage.Shared.Logic.SoundMix)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)

local AmbienceController = {
	Name = "AmbienceController",
	Deps = { "WorldController", "SettingsController" },
}

local WorldController: any
local SettingsController: any

local FADE = 1.6
local WALK_FADE = 0.4 -- loops follow the walk (a way's weight, a cave's rooms) in shorter steps
local KEEP = 45 -- seconds a silent loop is kept, paused
local WHITE = Color3.new(1, 1, 1)

type Mod = {
	fogScale: number,
	fogColor: Color3,
	fogMix: number,
	tint: Color3,
	tintMix: number,
	saturation: number,
	brightness: number,
	haze: number,
	density: number,
}

local function identity(): Mod
	return {
		fogScale = 1,
		fogColor = WHITE,
		fogMix = 0,
		tint = WHITE,
		tintMix = 0,
		saturation = 0,
		brightness = 1,
		haze = 0,
		density = 0,
	}
end

local function modOf(mood: Ambience.Mood?): Mod
	local m = identity()
	if mood then
		m.fogScale = mood.fogScale or 1
		m.fogColor = if mood.fogColor then Color3.fromHex(mood.fogColor) else WHITE
		m.fogMix = if mood.fogColor then mood.fogMix or 0.5 else 0
		m.tint = if mood.tint then Color3.fromHex(mood.tint) else WHITE
		m.tintMix = if mood.tint then mood.tintMix or 0.5 else 0
		m.saturation = mood.saturation or 0
		m.brightness = mood.brightness or 1
		m.haze = mood.haze or 0
		m.density = mood.density or 0
	end
	return m
end

local function lerpMod(a: Mod, b: Mod, t: number): Mod
	local function l(x: number, y: number): number
		return x + (y - x) * t
	end
	return {
		fogScale = l(a.fogScale, b.fogScale),
		-- a colour with no weight takes the other side's colour, so the blend never passes through white
		fogColor = (if a.fogMix <= 0 then b.fogColor else a.fogColor):Lerp(
			if b.fogMix <= 0 then a.fogColor else b.fogColor,
			t
		),
		fogMix = l(a.fogMix, b.fogMix),
		tint = (if a.tintMix <= 0 then b.tint else a.tint):Lerp(if b.tintMix <= 0 then a.tint else b.tint, t),
		tintMix = l(a.tintMix, b.tintMix),
		saturation = l(a.saturation, b.saturation),
		brightness = l(a.brightness, b.brightness),
		haze = l(a.haze, b.haze),
		density = l(a.density, b.density),
	}
end

local function close(a: Mod, b: Mod): boolean
	return math.abs(a.fogScale - b.fogScale) < 0.002
		and math.abs(a.fogMix - b.fogMix) < 0.002
		and math.abs(a.tintMix - b.tintMix) < 0.002
		and math.abs(a.saturation - b.saturation) < 0.002
		and math.abs(a.brightness - b.brightness) < 0.002
		and math.abs(a.haze - b.haze) < 0.005
		and math.abs(a.density - b.density) < 0.002
end

local current: Mod = identity()
local settled = true -- current equals the target and was handed to WorldController
local forced: string? = nil -- area id, "off", or nil (follow the player)
local group: SoundGroup

-- Loops ----------------------------------------------------------------------------------------------------------

local loops: { [string]: SoundFader.Fader } = {} -- by sound id

local function loopOf(id: string): SoundFader.Fader
	local existing = loops[id]
	if existing then
		return existing
	end
	local sound = Instance.new("Sound")
	sound.Name = "Ambience"
	sound.SoundId = id
	sound.SoundGroup = group
	sound.Parent = SoundService
	local made = SoundFader.new(sound, true)
	loops[id] = made
	return made
end

-- The loops of a mood by day or night, as a scene of Logic/SoundMix.
local function scene(mood: Ambience.Mood?, night: boolean, weight: number): SoundMix.Scene
	local parts: { SoundMix.Part } = {}
	if mood and weight > 0 then
		local entries: { Ambience.Sound } = if night then mood.sounds.night else mood.sounds.day
		for _, entry in entries do
			if entry.id ~= "" and #parts < Ambience.MAX_LOOPS then
				table.insert(parts, { id = entry.id, volume = entry.volume })
			end
		end
	end
	return { weight = weight, parts = parts }
end

local function setLoops(wanted: { [string]: number }, fade: number)
	for id, loop in loops do
		if not wanted[id] then
			SoundFader.to(loop, 0, fade)
		end
	end
	for id, volume in wanted do
		SoundFader.to(loopOf(id), volume, fade)
	end
end

-- Positional loops of the current map.
type PointLoop = { id: string, fader: SoundFader.Fader, night: boolean?, volume: number, spot: CaveAmbience.Spot? }
local pointMap: string? = nil
local pointFolder: Folder? = nil
local pointSounds: { PointLoop } = {}

local function buildPoint(folder: Folder, map: any, spot: CaveAmbience.Spot, inCave: boolean)
	local holder = Instance.new("Part")
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.one
	-- S48: over the floor of a cave on the engine (or the point's own y)
	local floor = MapTerrain.height(map.id, spot.x, spot.z) or 0
	holder.Position = Vector3.new(map.offset.x + spot.x, map.offset.y + (spot.y or floor + 6), map.offset.z + spot.z)
	holder.Parent = folder
	local sound = Instance.new("Sound")
	sound.SoundId = spot.sound.id
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = spot.near
	sound.RollOffMaxDistance = spot.far
	sound.SoundGroup = group
	sound.Parent = holder
	table.insert(pointSounds, {
		id = spot.sound.id,
		fader = SoundFader.new(sound, true),
		night = spot.night,
		volume = spot.sound.volume,
		spot = if inCave then spot else nil,
	})
end

local function buildMapPoints(folder: Folder, mapId: string)
	local map = Maps.get(mapId)
	if not map then
		return
	end
	if CaveTerrain.has(mapId) then
		for _, spot in CaveAmbience.spots(mapId) do
			buildPoint(folder, map, spot, true)
		end
		return
	end
	local list: { Ambience.Point } = Ambience.points[mapId] or {}
	for _, p in list do
		if p.sound.id ~= "" then
			buildPoint(folder, map, {
				x = p.x,
				z = p.z,
				y = p.y,
				near = p.radius * 0.25,
				far = p.radius,
				sound = p.sound,
				night = p.night,
			}, false)
		end
	end
end

local function buildPoints(mapId: string?)
	-- open world: one set for every open map, kept while walking between them
	local key = if mapId and WorldLayout.isOpen(mapId) then "open" else mapId
	if pointMap == key then
		return
	end
	pointMap = key
	if pointFolder then
		pointFolder:Destroy()
		pointFolder = nil
	end
	table.clear(pointSounds)
	if not mapId or (key ~= "open" and (not Maps.get(mapId) or not Ambience.points[mapId])) then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_AmbiencePoints"
	folder.Parent = Workspace
	pointFolder = folder
	if key == "open" then
		for _, open in WorldLayout.PROTO_OPEN do
			buildMapPoints(folder, open)
		end
	else
		buildMapPoints(folder, mapId)
	end
end

-- The volume of every positional loop: its own by day or night, in a cave by the room it stands in.
-- `flat`: the volumes of the loops without a place (a beat among them silences its spot, Ambience.BEATS).
local function setPoints(night: boolean, weights: { [number]: number }?, flat: { [string]: number }, fade: number)
	for _, p in pointSounds do
		local on = p.night == nil or p.night == night
		local share = if p.spot and weights then CaveAmbience.gate(p.spot, weights) else 1
		if not p.spot and Ambience.BEATS[p.id] then
			share = 1 - math.min(1, (flat[p.id] or 0) / p.volume)
		end
		SoundFader.to(p.fader, if on then p.volume * share else 0, fade)
	end
end

-- Every frame: the running fades; loops silent for KEEP seconds go.
local function stepSounds(dt: number)
	local now = os.clock()
	for id, loop in loops do
		SoundFader.step(loop, dt)
		if loop.silentAt and now - loop.silentAt > KEEP then
			loop.sound:Destroy()
			loops[id] = nil
		end
	end
	for _, p in pointSounds do
		SoundFader.step(p.fader, dt)
	end
end

-- Tick -----------------------------------------------------------------------------------------------------------

local lastMap: string? = nil -- the map heard last (a new one crosses over in FADE)
local lastArea = ""

local function rootPart(): BasePart?
	local character = game:GetService("Players").LocalPlayer.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function isNight(): boolean
	if not WorldController.HasDayNight() then
		return false
	end
	local clock = WorldController.TimeOfDay()
	return DayCycle.isNight(clock)
end

-- Open world: the mood of one side of a way (the area the player stands in counts on the map they are on).
local function sideMood(side: string, map: string, areaId: string?): Ambience.Mood?
	if side == "city" and not forced then
		local season = CitySeasonState.current()
		local own = Ambience.cityMood(season)
		if own then
			return own
		end
	end
	return Ambience.moodOf(side, if side == map then areaId else nil)
end

local function step(dt: number)
	local mapId = State.Get({ "character", "location", "map" })
	local playing = State.Get({ "session", "phase" }) == "playing"
	local map = if type(mapId) == "string" and playing then mapId else nil
	buildPoints(map)
	local areaId: string? = nil
	if forced and forced ~= "off" then
		areaId = forced
	elseif not forced then
		local area = Fusion.peek(AreaState.Current)
		areaId = if area then area.id else nil
		-- 2026-12-25: a place its larger neighbour took in keeps its own mood (Data/Areas/Absorbed)
		local root, def = rootPart(), if map then Maps.get(map) else nil
		if areaId and map and root and def then
			local seat = Areas.seatAt(map, root.Position.X - def.offset.x, root.Position.Z - def.offset.z)
			areaId = seat or areaId
		end
	end
	local mood = if map and forced ~= "off" then Ambience.moodOf(map, areaId) else nil
	local season = if map == "city" and not forced then CitySeasonState.current() else nil
	if season then
		mood = Ambience.cityMood(season)
	end
	-- S48: caves on the engine: the mood of the room under the player (tunnels: the map's), "/ambience <cave>:<room>"
	local roomIndex: number? = nil
	local weights: { [number]: number }? = nil -- how much of each room is heard here (Logic/CaveAmbience)
	if map and CaveTerrain.has(map) and forced ~= "off" then
		local forcedRoom = if forced then tonumber(string.match(forced, ":(%d+)$")) else nil
		if forcedRoom then
			roomIndex = forcedRoom
			weights = { [forcedRoom] = 1 }
		else
			local root = rootPart()
			local def = Maps.get(map)
			if root and def then
				local x, z = root.Position.X - def.offset.x, root.Position.Z - def.offset.z
				roomIndex = CaveTerrain.roomAt(map, x, z)
				weights = CaveAmbience.weights(map, x, z)
			end
		end
		mood = Ambience.roomMood(map, roomIndex) or Ambience.moodOf(map, nil)
	end
	-- open world: on a walked way both maps' moods, by the way's weight (WorldController.WayBlend)
	local way = if map and forced ~= "off" then WorldController.WayBlend() else nil
	local fromMood: Ambience.Mood?, toMood: Ambience.Mood? = nil, nil
	-- S5: in a tunnel way the cave's mood by the depth in the rock (WorldController.WayBlend dark, look)
	local caveMood: Ambience.Mood? = nil
	local target: Mod
	if way then
		fromMood = sideMood(way.from, map :: string, areaId)
		toMood = sideMood(way.to, map :: string, areaId)
		target = lerpMod(modOf(fromMood), modOf(toMood), way.weight)
		if way.look and way.dark > 0 then
			caveMood = Ambience.moodOf(way.look, nil)
			target = lerpMod(target, modOf(caveMood), way.dark)
		end
	else
		target = modOf(mood)
	end
	local moody = mood ~= nil or fromMood ~= nil or toMood ~= nil or caveMood ~= nil
	-- light: approach the target (about 95 % after Ambience.BLEND seconds; on a way it follows the walk closely)
	if not close(current, target) then
		settled = false
		local rate = if way then 1 - math.exp(-dt * 8) else 1 - math.exp(-dt * 3 / Ambience.BLEND)
		current = lerpMod(current, target, rate)
		WorldController.SetModulation(current)
	elseif not settled then
		-- arrived: snap to the target once (no modulation at all outside every mood)
		settled = true
		current = target
		WorldController.SetModulation(if moody then current else nil)
	end
	-- sound: the scenes heard here and their weights (Logic/SoundMix); a new area, hour or map crosses over in FADE,
	-- a walk along a way or between a cave's rooms is followed step by step
	local night = isNight()
	local scenes: { SoundMix.Scene }
	if way then
		local w, d = way.weight, if caveMood then way.dark else 0
		scenes = {
			scene(fromMood, LightBlend.isNight(way.from, way.cycle), (1 - w) * (1 - d)),
			scene(toMood, LightBlend.isNight(way.to, way.cycle), w * (1 - d)),
			scene(caveMood, false, d),
		}
	elseif map and weights then
		scenes = CaveAmbience.scenes(map, weights)
	else
		local depth, cave = 0, nil :: string?
		if map and not forced then
			depth, cave = AmbienceController.Entrance(map)
		end
		scenes =
			{ scene(mood, night, 1 - depth), scene(if cave then Ambience.moodOf(cave, nil) else nil, false, depth) }
	end
	local area = `{map or ""}|{areaId or ""}|{night}|{forced or ""}|{season or ""}`
	local fade = if area == lastArea then WALK_FADE else FADE
	lastArea = area
	if map ~= lastMap then
		lastMap = map
		if map and CaveTerrain.has(map) then
			-- every room's loops are loaded on the way in, not at its door
			for _, id in CaveAmbience.ids(map) do
				loopOf(id)
			end
		end
	end
	local flat = SoundMix.blend(scenes)
	setLoops(flat, fade)
	setPoints(night, weights, flat, fade)
end

-- Whether a loop without a place is heard now (BossGateController's heartbeat gives way to the cave's own).
function AmbienceController.Playing(id: string): boolean
	local loop = loops[id]
	return loop ~= nil and loop.target > 0
end

-- How deep our character is in a cave's walk-in passage on a region map (0..1) and the cave it leads to
-- (MusicController crosses over to the cave's track by it).
function AmbienceController.Entrance(mapId: string): (number, string?)
	local def = Maps.get(mapId)
	local root = rootPart()
	if not def or not root then
		return 0, nil
	end
	local at = root.Position
	return CaveAmbience.entrance(mapId, at.X - def.offset.x, at.Y - def.offset.y, at.Z - def.offset.z)
end

function AmbienceController.Init(registry)
	WorldController = registry.Get("WorldController")
	SettingsController = registry.Get("SettingsController")
end

function AmbienceController.Start()
	group = SettingsController.AmbientGroup()
	Net.On("AdminClient", function(action: any, arg: any)
		if action == "ambience" then
			forced = if arg == "auto" then nil elseif type(arg) == "string" then arg else nil
		end
	end)
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt: number)
		stepSounds(dt)
		accumulator += dt
		if accumulator < 0.1 then
			return
		end
		local elapsed = accumulator
		accumulator = 0
		local probe = FrameProbe.start()
		local ok, err = pcall(function()
			step(elapsed)
		end)
		if not ok then
			warn(`[AmbienceController] {err}`)
		end
		FrameProbe.stop("Ambience.step", probe)
	end)
end

return AmbienceController
