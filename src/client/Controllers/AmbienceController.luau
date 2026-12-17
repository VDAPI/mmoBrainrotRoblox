--!strict
-- Mood of the area the player stands in (S26, Data/Ambience): light and sound.
--   * light: the area's modulation (fog, tint, saturation, brightness, haze) blends from the previous one over
--     Ambience.BLEND seconds and goes to WorldController.SetModulation, which applies it on top of the map's light
--     and the day and night cycle (never replacing them),
--   * sound: the area's day or night loops (night from Logic/DayCycle on maps with the cycle), at most
--     Ambience.MAX_LOOPS at a time, crossfaded; positional loops of the map (waterfall, fires, drums) as 3D sounds.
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
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Ambience = require(ReplicatedStorage.Shared.Data.Ambience)
local AreaState = require(script.Parent.Parent.UI.AreaState)
local CaveTerrain = require(ReplicatedStorage.Shared.Logic.CaveTerrain)
local CitySeasonState = require(script.Parent.Parent.UI.CitySeasonState)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local DayCycle = require(ReplicatedStorage.Shared.Logic.DayCycle)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LightBlend = require(ReplicatedStorage.Shared.Logic.LightBlend)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)

local AmbienceController = {
	Name = "AmbienceController",
	Deps = { "WorldController", "SettingsController" },
}

local WorldController: any
local SettingsController: any

local FADE = 1.6
local WAY_FADE = 0.6 -- loops follow a way's weight in shorter steps
local WAY_STEPS = 20 -- the weight is heard in 1/20 steps (a new loop set per step)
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

type Loop = { sound: Sound, entry: Ambience.Sound, wanted: boolean }
local loops: { [string]: Loop } = {} -- by sound id

-- A loop to play and its volume (the entry's own, or its share on a way).
type Want = { entry: Ambience.Sound, volume: number }

local function wants(entries: { Ambience.Sound }, scale: number, into: { [string]: Want })
	local n = 0
	local seen: { [string]: boolean } = {}
	for _, entry in entries do
		if entry.id ~= "" and not seen[entry.id] and n < Ambience.MAX_LOOPS then
			seen[entry.id] = true
			n += 1
			local have = into[entry.id]
			if have then
				have.volume = math.max(have.volume, entry.volume * scale)
			else
				into[entry.id] = { entry = entry, volume = entry.volume * scale }
			end
		end
	end
end

local function setLoops(wanted: { [string]: Want }, fade: number)
	for id, loop in loops do
		if not wanted[id] and loop.wanted then
			loop.wanted = false
			local tween = TweenService:Create(loop.sound, TweenInfo.new(fade), { Volume = 0 })
			tween.Completed:Connect(function()
				if not loop.wanted then
					loop.sound:Destroy()
					if loops[id] == loop then
						loops[id] = nil
					end
				end
			end)
			tween:Play()
		end
	end
	for id, want in wanted do
		local entry = want.entry
		local loop = loops[id]
		if not loop then
			local sound = Instance.new("Sound")
			sound.Name = "Ambience"
			sound.SoundId = id
			sound.Looped = true
			sound.Volume = 0
			sound.SoundGroup = group
			sound.Parent = SoundService
			sound:Play()
			loop = { sound = sound, entry = entry, wanted = true }
			loops[id] = loop
		end
		assert(loop, "loop")
		loop.wanted = true
		TweenService:Create(loop.sound, TweenInfo.new(fade), { Volume = want.volume }):Play()
	end
end

-- Positional loops of the current map.
local pointMap: string? = nil
local pointFolder: Folder? = nil
local pointSounds: { { sound: Sound, night: boolean?, volume: number } } = {}

local function buildMapPoints(folder: Folder, mapId: string)
	local map = Maps.get(mapId)
	local list = Ambience.points[mapId]
	if not map or not list then
		return
	end
	for _, p in list do
		if p.sound.id ~= "" then
			local holder = Instance.new("Part")
			holder.Anchored = true
			holder.CanCollide = false
			holder.CanQuery = false
			holder.CanTouch = false
			holder.Transparency = 1
			holder.Size = Vector3.one
			-- S48: over the floor of a cave on the engine (or the point's own y)
			local floor = MapTerrain.height(map.id, p.x, p.z) or 0
			holder.Position = Vector3.new(map.offset.x + p.x, map.offset.y + (p.y or floor + 6), map.offset.z + p.z)
			holder.Parent = folder
			local sound = Instance.new("Sound")
			sound.SoundId = p.sound.id
			sound.Looped = true
			sound.Volume = p.sound.volume
			sound.RollOffMode = Enum.RollOffMode.InverseTapered
			sound.RollOffMinDistance = p.radius * 0.25
			sound.RollOffMaxDistance = p.radius
			sound.SoundGroup = group
			sound.Parent = holder
			sound:Play()
			table.insert(pointSounds, { sound = sound, night = p.night, volume = p.sound.volume })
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

-- Tick -----------------------------------------------------------------------------------------------------------

local lastKey = ""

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
	end
	local mood = if map and forced ~= "off" then Ambience.moodOf(map, areaId) else nil
	local season = if map == "city" and not forced then CitySeasonState.current() else nil
	if season then
		mood = Ambience.cityMood(season)
	end
	-- S48: caves on the engine: the mood of the room under the player (tunnels: the map's), "/ambience <cave>:<room>"
	local roomIndex: number? = nil
	if map and CaveTerrain.has(map) and forced ~= "off" then
		local forcedRoom = if forced then tonumber(string.match(forced, ":(%d+)$")) else nil
		if forcedRoom then
			roomIndex = forcedRoom
		else
			local root = rootPart()
			local def = Maps.get(map)
			if root and def then
				roomIndex = CaveTerrain.roomAt(map, root.Position.X - def.offset.x, root.Position.Z - def.offset.z)
			end
		end
		mood = Ambience.roomMood(map, roomIndex) or Ambience.moodOf(map, nil)
	end
	-- open world: on a walked way both maps' moods, by the way's weight (WorldController.WayBlend)
	local way = if WorldLayout.proto and map and forced ~= "off" then WorldController.WayBlend() else nil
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
	-- sound: change the set when the area or day/night changes (on a way also per step of its weight)
	local night = isNight()
	local key = `{map or ""}|{areaId or ""}|{roomIndex or ""}|{night}|{forced or ""}|{season or ""}`
	if way then
		local cycle = way.cycle
		local nightFrom = LightBlend.isNight(way.from, cycle)
		local nightTo = LightBlend.isNight(way.to, cycle)
		local step = math.floor(way.weight * WAY_STEPS + 0.5)
		local darkStep = if caveMood then math.floor(way.dark * WAY_STEPS + 0.5) else 0
		local wayKey =
			`way|{way.id}|{step}|{darkStep}|{nightFrom}|{nightTo}|{areaId or ""}|{forced or ""}|{season or ""}`
		if wayKey ~= lastKey then
			lastKey = wayKey
			local w = step / WAY_STEPS
			local d = darkStep / WAY_STEPS
			local wanted: { [string]: Want } = {}
			if fromMood and w < 1 and d < 1 then
				wants(if nightFrom then fromMood.sounds.night else fromMood.sounds.day, (1 - w) * (1 - d), wanted)
			end
			if toMood and w > 0 and d < 1 then
				wants(if nightTo then toMood.sounds.night else toMood.sounds.day, w * (1 - d), wanted)
			end
			if caveMood and d > 0 then
				wants(caveMood.sounds.day, d, wanted)
			end
			setLoops(wanted, WAY_FADE)
			for _, p in pointSounds do
				local on = p.night == nil or p.night == night
				TweenService:Create(p.sound, TweenInfo.new(FADE), { Volume = if on then p.volume else 0 }):Play()
			end
		end
	elseif key ~= lastKey then
		lastKey = key
		local wanted: { [string]: Want } = {}
		if mood then
			wants(if night then mood.sounds.night else mood.sounds.day, 1, wanted)
		end
		setLoops(wanted, FADE)
		for _, p in pointSounds do
			local on = p.night == nil or p.night == night
			TweenService:Create(p.sound, TweenInfo.new(FADE), { Volume = if on then p.volume else 0 }):Play()
		end
	end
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
			lastKey = ""
		end
	end)
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt: number)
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
