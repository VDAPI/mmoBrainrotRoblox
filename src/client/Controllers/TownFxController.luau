--!strict
-- Life of the starting city on the client (S21, docs/miasto/MIASTO.md §5 "Tagi części"). Works on every part
-- with the CollectionService tag "TownFx" (BlueprintBuild), from the server shell or the client detail, by its
-- "Fx" attribute and its Build name ("Build" attribute):
--   * flag: slow swing (±6°) around the top edge, phase from the position, within 150 studs;
--   * wheel + wheelAxle, sail + sailAxle: turning around the local X axis of the axle of the same Build
--     (the mill wheel ~20°/s, the windmill sails ~25°/s; the sails are split between shell and fine models);
--   * smoke: a slow grey smoke emitter on chimney tops (R05: tinted by FxColor); fire: flames, and flickering of the
--     fire lights;
--   * water: the fountain's small jets and a gentle shimmer;
--   * waterfall (S26): streaks of falling water down the sheet and a shimmer (W30: curved beams of falling water with
--     scrolling streaks in front of the sheet); foam: mist rising from the pool and
--     splashes; candle: nothing extra (its light flickers with the "fire" lights), S45: a tiny flame when coloured;
--   * S45: the part attribute FxColor (Color3) colours the flames of "fire" and "candle" and the night glow of
--     "lamp" (violet ritual fire, cold blue flames and lanterns, green witch light); bubbles: bubbles rising and
--     popping on rot pools and cauldrons (in the FxColor);
--   * S46 (Ashen Wastes): lava (the Neon plates pulse between dark and bright orange, a rare bubble bursts in
--     sparks), lavaCrust (dark floes drifting with the flow), lavafall (falling drops, sparks), ember (flickering
--     coal, rare sparks), vent (heat shimmer, sparks and smoke: fumaroles, the crater), forge (flicker and bursts of
--     sparks), glow (slow "breathing" brightness of the part and of its lights: the Colossus' eyes, runes, the
--     pyramid's entrance); lava lights are switched by Controllers/RegionLightController;
--   * S51 (Frost Peaks): heart (the crystals of the Heart of the Glacier beat with one shared two-stroke pulse every
--     2.4 s: the part's colour and its lights);
--   * window / lamp: at night (Logic/DayCycle) ~60% of the windows glow warm (chosen by position) and lamps turn
--     to Neon with their PointLights on; by day both go back to their own colour and material and lamp lights
--     are off. Switching runs over several frames.
-- Parts are anchored: all motion is a local CFrame from the remembered base, nothing is replicated.
-- W29: lamp lights go through Util/LightBudget (the nearest few on, RegionLightController); flags, flickering lights
-- and water shimmer move only within the graphics level's `fxRadius` of the camera.
-- Night perf pass (open world: every region's Fx parts stream in at once): the per-frame loops run over short lists
-- of what lies within its radius + NEAR_PAD of the camera, rebuilt every NEAR_EVERY seconds, not over every tagged
-- part; the radius checks inside stay as they were.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BlueprintBuild = require(ReplicatedStorage.Shared.Util.BlueprintBuild)
local Config = require(ReplicatedStorage.Shared.Config)
local DayCycle = require(ReplicatedStorage.Shared.Logic.DayCycle)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)
local LightBudget = require(script.Parent.Parent.Util.LightBudget)
local MapLooks = require(ReplicatedStorage.Shared.Data.MapLooks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.UI.State)
local Textures = require(script.Parent.Parent.Vfx.Textures)

local TownFxController = {
	Name = "TownFxController",
	Deps = { "WorldController" },
}

local WorldController: any

local FLAG_RADIUS = 150
local FLAG_SWING = math.rad(6)
local SPIN_RADIUS = 400
local SPIN_SPEED = { wheel = math.rad(20), sail = math.rad(25) }
local NIGHT_PER_FRAME = 150
local WINDOW_GLOW = Color3.fromHex(MapLooks.windows.color) -- W12: a warm amber, not the yellow neon
local LAMP_DAY = Color3.fromHex("#5A4E3A")

type Original = { color: Color3, material: Enum.Material }

local flags: { [BasePart]: { base: CFrame, phase: number } } = {}
-- Rotating groups by Build name and kind ("wheel" / "sail"): axle base frame and member offsets from it.
-- `speed`: radians a second when the axle names its own (attribute SpinSpeed, degrees: World/WorldModelWriter)
type Spinner = {
	axle: BasePart?,
	axleBase: CFrame?,
	speed: number?,
	members: { [BasePart]: { base: CFrame, offset: CFrame? } },
}
local spinners: { [string]: Spinner } = {}
local flickers: { [PointLight]: { base: number, phase: number } } = {}
local shimmers: { [BasePart]: number } = {}
local PANE_DAY = Color3.fromHex(MapLooks.windows.day)
local nightParts: { [BasePart]: string } = {} -- window / lamp parts
local lampLights: { [BasePart]: boolean } = {} -- "Light" holders with Fx = lamp
local originals: { [BasePart]: Original } = {}
local nightApplied: { [Instance]: boolean } = {}
local nightQueue: { Instance } = {}
local isNight = false
-- S46: pulsing lava, drifting crust, breathing glows, the forges' bursts of sparks
local LAVA_RADIUS = 260
local LAVA_DARK = Color3.fromHex("#FF5A1A")
local LAVA_BRIGHT = Color3.fromHex("#FFB040")
local pulses: { [BasePart]: number } = {}
local crusts: { [BasePart]: { base: CFrame, phase: number } } = {}
local breathers: { [BasePart]: { color: Color3, phase: number } } = {}
local breathLights: { [PointLight]: { base: number, phase: number } } = {}
local hearts: { [BasePart]: { color: Color3, depth: number } } = {} -- S51; `depth` = how dark between the beats
local heartLights: { [PointLight]: number } = {}
local HEART_PERIOD = 2.4
-- jaskinie R04: "heartSoft" for large glowing walls, where the full beat would flash the whole hall
local HEART_DEPTH, HEART_SOFT = 0.5, 0.18
local forges: { [ParticleEmitter]: number } = {}
local slowClock = 0

-- Night perf pass: the parts each per-frame loop looks at (within its radius + NEAR_PAD of the camera).
local NEAR_EVERY = 0.25
local NEAR_PAD = 64 -- studs the camera may move between two rebuilds (a gallop covers ~10)
local nearClock = -math.huge
local near: { [string]: { any } } = {
	flags = {},
	flickers = {},
	shimmers = {},
	hearts = {},
	pulses = {},
	crusts = {},
	breathers = {},
	spinners = {},
}
local nearReach = 0 -- the graphics level's fxRadius at the last rebuild

local function emitter(parent: Instance, props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	for key, value in props do
		(e :: any)[key] = value
	end
	e.Parent = parent
	return e
end

-- S45: the colour a part asks for (attribute FxColor), or nil.
local function fxColor(part: BasePart): Color3?
	local c = part:GetAttribute("FxColor")
	return if typeof(c) == "Color3" then c else nil
end

local function addSmoke(part: BasePart)
	if part:FindFirstChild("TownSmoke") then
		return
	end
	local tint = fxColor(part)
	local e = emitter(part, {
		Name = "TownSmoke",
		-- R05: the FxColor tints it (the witch's hut: a greenish smoke)
		Color = if tint
			then ColorSequence.new(tint:Lerp(Color3.new(0, 0, 0), 0.25), tint)
			else ColorSequence.new(Color3.fromHex("#8A8A8A"), Color3.fromHex("#BDBDBD")),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.55),
			NumberSequenceKeypoint.new(0.6, 0.75),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new(1, 4),
		Lifetime = NumberRange.new(6, 9),
		Rate = 1.5,
		Speed = NumberRange.new(1.5, 2.5),
		SpreadAngle = Vector2.new(12, 12),
		Acceleration = Vector3.new(0.6, 0.15, 0.3), -- light wind
		RotSpeed = NumberRange.new(-15, 15),
		Rotation = NumberRange.new(0, 360),
		LightInfluence = 1,
		EmissionDirection = Enum.NormalId.Top,
	})
	e.Enabled = true
end

-- Flame colours: the warm default, or a lighter core fading into the FxColor.
local function flameColors(part: BasePart): ColorSequence
	local c = fxColor(part)
	if c then
		return ColorSequence.new(c:Lerp(Color3.new(1, 1, 1), 0.45), c)
	end
	return ColorSequence.new(Color3.fromHex("#FFD27A"), Color3.fromHex("#FF5A1A"))
end

local function addFire(part: BasePart)
	if part:FindFirstChild("TownFire") then
		return
	end
	emitter(part, {
		Name = "TownFire",
		Color = flameColors(part),
		Transparency = NumberSequence.new(0.2, 1),
		Size = NumberSequence.new(0.9, 0.1),
		Lifetime = NumberRange.new(0.4, 0.8),
		Rate = 14,
		Speed = NumberRange.new(2, 4),
		SpreadAngle = Vector2.new(10, 10),
		LightEmission = 1,
		LightInfluence = 0,
		EmissionDirection = Enum.NormalId.Top,
	})
end

-- S45: a tiny flame over a coloured candle.
local function addCandle(part: BasePart)
	if part:FindFirstChild("TownCandle") or not fxColor(part) then
		return
	end
	emitter(part, {
		Name = "TownCandle",
		Color = flameColors(part),
		Transparency = NumberSequence.new(0.1, 1),
		Size = NumberSequence.new(0.25, 0.05),
		Lifetime = NumberRange.new(0.3, 0.5),
		Rate = 8,
		Speed = NumberRange.new(0.8, 1.4),
		SpreadAngle = Vector2.new(5, 5),
		LightEmission = 1,
		LightInfluence = 0,
		EmissionDirection = Enum.NormalId.Top,
	})
end

-- S45: bubbles rising from a rot pool or a cauldron and popping at the surface.
local function addBubbles(part: BasePart)
	if part:FindFirstChild("TownBubbles") then
		return
	end
	local c = fxColor(part) or Color3.fromHex("#8A9A5A")
	emitter(part, {
		Name = "TownBubbles",
		Color = ColorSequence.new(c:Lerp(Color3.new(1, 1, 1), 0.3), c),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.2),
			NumberSequenceKeypoint.new(0.8, 0.35),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.2),
			NumberSequenceKeypoint.new(0.85, 0.6),
			NumberSequenceKeypoint.new(1, 0.9),
		}),
		Lifetime = NumberRange.new(0.6, 1.2),
		Rate = 3,
		Speed = NumberRange.new(0.6, 1.2),
		SpreadAngle = Vector2.new(60, 60),
		LightInfluence = 0.6,
		EmissionDirection = Enum.NormalId.Top,
	})
end

local function addWater(part: BasePart)
	shimmers[part] = part.Transparency
	if part:FindFirstChild("TownWater") then
		return -- streamed in again
	end
	emitter(part, {
		Name = "TownWater",
		Color = ColorSequence.new(Color3.fromHex("#CFE8FF")),
		Transparency = NumberSequence.new(0.3, 1),
		Size = NumberSequence.new(0.35, 0.15),
		Lifetime = NumberRange.new(0.6, 1),
		Rate = 22,
		Speed = NumberRange.new(5, 7),
		SpreadAngle = Vector2.new(8, 8),
		Acceleration = Vector3.new(0, -24, 0),
		LightInfluence = 1,
		EmissionDirection = Enum.NormalId.Top,
	})
end

-- W30 (owner: "no falling water" at Bear Ravine): on the sheet tagged "waterfall" the water itself falls: one wide
-- body beam and a few streak beams from the top edge of the sheet to its bottom edge, camera-facing (a sheet seen from
-- any side), curved out over the lip like a pouring jet when the sheet leans (the generator leans it from the edge to
-- the pool), the streak texture (Data/VfxTextures trailStreak) tiling down the beam and scrolling at the speed of
-- falling water. Fewer streaks on a lower graphics level; without the texture the body beam and the drops stay.
local FALL_STREAKS = 5 -- on high (Config.Graphics.levels[*].particles scales it, at least 2)
local FALL_SPEED = 1.6 -- texture lengths per second (positive: from the top attachment to the bottom one)
local FALL_TILE = 5 -- studs per streak tile
local FALL_COLOR = Color3.fromHex("#DCEEF8")

local function fallBeam(part: BasePart, a0: Attachment, a1: Attachment, out: number, name: string): Beam
	local beam = Instance.new("Beam")
	beam.Name = name
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.FaceCamera = true
	beam.Segments = 12
	beam.CurveSize0 = out
	beam.CurveSize1 = out * 1.6
	beam.Color = ColorSequence.new(FALL_COLOR)
	beam.LightEmission = 0.15
	beam.LightInfluence = 0.85
	beam.Parent = part
	return beam
end

local function addFallBeams(part: BasePart)
	if part:FindFirstChild("TownFallTop") then
		return
	end
	local cf = part.CFrame
	local size = part.Size
	-- down the sheet (local -Y), and how far the jet bows out horizontally over the lip
	local down = -cf.UpVector
	local flat = Vector3.new(down.X, 0, down.Z)
	local lean = flat.Magnitude
	local out = if lean > 0.1 then math.min(size.Y * 0.12, 3) else 0
	local outward = if lean > 0.1 then flat.Unit else -cf.LookVector
	local function attachment(name: string, y: number, axis: Vector3, x: number): Attachment
		local a = Instance.new("Attachment")
		a.Name = name
		local localAxis = cf:VectorToObjectSpace(axis)
		local secondary = if math.abs(localAxis.X) > 0.9 then Vector3.yAxis else Vector3.xAxis
		local side = localAxis:Cross(secondary).Unit
		a.CFrame = CFrame.fromMatrix(Vector3.new(x, y, -size.Z / 2 - 0.05), localAxis, side:Cross(localAxis).Unit)
		a.Parent = part
		return a
	end
	-- the body: one wide beam over the whole sheet
	local top = attachment("TownFallTop", size.Y / 2, outward, 0)
	local bottom = attachment("TownFallBottom", -size.Y / 2, Vector3.new(0, -1, 0), 0)
	local body = fallBeam(part, top, bottom, out, "TownFallBody")
	body.Width0 = size.X * 0.95
	body.Width1 = size.X * 1.15
	body.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.55),
		NumberSequenceKeypoint.new(0.6, 0.45),
		NumberSequenceKeypoint.new(1, 0.7),
	})
	-- the streaks across the width, each at its own pace
	local textured = Textures.id("trailStreak")
	if not textured then
		return
	end
	local quality = GraphicsLevel.get(State.Get({ "account", "settings", "quality" }))
	local n = math.max(2, math.floor(FALL_STREAKS * quality.particles + 0.5))
	for i = 1, n do
		local x = (-0.5 + (i - 0.5) / n) * size.X * 0.85
		local a0 = attachment(`TownFallTop{i}`, size.Y / 2, outward, x)
		local a1 = attachment(`TownFallBottom{i}`, -size.Y / 2, Vector3.new(0, -1, 0), x)
		local streak = fallBeam(part, a0, a1, out, `TownFallStreak{i}`)
		Textures.beam(streak, "trailStreak", { speed = FALL_SPEED * (0.85 + 0.3 * ((i * 7) % 5) / 4) })
		streak.TextureMode = Enum.TextureMode.Wrap
		streak.TextureLength = FALL_TILE + (i % 3)
		streak.LightEmission = 0.35
		streak.LightInfluence = 0.7
		streak.Width0 = size.X / n * 1.3
		streak.Width1 = size.X / n * 1.6
		streak.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.5),
			NumberSequenceKeypoint.new(0.15, 0.2),
			NumberSequenceKeypoint.new(0.85, 0.25),
			NumberSequenceKeypoint.new(1, 0.8),
		})
	end
end

local function addWaterfall(part: BasePart)
	shimmers[part] = part.Transparency
	if part:FindFirstChild("TownFall") then
		return -- streamed in again
	end
	addFallBeams(part)
	-- drops spraying off the falling water
	emitter(part, {
		Name = "TownFall",
		Color = ColorSequence.new(Color3.fromHex("#E8F4FA"), Color3.fromHex("#B8D8EA")),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.45),
			NumberSequenceKeypoint.new(0.7, 0.6),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new(0.8, 1.8),
		Lifetime = NumberRange.new(0.5, 0.9),
		Rate = 40,
		Speed = NumberRange.new(4, 7),
		SpreadAngle = Vector2.new(10, 10),
		Acceleration = Vector3.new(0, -60, 0),
		LightInfluence = 1,
		EmissionDirection = Enum.NormalId.Bottom,
	})
end

local function addFoam(part: BasePart)
	shimmers[part] = part.Transparency
	if part:FindFirstChild("TownMist") then
		return -- streamed in again
	end
	emitter(part, {
		Name = "TownMist",
		Color = ColorSequence.new(Color3.fromHex("#F2F7FA")),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.2, 0.7),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new(4, 10),
		Lifetime = NumberRange.new(3, 5),
		Rate = 5,
		Speed = NumberRange.new(1, 2.5),
		SpreadAngle = Vector2.new(40, 40),
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-10, 10),
		LightInfluence = 1,
		EmissionDirection = Enum.NormalId.Top,
	})
	emitter(part, {
		Name = "TownSplash",
		Color = ColorSequence.new(Color3.fromHex("#FFFFFF")),
		Transparency = NumberSequence.new(0.2, 1),
		Size = NumberSequence.new(0.5, 0.2),
		Lifetime = NumberRange.new(0.4, 0.8),
		Rate = 26,
		Speed = NumberRange.new(5, 9),
		SpreadAngle = Vector2.new(35, 35),
		Acceleration = Vector3.new(0, -36, 0),
		LightInfluence = 1,
		EmissionDirection = Enum.NormalId.Top,
	})
end

-- S46 effects -----------------------------------------------------------------------------------------------------

local function phaseOf(part: BasePart): number
	local p = part.Position
	return (p.X * 0.11 + p.Z * 0.07) % (math.pi * 2)
end

local function sparks(part: BasePart, name: string, rate: number, speed: number): ParticleEmitter
	return emitter(part, {
		Name = name,
		Color = ColorSequence.new(Color3.fromHex("#FFE08A"), Color3.fromHex("#FF5A1A")),
		Transparency = NumberSequence.new(0, 1),
		Size = NumberSequence.new(0.22, 0.05),
		Lifetime = NumberRange.new(0.6, 1.4),
		Rate = rate,
		Speed = NumberRange.new(speed * 0.6, speed),
		SpreadAngle = Vector2.new(35, 35),
		Acceleration = Vector3.new(0, -6, 0),
		LightEmission = 1,
		LightInfluence = 0,
		EmissionDirection = Enum.NormalId.Top,
	})
end

local function haze(part: BasePart, rate: number)
	emitter(part, {
		Name = "TownHaze",
		Color = ColorSequence.new(Color3.fromHex("#FFD8B0")),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.94),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new(3, 7),
		Lifetime = NumberRange.new(2, 3.5),
		Rate = rate,
		Speed = NumberRange.new(2, 4),
		SpreadAngle = Vector2.new(15, 15),
		LightInfluence = 0.3,
		EmissionDirection = Enum.NormalId.Top,
	})
end

local function addLava(part: BasePart)
	if pulses[part] then
		return
	end
	pulses[part] = phaseOf(part)
	if part.Size.X * part.Size.Z > 40 and not part:FindFirstChild("LavaPop") then
		-- a rare bubble bursting in sparks
		sparks(part, "LavaPop", 0.25, 9)
	end
end

local function addLavafall(part: BasePart)
	pulses[part] = phaseOf(part)
	if part:FindFirstChild("TownLavaFall") then
		return -- streamed in again
	end
	emitter(part, {
		Name = "TownLavaFall",
		Color = ColorSequence.new(LAVA_BRIGHT, LAVA_DARK),
		Transparency = NumberSequence.new(0.1, 0.8),
		Size = NumberSequence.new(1.2, 0.6),
		Lifetime = NumberRange.new(0.6, 1),
		Rate = 26,
		Speed = NumberRange.new(3, 6),
		SpreadAngle = Vector2.new(8, 8),
		Acceleration = Vector3.new(0, -50, 0),
		LightEmission = 1,
		LightInfluence = 0,
		EmissionDirection = Enum.NormalId.Bottom,
	})
	sparks(part, "LavaSparks", 6, 12)
end

local function addEmber(part: BasePart)
	pulses[part] = phaseOf(part)
	if part:FindFirstChild("EmberSparks") then
		return -- streamed in again
	end
	sparks(part, "EmberSparks", 0.6, 4)
end

-- W31 (Studio review: "flat cyan tiles on the braziers"): the tall flame of a brazier (Logic/WorldGen/Kit.brazierFlame)
-- over its bed of embers: the looping fire flipbook as wide as the bed, in its FxColor, and a few sparks.
local function addBrazier(part: BasePart)
	if part:FindFirstChild("TownBrazier") then
		return
	end
	local w = math.max(part.Size.X, part.Size.Z)
	local flame = emitter(part, {
		Name = "TownBrazier",
		Color = flameColors(part),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.6),
			NumberSequenceKeypoint.new(0.2, 0.15),
			NumberSequenceKeypoint.new(0.75, 0.4),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, w * 0.55),
			NumberSequenceKeypoint.new(0.5, w * 0.7),
			NumberSequenceKeypoint.new(1, w * 0.25),
		}),
		Lifetime = NumberRange.new(0.6, 1),
		Rate = 18,
		Speed = NumberRange.new(w * 0.9, w * 1.6),
		SpreadAngle = Vector2.new(8, 8),
		Rotation = NumberRange.new(-20, 20),
		LightEmission = 1,
		LightInfluence = 0,
		EmissionDirection = Enum.NormalId.Top,
	})
	Textures.particle(flame, "fire")
	local glint = sparks(part, "BrazierSparks", 2, w * 2)
	local c = fxColor(part)
	if c then
		glint.Color = ColorSequence.new(c:Lerp(Color3.new(1, 1, 1), 0.6), c)
	end
end

local function addVent(part: BasePart)
	pulses[part] = phaseOf(part)
	if part:FindFirstChild("TownHaze") then
		return -- streamed in again
	end
	haze(part, 3)
	sparks(part, "VentSparks", 4, 10)
	addSmoke(part)
end

local function addForge(part: BasePart)
	breathers[part] = { color = part.Color, phase = phaseOf(part) }
	if part:FindFirstChild("ForgeSparks") then
		return -- streamed in again
	end
	local e = sparks(part, "ForgeSparks", 0, 14)
	forges[e] = 0
end

local function addGlow(part: BasePart)
	if part.Name == "Light" then
		local light = part:FindFirstChildOfClass("PointLight")
		if light then
			breathLights[light] = { base = light.Brightness, phase = phaseOf(part) }
		end
		return
	end
	breathers[part] = { color = part.Color, phase = phaseOf(part) }
end

-- S51: one shared heartbeat (two strokes every HEART_PERIOD seconds) for every "heart" part and light.
local function addHeart(part: BasePart, depth: number)
	if part.Name == "Light" then
		local light = part:FindFirstChildOfClass("PointLight")
		if light then
			heartLights[light] = light.Brightness
		end
		return
	end
	hearts[part] = { color = part.Color, depth = depth }
end

local function heartbeat(now: number): number
	local t = now % HEART_PERIOD
	return math.exp(-((t - 0.1) / 0.12) ^ 2) + 0.6 * math.exp(-((t - 0.45) / 0.12) ^ 2)
end

-- Lava pulses, crust drifts, glows breathe (15 times a second, near the camera).
local function animateLava(now: number, at: Vector3)
	if next(hearts) or next(heartLights) then
		local beat = math.clamp(heartbeat(now), 0, 1)
		for _, part in near.hearts do
			local heart = hearts[part]
			if heart and (part.Position - at).Magnitude < LAVA_RADIUS * 2 then
				part.Color = heart.color:Lerp(Color3.new(0, 0, 0), (1 - beat) * heart.depth)
			end
		end
		for light, base in heartLights do
			light.Brightness = base * (0.45 + 0.55 * beat)
		end
	end
	for _, part in near.pulses do
		local phase = pulses[part]
		if phase and (part.Position - at).Magnitude < LAVA_RADIUS then
			local k = 0.5 + 0.5 * math.sin(now * 0.9 + phase)
			part.Color = LAVA_DARK:Lerp(LAVA_BRIGHT, math.clamp(k * 0.8 + 0.2 * math.noise(now * 0.7, phase), 0, 1))
		end
	end
	for _, part in near.crusts do
		local crust = crusts[part]
		if crust and (crust.base.Position - at).Magnitude < LAVA_RADIUS then
			local off = ((now * 0.7 + crust.phase * 3) % 8) - 4
			part.CFrame = crust.base * CFrame.new(0, 0, off)
		end
	end
	for _, part in near.breathers do
		local b = breathers[part]
		if b and (part.Position - at).Magnitude < LAVA_RADIUS * 2 then
			local k = 0.55 + 0.45 * math.sin(now * 0.8 + b.phase)
			part.Color = b.color:Lerp(Color3.new(0, 0, 0), (1 - k) * 0.6)
		end
	end
	for light, b in breathLights do
		light.Brightness = b.base * (0.5 + 0.5 * math.sin(now * 0.8 + b.phase))
	end
	for e, nextAt in forges do
		if not e.Parent then
			forges[e] = nil
		elseif now >= nextAt then
			e:Emit(12)
			forges[e] = now + 1.5 + (math.noise(now, 0.3) + 0.5) * 2.5
		end
	end
end

local function spinnerKey(build: string, kind: string): string
	return `{kind}:{build}`
end

local function spinner(key: string): Spinner
	local s = spinners[key]
	if not s then
		s = { axle = nil, axleBase = nil, members = {} }
		spinners[key] = s
	end
	return s :: Spinner
end

-- S48: on a cave, crypt or boss chamber map (lamps lit, their lights managed by RegionLightController).
local UNDERGROUND: { [string]: boolean } = { cave = true, crypt = true, dungeon = true }
local function underground(): boolean
	local mapId = State.Get({ "character", "location", "map" })
	local map = if type(mapId) == "string" then Maps.get(mapId) else nil
	return map ~= nil and UNDERGROUND[map.biome] == true
end

-- Windows keep their own look by day and ~60% of them glow at night. Lamp glass is Neon in the plan: by day it
-- is dimmed to plain glass, at night it gets its own colour back.
local function setNightLook(part: BasePart, kind: string, night: boolean)
	local original = originals[part]
	if not original then
		original = { color = part.Color, material = part.Material }
		originals[part] = original
	end
	assert(original, "original")
	if kind == "lamp" then
		local glow = fxColor(part) or original.color
		part.Color = if night then glow else original.color:Lerp(LAMP_DAY, 0.6)
		part.Material = if night then original.material else Enum.Material.Glass
		return
	end
	if kind == "pane" then
		-- 2026-12-24: the glass of a Blender building, one mesh per house: dark by day (its Neon glared lemon at noon)
		part.Color = if night then WINDOW_GLOW else PANE_DAY
		part.Material = if night then Enum.Material.Neon else Enum.Material.Glass
		return
	end
	if kind == "stained" then
		part.Color = if night then original.color else original.color:Lerp(PANE_DAY, 0.45)
		part.Material = if night then original.material else Enum.Material.Glass
		return
	end
	local p = part.Position
	if night and DayCycle.windowLit(p.X, p.Y, p.Z, MapLooks.windows.share) then
		part.Color = WINDOW_GLOW
		part.Material = Enum.Material.Neon
	else
		part.Color = original.color
		part.Material = original.material
	end
end

local function setLampLight(holder: BasePart, night: boolean)
	local light = holder:FindFirstChildOfClass("PointLight")
	if light and not underground() then
		local full = light:GetAttribute("Full")
		if type(full) ~= "number" then
			full = light.Brightness
			light:SetAttribute("Full", full)
		end
		light.Brightness = (full :: number) * Config.LampLight.night
		-- W29: through the light budget (RegionLightController keeps only the nearest wanted lights on)
		LightBudget.SetWanted(light, night)
	end
end

local function applyNight(instance: Instance)
	if not instance.Parent then
		return
	end
	if instance:IsA("BasePart") then
		local kind = nightParts[instance]
		if kind then
			setNightLook(instance, kind, isNight)
		elseif lampLights[instance] then
			setLampLight(instance, isNight)
		end
	end
	nightApplied[instance] = isNight
end

local function onAdded(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local part = instance
	local fx = part:GetAttribute("Fx")
	local build = part:GetAttribute("Build")
	if type(fx) ~= "string" then
		return
	end
	local buildName = if type(build) == "string" then build else ""
	if fx == "flag" then
		local p = part.Position
		flags[part] = { base = part.CFrame, phase = (p.X * 0.37 + p.Z * 0.23) % (math.pi * 2) }
	elseif fx == "wheel" or fx == "sail" then
		spinner(spinnerKey(buildName, fx)).members[part] = { base = part.CFrame, offset = nil }
	elseif fx == "wheelAxle" or fx == "sailAxle" then
		local s = spinner(spinnerKey(buildName, if fx == "wheelAxle" then "wheel" else "sail"))
		s.axle = part
		s.axleBase = part.CFrame
		local own = part:GetAttribute("SpinSpeed")
		s.speed = if type(own) == "number" then math.rad(own) else nil
		for _, member in s.members do
			member.offset = nil
		end
	elseif fx == "smoke" then
		addSmoke(part)
	elseif fx == "fire" then
		if part.Name == "Light" then
			local light = part:FindFirstChildOfClass("PointLight")
			if light then
				local p = part.Position
				flickers[light] = { base = light.Brightness, phase = (p.X + p.Z) * 0.13 }
			end
		else
			addFire(part)
		end
	elseif fx == "water" then
		addWater(part)
	elseif fx == "waterfall" then
		addWaterfall(part)
	elseif fx == "foam" then
		addFoam(part)
	elseif fx == "candle" then
		addCandle(part)
	elseif fx == "brazier" then
		addBrazier(part)
	elseif fx == "bubbles" then
		addBubbles(part)
	elseif fx == "lava" then
		if part.Name ~= "Light" then
			addLava(part)
		end
	elseif fx == "lavaCrust" then
		crusts[part] = { base = part.CFrame, phase = phaseOf(part) }
	elseif fx == "lavafall" then
		addLavafall(part)
	elseif fx == "ember" then
		addEmber(part)
	elseif fx == "vent" then
		addVent(part)
	elseif fx == "forge" then
		addForge(part)
	elseif fx == "glow" then
		addGlow(part)
	elseif fx == "heart" then
		addHeart(part, HEART_DEPTH)
	elseif fx == "heartSoft" then
		addHeart(part, HEART_SOFT)
	elseif fx == "window" or fx == "pane" or fx == "stained" then
		nightParts[part] = fx
		applyNight(part)
	elseif fx == "lamp" then
		if part.Name == "Light" then
			LightBudget.Arrived(part, function()
				if part.Parent then
					lampLights[part] = true
					applyNight(part)
				end
			end)
			return
		else
			nightParts[part] = "lamp"
		end
		applyNight(part)
	end
end

local function onRemoved(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local part = instance
	-- bossy-R06: a flame put out in a fight (server Entities/HallSign takes its tag off)
	local flame = part:FindFirstChild("TownFire")
	if flame then
		flame:Destroy()
	end
	-- 2026-12-25: back to its own look: the same part may stream in again, and what it looks like then is its rest.
	-- Not when only its tag is taken off (HallSign): the server gives it another look then.
	local left = not part:IsDescendantOf(Workspace)
	local moved = flags[part] or crusts[part]
	if left and moved then
		part.CFrame = moved.base
	end
	local tinted = breathers[part] or hearts[part]
	if left and tinted then
		part.Color = tinted.color
	end
	local clear = shimmers[part]
	if left and clear then
		part.Transparency = clear
	end
	local original = originals[part]
	if left and original then
		part.Color, part.Material = original.color, original.material
	end
	flags[part] = nil
	shimmers[part] = nil
	pulses[part] = nil
	crusts[part] = nil
	breathers[part] = nil
	hearts[part] = nil
	nightParts[part] = nil
	lampLights[part] = nil
	originals[part] = nil
	nightApplied[part] = nil
	local light = part:FindFirstChildOfClass("PointLight")
	if light then
		LightBudget.Forget(light)
		local flicker, breath, heart = flickers[light], breathLights[light], heartLights[light]
		local base = if flicker then flicker.base elseif breath then breath.base else heart
		if left and base then
			light.Brightness = base
		end
		flickers[light] = nil
		breathLights[light] = nil
		heartLights[light] = nil
	end
	for key, s in spinners do
		local member = s.members[part]
		if left and member then
			part.CFrame = member.base
		end
		s.members[part] = nil
		if s.axle == part then
			s.axle = nil
			s.axleBase = nil
		end
		if not s.axle and next(s.members) == nil then
			spinners[key] = nil
		end
	end
end

local function focus(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.Focus.Position else Vector3.zero
end

-- Keys of `source` whose point (`at` of the key and value; nil = always) is within `radius` + NEAR_PAD of `from`.
local function collect(list: { any }, source: { [any]: any }, radius: number, from: Vector3, at: (any, any) -> Vector3?)
	table.clear(list)
	local reach = radius + NEAR_PAD
	for key, value in source do
		local p = at(key, value)
		if not p or (p - from).Magnitude <= reach then
			table.insert(list, key)
		end
	end
end

local function partAt(part: BasePart, _value: any): Vector3?
	return part.Position
end

local function baseAt(_part: BasePart, value: { base: CFrame }): Vector3?
	return value.base.Position
end

local function lightAt(light: PointLight, _value: any): Vector3?
	local holder = light.Parent
	return if holder and holder:IsA("BasePart") then holder.Position else nil
end

-- a spinner without its axle yet stays in the list until it streams in
local function axleAt(_key: string, value: Spinner): Vector3?
	local base = value.axleBase
	return if base then base.Position else nil
end

local function rebuildNear(at: Vector3, reach: number, flagReach: number)
	collect(near.flags, flags, flagReach, at, baseAt)
	collect(near.flickers, flickers, reach, at, lightAt)
	collect(near.shimmers, shimmers, reach, at, partAt)
	collect(near.hearts, hearts, LAVA_RADIUS * 2, at, partAt)
	collect(near.pulses, pulses, LAVA_RADIUS, at, partAt)
	collect(near.crusts, crusts, LAVA_RADIUS, at, baseAt)
	collect(near.breathers, breathers, LAVA_RADIUS * 2, at, partAt)
	collect(near.spinners, spinners, SPIN_RADIUS, at, axleAt)
end

-- 2026-12-25 (lagi): the flicker of the flames' lights and the shimmer of the water, both too slow to need every frame
local function animateGlimmer(now: number, at: Vector3, reach: number)
	for _, light in near.flickers do
		local flicker = flickers[light]
		if not flicker or not light.Enabled then
			continue
		end
		local holder = light.Parent
		if holder and holder:IsA("BasePart") and (holder.Position - at).Magnitude > reach then
			continue
		end
		light.Brightness = flicker.base * (0.85 + 0.3 * math.noise(now * 3, flicker.phase, 0.5))
	end
	for _, part in near.shimmers do
		local base = shimmers[part]
		if not base then
			continue
		end
		local p = part.Position
		if (p - at).Magnitude <= reach then
			part.Transparency = math.clamp(base + 0.08 * math.sin(now * 2.2 + p.X), 0, 1)
		end
	end
end

local function animate(now: number)
	local at = focus()
	-- W29: flags, flickers and water shimmer only near the camera (Config.Graphics.levels[*].fxRadius)
	if now - nearClock >= NEAR_EVERY then
		nearClock = now
		nearReach = GraphicsLevel.get(State.Get({ "account", "settings", "quality" })).fxRadius
		rebuildNear(at, nearReach, math.min(FLAG_RADIUS, nearReach))
	end
	local reach = nearReach
	local flagReach = math.min(FLAG_RADIUS, reach)
	for _, part in near.flags do
		local flag = flags[part]
		if not flag then
			continue
		end
		local base = flag.base
		if (base.Position - at).Magnitude > flagReach then
			continue
		end
		local top = base * CFrame.new(0, part.Size.Y / 2, 0)
		local angle = math.sin(now * 0.9 + flag.phase) * FLAG_SWING
		part.CFrame = top * CFrame.Angles(angle, 0, 0) * CFrame.new(0, -part.Size.Y / 2, 0)
	end
	for _, key in near.spinners do
		local s = spinners[key]
		local axleBase = s and s.axleBase
		if not axleBase or (axleBase.Position - at).Magnitude > SPIN_RADIUS then
			continue
		end
		local speed = s.speed or (if string.sub(key, 1, 5) == "wheel" then SPIN_SPEED.wheel else SPIN_SPEED.sail)
		local turn = axleBase * CFrame.Angles(now * speed, 0, 0)
		for part, member in s.members do
			local offset = member.offset
			if not offset then
				offset = axleBase:Inverse() * member.base
				member.offset = offset
			end
			part.CFrame = turn * (offset :: CFrame)
		end
	end
	if now - slowClock >= 1 / 15 then
		slowClock = now
		animateLava(now, at)
		animateGlimmer(now, at, reach)
	end
end

-- Day/night switch: queue every window and lamp, then apply a few per frame.
local function updateNight()
	local night = false
	if underground() then
		-- S48: underground the lamps always glow (their lights belong to RegionLightController's LOD there)
		night = true
	elseif WorldController.HasDayNight() then
		local clock = WorldController.TimeOfDay()
		night = DayCycle.lampsLit(clock)
	end
	if night ~= isNight then
		isNight = night
		table.clear(nightQueue)
		for part in nightParts do
			table.insert(nightQueue, part)
		end
		for holder in lampLights do
			table.insert(nightQueue, holder)
		end
	end
	local n = 0
	while n < NIGHT_PER_FRAME and #nightQueue > 0 do
		local instance = table.remove(nightQueue) :: Instance
		if nightApplied[instance] ~= isNight then
			applyNight(instance)
			n += 1
		end
	end
end

function TownFxController.Init(registry)
	WorldController = registry.Get("WorldController")
end

function TownFxController.Start()
	for _, instance in CollectionService:GetTagged(BlueprintBuild.FX_TAG) do
		onAdded(instance)
	end
	CollectionService:GetInstanceAddedSignal(BlueprintBuild.FX_TAG):Connect(onAdded)
	CollectionService:GetInstanceRemovedSignal(BlueprintBuild.FX_TAG):Connect(onRemoved)
	local nightCheck = 0
	RunService.Heartbeat:Connect(function(dt: number)
		local now = os.clock()
		local probe = FrameProbe.start()
		local ok, err = pcall(function()
			animate(now)
		end)
		if not ok then
			warn(`[TownFxController] {err}`)
		end
		FrameProbe.stop("TownFx.animate", probe)
		nightCheck += dt
		if nightCheck >= 0.5 or #nightQueue > 0 then
			if nightCheck >= 0.5 then
				nightCheck = 0
			end
			local okNight, errNight = pcall(function()
				updateNight()
			end)
			if not okNight then
				warn(`[TownFxController] {errNight}`)
			end
		end
	end)
end

return TownFxController
