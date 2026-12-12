--!strict
-- The wardrobe's preview of the effect cosmetics (owner 2026-12-09: "previews of various things glitch and don't
-- work"): a ViewportFrame draws no particles, trails or beams, so the aura, the trail and the weapon effect that
-- Util/CosmeticLook puts on a character in the world, and a level-up effect, are drawn here with what a viewport does
-- draw, from the same numbers (Data/CosmeticFx, Logic/PreviewFxPlan):
--   * a mote: a small square turned to the camera every frame with a glow decal on it (the figure hides the ones behind
--     it), born at the emitter's rate in its part's volume (the root for the aura, the weapon's main part), moving,
--     rising, shrinking and fading as the emitter's particles do;
--   * the trail: a ribbon of thin glowing parts behind the figure, as if it had just walked a bend, from the trail's
--     colour to its second one, fading towards its end;
--   * a level-up: its burst (PreviewFxPlan.burst: the flash, the stars, ring waves, the column of light, the rune
--     circle, embers, ice shards) again every few seconds while it is tried on.
-- Everything lives in a folder of the viewport and stops with the handle (a rebuild of the figure, the window closing).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local CosmeticFx = require(ReplicatedStorage.Shared.Data.CosmeticFx)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local PreviewFxPlan = require(ReplicatedStorage.Shared.Logic.PreviewFxPlan)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local PreviewFx = {}

export type Handle = {
	stop: () -> (),
	replay: () -> (), -- the level-up's burst again now (its "Preview" button)
}

type Mote = {
	part: Part,
	decal: Decal?,
	pos: Vector3,
	vel: Vector3,
	accel: Vector3,
	born: number,
	life: number,
	size: number,
	alpha: { number },
	tint: Color3, -- its colour at birth
	fade: Color3?, -- its colour at the end (an emitter with a second colour), nil: it keeps the first
}

type Disc = {
	part: Part,
	decal: Decal,
	at: Vector3,
	born: number,
	life: number,
	from: number,
	to: number,
	alpha: number,
	spin: number,
}

type Column = {
	part: Part,
	at: Vector3,
	born: number,
	life: number,
	from: number,
	to: number,
	height: number,
	alpha: number,
}

type Source = {
	fx: CosmeticFx.Emitter,
	color: Color3,
	color2: Color3?, -- the colour its motes fade into
	key: string,
	part: () -> BasePart?,
	carry: number,
}

local WHITE = Color3.new(1, 1, 1)
local MAX_MOTES = 220 -- motes alive at once in the preview
local THIN = 0.05 -- studs: the depth of a mote's square, a ribbon piece's width
local FEET = 3 -- studs from the root's centre down to the soles

local rng = Random.new()

local function bare(): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	return part
end

-- A direction within `spread` radians of `axis` (uniform over the cap); spread pi = any direction.
local function within(axis: Vector3, spread: number): Vector3
	local c = rng:NextNumber(math.cos(math.min(spread, math.pi)), 1)
	local s = math.sqrt(math.max(0, 1 - c * c))
	local helper = if math.abs(axis.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local u = axis:Cross(helper).Unit
	local v = axis:Cross(u)
	local a = rng:NextNumber(0, math.pi * 2)
	return axis * c + (u * math.cos(a) + v * math.sin(a)) * s
end

-- Starts the stand-ins of `equipped` (kind -> cosmetic id: aura, trail, weapon) and of the level-up `levelUp` (a
-- cosmetic id, or nil) on `model` in `viewport`.
function PreviewFx.start(
	viewport: ViewportFrame,
	model: Model,
	equipped: { [string]: string },
	levelUp: string?
): Handle
	local folder = Instance.new("Folder")
	folder.Name = "PreviewFx"
	folder.Parent = viewport
	local motes: { Mote } = {}
	local spare: { [string]: { Mote } } = {}
	local discs: { Disc } = {}
	local columns: { Column } = {}
	local sources: { Source } = {}
	local ribbon: { BasePart } = {}
	local ribbonHeight = CosmeticFx.TRAIL.height * 2
	local clock = 0
	local stopped = false

	local function rootPart(): BasePart?
		local root = model:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root else nil
	end

	-- a mote of the texture `key` (a plain glowing ball without it), from the spare ones of that key when it can,
	-- `color` at birth (fading into `color2`)
	local function mote(key: string, color: Color3, light: number, color2: Color3?): Mote?
		if #motes >= MAX_MOTES then
			return nil
		end
		local list = spare[key]
		local m = list and table.remove(list)
		if not m then
			local part = bare()
			part.Size = Vector3.new(0.2, 0.2, THIN)
			local image = VfxTextures.idOf(key) or VfxTextures.idOf("glow")
			local decal: Decal? = nil
			if image then
				part.Transparency = 1
				local d = Instance.new("Decal")
				d.Face = Enum.NormalId.Front
				d.Texture = image
				d.Transparency = 1
				d.Parent = part
				decal = d
			else
				part.Shape = Enum.PartType.Ball
				part.Material = Enum.Material.Neon
			end
			part.Parent = folder
			m = {
				part = part,
				decal = decal,
				pos = Vector3.zero,
				vel = Vector3.zero,
				accel = Vector3.zero,
				born = 0,
				life = 1,
				size = 0.3,
				alpha = { 0, 1 },
				tint = WHITE,
				fade = nil,
			}
		end
		local fresh = m :: Mote
		local tint = color:Lerp(WHITE, 0.3 * light)
		fresh.tint = tint
		fresh.fade = if color2 then color2:Lerp(WHITE, 0.3 * light) else nil
		local decal = fresh.decal
		if decal then
			decal.Color3 = tint
		else
			fresh.part.Color = tint
		end
		fresh.born = clock
		table.insert(motes, fresh)
		return fresh
	end

	local function release(m: Mote, key: string)
		local decal = m.decal
		if decal then
			decal.Transparency = 1
		else
			m.part.Transparency = 1
		end
		local list = spare[key]
		if not list then
			list = {}
			spare[key] = list
		end
		table.insert(list, m)
	end
	local keyOf: { [Mote]: string } = setmetatable({}, { __mode = "k" }) :: any

	local function emit(
		key: string,
		color: Color3,
		light: number,
		at: Vector3,
		vel: Vector3,
		accel: Vector3,
		life: number,
		size: number,
		alpha: { number },
		color2: Color3?
	)
		local m = mote(key, color, light, color2)
		if not m then
			return
		end
		keyOf[m] = key
		m.pos, m.vel, m.accel, m.life, m.size, m.alpha = at, vel, accel, math.max(0.05, life), size, alpha
	end

	-- an emitter's particle: in its part's volume, any direction, the emitter's speed, life, size and fade
	local function spawn(source: Source)
		local part = source.part()
		if not part then
			return
		end
		local fx = source.fx
		local at: Vector3
		local ring, span = fx.ring, fx.span
		if ring and span then
			-- 2026-12-11: on the shell round the body (as the world's cylinder emitter), not inside the root
			local a = rng:NextNumber(0, math.pi * 2)
			local r = ring * rng:NextNumber(0.85, 1.1)
			at = part.CFrame:PointToWorldSpace(
				Vector3.new(math.cos(a) * r, rng:NextNumber(span[1], span[2]), math.sin(a) * r)
			)
		else
			local half = part.Size / 2
			at = part.CFrame:PointToWorldSpace(
				Vector3.new(
					rng:NextNumber(-half.X, half.X),
					rng:NextNumber(-half.Y, half.Y),
					rng:NextNumber(-half.Z, half.Z)
				)
			)
		end
		local vel = within(Vector3.yAxis, math.pi) * rng:NextNumber(fx.speed * 0.5, fx.speed)
		local life = rng:NextNumber(fx.life[1], fx.life[2])
		local rise = Vector3.new(0, fx.rise, 0)
		emit(source.key, source.color, fx.light, at, vel, rise, life, fx.size, fx.alpha, source.color2)
	end

	-- the aura on the root, the weapon effect on the held weapon's main part (with a second colour its motes fade
	-- into it and sparks of it fly out, as Util/CosmeticLook.applyWeapon)
	local function addSource(kind: string, fx: CosmeticFx.Emitter, part: () -> BasePart?)
		local id = equipped[kind]
		local def = if type(id) == "string" then Cosmetics.get(id) else nil
		if not def or def.kind ~= kind then
			return
		end
		local main = Color3.fromHex(def.color)
		local second = if def.color2 then Color3.fromHex(def.color2) else nil
		local key = if fx == CosmeticFx.AURA then CosmeticFx.auraTexture(def.id) else fx.texture or "star"
		table.insert(sources, { fx = fx, color = main, color2 = second, key = key, part = part, carry = 0 })
		if second and kind == "weapon" then
			local sparks = CosmeticFx.WEAPON_SPARKS
			local sparkKey = sparks.texture or "glow"
			table.insert(sources, { fx = sparks, color = second, color2 = nil, key = sparkKey, part = part, carry = 0 })
		end
	end
	addSource("aura", CosmeticFx.AURA, rootPart)
	addSource("aura", CosmeticFx.AURA_GLOW, rootPart)
	addSource("weapon", CosmeticFx.WEAPON, function(): BasePart?
		local weapon = model:FindFirstChild("VaelthornWeapon", true)
		return if weapon and weapon:IsA("BasePart") then weapon else nil
	end)

	-- 2026-12-12: the aura's rings over the ground (as the world's flat "ring" particles) and its colour
	local auraId = equipped.aura
	local auraDef = if type(auraId) == "string" then Cosmetics.get(auraId) else nil
	local ringColor = if auraDef and auraDef.kind == "aura" then Color3.fromHex(auraDef.color) else nil
	local ringColor2 = if auraDef
			and auraDef.kind == "aura"
			and auraDef.color2
		then Color3.fromHex(auraDef.color2)
		else ringColor
	local nextRing = 0
	local ringCount = 0
	local trailSparkCarry = 0
	local trailColors: { Color3 }? = nil

	-- the trail's ribbon
	local trailId = equipped.trail
	local trailDef = if type(trailId) == "string" then Cosmetics.get(trailId) else nil
	if trailDef and trailDef.kind == "trail" then
		local first = Color3.fromHex(trailDef.color)
		local second = Color3.fromHex(trailDef.color2 or trailDef.color)
		trailColors = { first, second }
		local alpha = CosmeticFx.TRAIL.alpha
		local n = PreviewFxPlan.TRAIL.segments
		for i = 1, n do
			local u = (i - 0.5) / n
			local piece = bare()
			piece.Name = "TrailRibbon"
			piece.Material = Enum.Material.Neon
			piece.Color = first:Lerp(second, u)
			piece.Transparency = alpha[1] + (alpha[2] - alpha[1]) * u
			piece.Size = Vector3.new(THIN, ribbonHeight, 0.4)
			piece.Parent = folder
			table.insert(ribbon, piece)
		end
	end

	-- the level-up's burst ----------------------------------------------------------------------------------
	local levelDef = if levelUp then Cosmetics.get(levelUp) else nil
	local look = if levelDef and levelDef.kind == "levelup" then CosmeticRules.levelUpStyle(levelDef) else nil
	local nextBurst = 0.25 -- a moment after trying it on

	local function disc(
		at: Vector3,
		key: string,
		color: Color3,
		from: number,
		to: number,
		life: number,
		alpha: number,
		spin: number
	)
		local image = VfxTextures.idOf(key)
		if not image then
			return
		end
		local part = bare()
		part.Transparency = 1
		part.Size = Vector3.new(0.2, THIN, 0.2)
		local decal = Instance.new("Decal")
		decal.Face = Enum.NormalId.Top
		decal.Texture = image
		decal.Color3 = color:Lerp(WHITE, 0.15)
		decal.Transparency = 1
		decal.Parent = part
		part.Parent = folder
		table.insert(discs, {
			part = part,
			decal = decal,
			at = at,
			born = clock,
			life = life,
			from = from,
			to = to,
			alpha = alpha,
			spin = spin,
		})
	end

	local function column(
		at: Vector3,
		color: Color3,
		from: number,
		to: number,
		height: number,
		life: number,
		alpha: number
	)
		local part = bare()
		part.Shape = Enum.PartType.Cylinder
		part.Material = Enum.Material.Neon
		part.Color = color
		part.Transparency = alpha
		part.Parent = folder
		table.insert(columns, {
			part = part,
			at = at,
			born = clock,
			life = life,
			from = from,
			to = to,
			height = height,
			alpha = alpha,
		})
	end

	local function spray(
		key: string,
		color: Color3,
		at: Vector3,
		count: number,
		speed: { number },
		life: { number },
		rise: number,
		spread: number,
		size: number
	)
		local share = PreviewFxPlan.SPEED_SHARE
		for _ = 1, count do
			local vel = within(Vector3.yAxis, spread) * rng:NextNumber(speed[1], speed[2]) * share
			emit(
				key,
				color,
				1,
				at,
				vel,
				Vector3.new(0, rise * share, 0),
				rng:NextNumber(life[1], life[2]),
				size,
				{ 0, 1 }
			)
		end
	end

	local function burst()
		local root = rootPart()
		if not root or not look then
			return
		end
		local plan = PreviewFxPlan.burst(look.style)
		local main = Color3.fromHex(look.color)
		local second = Color3.fromHex(look.color2)
		local scale = PreviewFxPlan.SPEED_SHARE
		local feet = root.Position - Vector3.new(0, FEET, 0)
		if plan.flash then
			emit(
				"glow",
				main:Lerp(WHITE, 0.35),
				1,
				root.Position + Vector3.new(0, 0.5, 0),
				Vector3.zero,
				Vector3.zero,
				0.3,
				5 * scale,
				{ 0.05, 1 }
			)
		end
		if plan.stars then
			spray("star", second, feet + Vector3.new(0, 0.5, 0), 24, { 6, 15 }, { 0.9, 1.6 }, 3, 0.9, 0.5)
		end
		-- the opening wave (radius 7 in the world), then the "rings" style's three (5, 7, 9; 0.35 s apart)
		for i = 0, plan.rings - 1 do
			local radius = (if i == 0 then 7 else 3 + 2 * i) * scale
			local color = if i == 0 or (i - 1) % 2 == 0 then main else second
			task.delay(math.max(0, i - 1) * 0.35, function()
				if not stopped then
					disc(feet + Vector3.new(0, 0.06 + 0.01 * i, 0), "ring", color, 0.3, radius, 0.7, 0.1, 0)
				end
			end)
		end
		if plan.pillar then
			column(feet, main, 1 * scale, 7 * scale, 14, 2.2, 0.15)
			column(feet + Vector3.new(0, 0.1, 0), second, 4 * scale, 26 * scale, 0.3, 2.2, 0.2)
		end
		if plan.circle then
			disc(feet + Vector3.new(0, 0.08, 0), "magicCircle", main, 6 * scale, 6 * scale, 2.2, 0.15, 0.8)
		end
		if plan.embers then
			spray("glow", second, feet + Vector3.new(0, 1, 0), 18, { 6, 14 }, { 0.8, 1.4 }, 4, 0.7, 0.35)
		end
		if plan.shards then
			spray("iceShard", second, feet + Vector3.new(0, 1, 0), 14, { 8, 16 }, { 0.6, 1.1 }, -18, 0.8, 0.45)
		end
	end

	-- every frame -----------------------------------------------------------------------------------------
	local connection = RunService.RenderStepped:Connect(function(dt: number)
		if stopped or not folder.Parent or not model.Parent then
			return
		end
		clock += dt
		local camera = viewport.CurrentCamera
		local eye = if camera then camera.CFrame.Position else Vector3.new(0, 1.5, -11)
		for _, source in sources do
			local n, carry = PreviewFxPlan.count(source.carry, source.fx.rate, dt)
			source.carry = carry
			for _ = 1, n do
				spawn(source)
			end
		end
		local base = rootPart()
		if ringColor and base and clock >= nextRing then
			local rings = CosmeticFx.AURA_RING
			nextRing = clock + 1 / rings.rate
			ringCount += 1
			local tint = if ringCount % 2 == 0 then ringColor2 or ringColor else ringColor
			local at = base.Position - Vector3.new(0, rings.lift, 0)
			disc(at, rings.texture, tint, rings.from / 2, rings.to / 2, rings.life, rings.alpha[1], 0)
		end
		local colors = trailColors
		if colors and base and #ribbon > 0 then
			-- sparkles along the trail's ribbon, as those the world's trail leaves at the feet
			local fx = CosmeticFx.TRAIL_SPARKS
			local n, carry = PreviewFxPlan.count(trailSparkCarry, fx.rate, dt)
			trailSparkCarry = carry
			for _ = 1, n do
				local u = rng:NextNumber(0, 1)
				local piece = ribbon[math.clamp(math.floor(u * #ribbon) + 1, 1, #ribbon)]
				local at = piece.Position + Vector3.new(0, rng:NextNumber(-ribbonHeight / 2, 0), 0)
				local vel = within(Vector3.yAxis, math.pi) * fx.speed
				local life = rng:NextNumber(fx.life[1], fx.life[2])
				local color = colors[1]:Lerp(colors[2], u)
				emit(
					fx.texture or "spark",
					color,
					fx.light,
					at,
					vel,
					Vector3.new(0, fx.rise, 0),
					life,
					fx.size,
					fx.alpha
				)
			end
		end
		if look and clock >= nextBurst then
			nextBurst = clock + PreviewFxPlan.REPEAT
			burst()
		end
		for i = #motes, 1, -1 do
			local m = motes[i]
			local t = (clock - m.born) / m.life
			if t >= 1 then
				motes[i] = motes[#motes]
				motes[#motes] = nil
				release(m, keyOf[m] or "star")
			else
				m.vel += m.accel * dt
				m.pos += m.vel * dt
				local size, alpha = PreviewFxPlan.look(m.size, m.alpha, t)
				local s = math.max(0.01, size)
				m.part.Size = Vector3.new(s, s, THIN)
				m.part.CFrame = CFrame.lookAt(m.pos, eye)
				local fade = m.fade
				local decal = m.decal
				if decal then
					decal.Transparency = alpha
					if fade then
						decal.Color3 = m.tint:Lerp(fade, t)
					end
				else
					m.part.Transparency = alpha
					if fade then
						m.part.Color = m.tint:Lerp(fade, t)
					end
				end
			end
		end
		for i = #discs, 1, -1 do
			local d = discs[i]
			local t = (clock - d.born) / d.life
			if t >= 1 then
				d.part:Destroy()
				table.remove(discs, i)
			else
				local grow = 1 - (1 - t) * (1 - t)
				local diameter = math.max(0.2, 2 * (d.from + (d.to - d.from) * grow))
				d.part.Size = Vector3.new(diameter, THIN, diameter)
				d.part.CFrame = CFrame.new(d.at) * CFrame.Angles(0, d.spin * (clock - d.born), 0)
				local fade = if t > 0.6 then (t - 0.6) / 0.4 else 0
				d.decal.Transparency = d.alpha + (1 - d.alpha) * fade
			end
		end
		for i = #columns, 1, -1 do
			local c = columns[i]
			local t = (clock - c.born) / c.life
			if t >= 1 then
				c.part:Destroy()
				table.remove(columns, i)
			else
				local eased = 1 - (1 - t) * (1 - t)
				local width = c.from + (c.to - c.from) * eased
				c.part.Size = Vector3.new(c.height, width, width)
				c.part.CFrame = CFrame.new(c.at + Vector3.new(0, c.height / 2, 0)) * CFrame.Angles(0, 0, math.rad(90))
				c.part.Transparency = c.alpha + (1 - c.alpha) * eased
			end
		end
		local root = rootPart()
		if root and #ribbon > 0 then
			local n = #ribbon
			local previous: Vector3? = nil
			for i = 0, n do
				local x, z = PreviewFxPlan.trailPoint(i / n, clock)
				local point = root.CFrame:PointToWorldSpace(Vector3.new(x, 0, z))
				local a = previous
				if a and i > 0 then
					local piece = ribbon[i]
					local length = (point - a).Magnitude
					piece.Size = Vector3.new(THIN, ribbonHeight, length + 0.04)
					piece.CFrame = CFrame.lookAt((a + point) / 2, point)
				end
				previous = point
			end
		end
	end)

	return {
		stop = function()
			if stopped then
				return
			end
			stopped = true
			connection:Disconnect()
			folder:Destroy()
		end,
		replay = function()
			nextBurst = clock
		end,
	}
end

return PreviewFx
