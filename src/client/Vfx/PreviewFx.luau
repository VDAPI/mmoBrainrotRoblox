--!strict
-- The wardrobe's preview of the effect cosmetics (owner 2026-12-09: "previews of various things glitch and don't
-- work"): a ViewportFrame draws no particles, trails, beams or lights, so the aura, the trail and the weapon effect that
-- Util/CosmeticLook puts on a character in the world, and a level-up effect, are drawn here with what a viewport does
-- draw, from the same layers (Data/CosmeticStyles, 2026-12-12: every effect its own look):
--   * a particle: a small square turned to the camera every frame with its texture as a decal (the figure hides the
--     ones behind it), born where the layer's particles are (round the body, over the head, at the feet, in the
--     weapon), moving, rising, turning, growing or shrinking and fading as they do; a flipbook texture (fire, smoke,
--     leaves) shows a single image of it (CosmeticStyles.STILL);
--   * a scrap of foil (`turns`): a decal cannot play its flipbook, so the square itself narrows and widens as the scrap
--     turns over and flashes at the same moments as in the world;
--   * a flat layer: a decal lying on the ground, growing and fading (rings, glows over the ground);
--   * the ribbons of an aura: soft strokes along the same curves as in the world (Vfx/PreviewRibbons);
--   * the trail: the figure stands still, so its particles are born along a path behind it as if it had just run
--     there, the older the farther back;
--   * the weapon's glow: the same glowing copies of the weapon's parts as in the world (CosmeticLook.glowWeapon),
--     placed on their parts every frame (a viewport solves no welds) and pulsing as in the world;
--   * the weapon's signature (2026-12-23): its own pieces (Util/WeaponFxLook), placed by Logic/WeaponFxMotion as in the game;
--   * the worn light (2026-12-22): its own pieces (Util/LightLook), placed every frame by the function that moves them in
--     the game (Logic/LightMotion), its halos as squares turned to the camera, long ones with the ribbon's texture in place of the ribbons;
--   * a level-up: its burst (PreviewFxPlan.burst: the flash, the stars, ring waves, the column of light, the rune
--     circle, embers, ice shards) again every few seconds while it is tried on.
-- Everything lives in a folder of the viewport and stops with the handle (a rebuild of the figure, the window closing).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local CosmeticLights = require(ReplicatedStorage.Shared.Data.CosmeticLights)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local LightLook = require(ReplicatedStorage.Shared.Util.LightLook)
local LightMotion = require(ReplicatedStorage.Shared.Logic.LightMotion)
local PreviewFxPlan = require(ReplicatedStorage.Shared.Logic.PreviewFxPlan)
local PreviewRibbons = require(script.Parent.PreviewRibbons)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)
local WeaponFx = require(ReplicatedStorage.Shared.Data.WeaponFx)
local WeaponFxLook = require(ReplicatedStorage.Shared.Util.WeaponFxLook)
local WeaponFxMotion = require(ReplicatedStorage.Shared.Logic.WeaponFxMotion)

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
	size: { number }, -- at birth and at the end
	alpha: { number },
	roll: number, -- radians, turned in the camera's plane
	turn: number, -- radians per second
	drag: number,
	tint: Color3, -- its colour at birth
	fade: Color3?, -- its colour at the end (an emitter with a second colour), nil: it keeps the first
	painted: boolean, -- its picture brings its own colours (VfxTextures `painted`)
	hold: number?, -- the share of its life before it starts to fade
	turns: number?, -- a flat scrap's half-turns over its life: `fade` is then the colour it flashes in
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
	layer: CosmeticStyles.Layer,
	c1: Color3,
	c2: Color3,
	carry: number,
}

local WHITE = Color3.new(1, 1, 1)
local MAX_MOTES = 220 -- motes alive at once in the preview
local THIN = 0.05 -- studs: the depth of a mote's square, a ribbon piece's width
local FEET = 3 -- studs from the root's centre down to the soles
local DIRS = { up = Vector3.yAxis, down = -Vector3.yAxis }
local HALF = math.log(2) -- ParticleEmitter.Drag: the speed halves `drag` times a second

-- The image a decal shows for a texture key: its single image when it is a flipbook (CosmeticStyles.STILL), the
-- uploaded stand-in while it has no id, a soft glow for a flipbook that has no single image; true when the picture
-- brings its own colours.
local function imageOf(key: string): (string?, boolean)
	local entry = VfxTextures.get(CosmeticStyles.STILL[key] or key)
	if entry and entry.id == "" and entry.stand then
		entry = VfxTextures.get(entry.stand)
	end
	if not entry or entry.id == "" or entry.grid then
		return VfxTextures.idOf("glow"), false
	end
	return entry.id, entry.painted == true
end

-- How far a turning scrap is from its first colour to the flash's: a painted one only dims between the flashes.
local function flash(turns: number, t: number, painted: boolean): number
	local share = CosmeticStyles.glint(turns, t)
	local rest = CosmeticStyles.PAINTED_REST
	return if painted then rest + (1 - rest) * share else share * CosmeticStyles.PLAIN_FLASH
end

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

-- Starts the stand-ins of `equipped` (kind -> cosmetic id: aura, light, trail, weapon) and of the level-up `levelUp` (a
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
	local trails: { Source } = {}
	local glows: { { BasePart } } = {}
	local signId: string? = nil
	local pieces: { WeaponFxLook.Piece } = {}
	local clock = 0
	local stopped = false

	local function rootPart(): BasePart?
		local root = model:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root else nil
	end
	local function weaponPart(): BasePart?
		local weapon = model:FindFirstChild("VaelthornWeapon", true)
		return if weapon and weapon:IsA("BasePart") then weapon else nil
	end

	-- a particle of the texture `key` (a plain glowing ball without it), from the spare ones of that key when it can,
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
			local image, painted = imageOf(key)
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
				size = { 0.3, 0 },
				alpha = { 0, 1 },
				roll = 0,
				turn = 0,
				drag = 0,
				tint = WHITE,
				fade = nil,
				painted = painted,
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
		size: number | { number },
		alpha: { number },
		color2: Color3?,
		turn: number?,
		drag: number?
	): Mote?
		local m = mote(key, color, light, color2)
		if not m then
			return nil
		end
		keyOf[m] = key
		m.pos, m.vel, m.accel, m.life, m.alpha = at, vel, accel, math.max(0.05, life), alpha
		m.size = if type(size) == "number" then { size, 0 } else size
		m.roll = rng:NextNumber(0, math.pi * 2)
		m.turn = math.rad(turn or 0) * (if rng:NextNumber() < 0.5 then -1 else 1) * rng:NextNumber(0.3, 1)
		m.drag = drag or 0
		m.hold, m.turns = nil, nil
		return m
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
		spin: number,
		light: number?
	)
		local image = imageOf(key)
		if not image then
			return
		end
		local part = bare()
		part.Transparency = 1
		part.Size = Vector3.new(0.2, THIN, 0.2)
		local decal = Instance.new("Decal")
		decal.Face = Enum.NormalId.Top
		decal.Texture = image
		decal.Color3 = color:Lerp(WHITE, 0.15 * (light or 1)) -- a dark one (no light) stays dark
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

	-- the effect layers (Data/CosmeticStyles) ---------------------------------------------------------------
	local function colorsOf(def: any): (Color3, Color3)
		local c1 = Color3.fromHex(def.color)
		return c1, Color3.fromHex(def.color2 or def.color)
	end
	local moveRibbons = nil
	for _, kind in { "aura", "trail", "weapon" } do
		local id = equipped[kind]
		local def = if type(id) == "string" then Cosmetics.get(id) else nil
		local style = if not def or def.kind ~= kind
			then nil
			elseif kind == "weapon" then WeaponFxLook.styleOf(def.id)
			else CosmeticStyles.get(def.id, kind)
		if def and style then
			local c1, c2 = colorsOf(def)
			for _, l in style.layers do
				table.insert(if style.run then trails else sources, { layer = l, c1 = c1, c2 = c2, carry = 0 })
			end
			moveRibbons = moveRibbons or PreviewRibbons.make(folder, style, c1, c2)
			local weapon = weaponPart()
			if kind == "weapon" and weapon then
				glows = CosmeticLook.glowWeapon(weapon, def)
				signId, pieces = def.id, WeaponFxLook.build(def.id, "Sign")
				for _, piece in pieces do
					piece.root.Anchored = true
					for _, entry in piece.parts do
						entry.part.Anchored = true
					end
					piece.root.Parent = folder
				end
			end
		end
	end

	-- the worn light's pieces, anchored, with their halos and the streaks in place of the ribbons
	type Streak = { spec: CosmeticLights.Tail, part: Part, decal: Decal }
	type Shown = { spec: CosmeticLights.Halo, part: Part, decal: Decal }
	local floating: { { piece: CosmeticLights.Piece, built: LightLook.Built, halos: { Shown }, streaks: { Streak } } } =
		{}
	local function square(texture: string, color: string): (Part, Decal)
		local part = bare()
		part.Transparency = 1
		local decal = Instance.new("Decal")
		decal.Face = Enum.NormalId.Front
		decal.Texture = imageOf(texture) or ""
		decal.Color3 = Color3.fromHex(color)
		decal.Parent = part
		part.Parent = folder
		return part, decal
	end
	local lightDef = if type(equipped.light) == "string" then Cosmetics.get(equipped.light) else nil
	local light = if lightDef then CosmeticLights.get(lightDef.id) else nil
	if light then
		for i, built in LightLook.build((lightDef :: Cosmetics.Def).id) do
			local piece = light.pieces[i]
			local halos: { Shown } = {}
			for _, spec in (piece.halos or {}) :: { CosmeticLights.Halo } do
				local part, decal = square(spec.texture, spec.color)
				table.insert(halos, { spec = spec, part = part, decal = decal })
			end
			local streaks: { Streak } = {}
			for _, spec in (piece.tails or {}) :: { CosmeticLights.Tail } do
				local part, decal = square(CosmeticLights.PREVIEW_TAIL, spec.color)
				table.insert(streaks, { spec = spec, part = part, decal = decal })
			end
			built.centre.Anchored = true
			for _, entry in built.parts do
				entry.part.Anchored = true
			end
			built.centre.Parent = folder
			table.insert(floating, { piece = piece, built = built, halos = halos, streaks = streaks })
		end
	end

	-- a direction of a layer's particle: round its `dir` within its spread (any direction for "any")
	local function direction(l: CosmeticStyles.Layer, root: BasePart): Vector3
		if l.dir == "any" or l.spread >= 180 then
			return within(Vector3.yAxis, math.pi)
		end
		local axis = DIRS[l.dir]
			or (
				if l.dir == "back"
					then -root.CFrame.LookVector
					elseif l.dir == "right" then root.CFrame.RightVector
					else Vector3.yAxis
			)
		return within(axis, math.rad(l.spread))
	end

	-- one particle of a layer: where it is born (CosmeticStyles `at`) and how it moves; `at` overrides the place (the
	-- trail's path), `age` makes it born that many seconds ago
	local function spawn(source: Source, root: BasePart, place: Vector3?, age: number?)
		local l = source.layer
		local S = CosmeticStyles
		local cf = root.CFrame
		local at: Vector3
		local vel: Vector3
		local speed = if l.even then l.speed else rng:NextNumber(l.speed * 0.5, l.speed)
		if place then
			at, vel = place, direction(l, root) * speed
		elseif l.at == "shell" then
			local ring, span = l.ring or 1.6, l.span or { -2.8, 2.2 }
			local a = rng:NextNumber(0, math.pi * 2)
			local out = Vector3.new(math.cos(a), 0, math.sin(a))
			local deep = (l.deep or ring) / ring
			at = cf:PointToWorldSpace(
				Vector3.new(out.X, 0, out.Z * deep) * ring * rng:NextNumber(0.92, 1.05)
					+ Vector3.new(0, rng:NextNumber(span[1], span[2]), 0)
			)
			vel = cf:VectorToWorldSpace(out) * speed
		elseif l.at == "back" then
			at = cf:PointToWorldSpace(Vector3.new(S.BACK[1], S.BACK[2], S.BACK[3]))
			vel = direction(l, root) * speed
		elseif l.at == "above" then
			local r = l.ring or 1.6
			at = cf:PointToWorldSpace(Vector3.new(rng:NextNumber(-r, r), S.ABOVE, rng:NextNumber(-r, r)))
			vel = direction(l, root) * speed
		elseif l.at == "head" or l.at == "feet" then
			local y = if l.at == "head" then S.HEAD else S.FEET
			local r = l.ring or 0
			local a = rng:NextNumber(0, math.pi * 2)
			local d = if l.edge then r else r * math.sqrt(rng:NextNumber())
			at = cf:PointToWorldSpace(Vector3.new(math.cos(a) * d, y, math.sin(a) * d))
			vel = if r > 0 then Vector3.yAxis * speed else direction(l, root) * speed
		elseif l.at == "blade" then
			local weapon = weaponPart()
			if not weapon then
				return
			end
			local half = weapon.Size / 2
			at = weapon.CFrame:PointToWorldSpace(
				Vector3.new(
					rng:NextNumber(-half.X, half.X),
					rng:NextNumber(-half.Y, half.Y),
					rng:NextNumber(-half.Z, half.Z)
				)
			)
			local hold = if l.sign then WeaponFxLook.hold(weapon) else nil
			local heart = if hold and signId then WeaponFxLook.heart(signId, hold) else nil
			if heart then
				at = weapon.CFrame * heart
			end
			vel = direction(l, root) * speed
		else -- core
			local half = root.Size / 2
			at = cf:PointToWorldSpace(
				Vector3.new(
					rng:NextNumber(-half.X, half.X),
					rng:NextNumber(-half.Y, half.Y),
					rng:NextNumber(-half.Z, half.Z)
				)
			)
			vel = direction(l, root) * speed
		end
		local shift = l.shift
		if shift then
			at += cf:VectorToWorldSpace(Vector3.new(shift[1], shift[2], shift[3]))
		end
		local life = rng:NextNumber(l.life[1], l.life[2])
		local c1 = if l.tone then Color3.fromHex(l.tone) elseif l.color == 2 then source.c2 else source.c1
		if l.flat then
			-- lying on the ground (just over it, a little higher every one so they never flicker into each other)
			at = Vector3.new(
				at.X,
				cf.Position.Y + S.FEET + (if shift then shift[2] else 0) + 0.03 + rng:NextNumber(0, 0.03),
				at.Z
			)
			disc(
				at,
				CosmeticStyles.STILL[l.texture] or l.texture,
				c1,
				l.size[1] / 2,
				l.size[2] / 2,
				life,
				l.alpha[1],
				math.rad(l.spin or 0),
				l.light
			)
			return
		end
		local accel = Vector3.new(0, l.rise, 0)
		local vary = l.vary or 0
		local grow = rng:NextNumber(-vary, vary)
		local m = emit(
			l.texture,
			c1,
			l.light,
			at,
			vel,
			accel,
			life,
			if l.vary then { l.size[1] + grow, l.size[2] + grow } else l.size,
			l.alpha,
			if l.color == 3 or l.turns then source.c2 else nil,
			l.spin,
			l.drag
		)
		if m then
			m.hold, m.turns = l.hold, l.turns
			if l.tilt then
				m.roll = math.rad(rng:NextNumber(-l.tilt, l.tilt))
			end
		end
		if m and age and age > 0 then
			m.born = clock - math.min(age, m.life * 0.9)
			m.vel += accel * age
			m.pos += m.vel * age * 0.5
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
		local root = rootPart()
		if root and moveRibbons then
			moveRibbons(root, model:FindFirstChildOfClass("Humanoid"), clock, eye)
		end
		if root then
			for _, source in sources do
				local n, carry = PreviewFxPlan.count(source.carry, source.layer.rate, dt)
				source.carry = carry
				for _ = 1, n do
					spawn(source, root)
				end
			end
			-- the trail: the figure stands, so its particles come along a path behind it as if it had just run there
			for _, source in trails do
				local n, carry = PreviewFxPlan.count(source.carry, source.layer.rate, dt)
				source.carry = carry
				for _ = 1, n do
					local u = rng:NextNumber(0, 1)
					local x, z = PreviewFxPlan.trailPoint(u, clock)
					local place = root.CFrame:PointToWorldSpace(Vector3.new(x, CosmeticStyles.FEET + 0.25, z))
					spawn(source, root, place, u * source.layer.life[2] * 0.8)
				end
			end
		end
		for _, item in floating do
			if not root then
				break
			end
			local motion = item.piece.motion
			local base = root.CFrame
			local seen = base:PointToObjectSpace(eye)
			local cf = base * LightLook.pose(motion, clock, 0, 0, seen)
			item.built.centre.CFrame = cf
			for _, entry in item.built.parts do
				entry.part.CFrame = cf * entry.offset
			end
			local glow = LightMotion.glow(motion, clock)
			local stands = LightMotion.upright(cf.UpVector.Y)
			LightLook.glow(item.built.centre, glow, stands)
			for _, halo in item.halos do
				local spec = halo.spec
				local size, alpha = LightMotion.halo(
					spec.size,
					spec.alpha,
					spec.flare,
					spec.flash,
					if spec.upright then glow * stands else glow
				)
				local to = (eye - cf.Position).Unit
				halo.part.Size = Vector3.new(size, size, THIN)
				local facing = CFrame.lookAt(cf.Position + to * spec.toward, eye)
				halo.part.CFrame = facing + facing.UpVector * (spec.up or 0)
				halo.decal.Transparency = alpha
			end
			for k, streak in item.streaks do
				local spec = streak.spec
				local ax, ay, az, bx, by, bz, shown =
					LightMotion.streak(motion, spec.life, clock, k, spec.up, seen.X, seen.Y, seen.Z)
				-- from the flame's lick and in its line, like the ribbon it stands for
				local new, old = base * Vector3.new(ax, ay, az), base * Vector3.new(bx, by, bz)
				local along, middle = new - old, (new + old) / 2
				-- its width across the camera's view; flying at the camera it is seen end-on and fades out
				local to = eye - middle
				local across = along:Cross(to)
				local cover = shown * LightMotion.across(along.X, along.Y, along.Z, to.X, to.Y, to.Z)
				streak.decal.Transparency = 1 - cover * (1 - spec.alpha)
				if cover > 0.01 then
					-- the image's left edge (the +X side of the front face) is the ribbon's new, bright end
					streak.part.Size = Vector3.new(along.Magnitude, spec.width, THIN)
					local x, y = along.Unit, across.Unit
					streak.part.CFrame = CFrame.fromMatrix(middle, x, y, x:Cross(y))
				end
			end
		end
		-- the weapon's glow on its parts (a viewport solves no welds), pulsing as in the world
		for _, pair in glows do
			local copy, source = pair[1], pair[2]
			if copy.Parent then
				copy.CFrame = source.CFrame
				CosmeticLook.pulseGlow(copy, clock)
			end
		end
		local weapon = if #pieces > 0 then weaponPart() else nil
		local hold = if weapon then WeaponFxLook.hold(weapon) else nil
		local sign = if signId then WeaponFx.get(signId) else nil
		if weapon and hold and sign then
			local down = (weapon.CFrame * hold.frame):VectorToObjectSpace(-Vector3.yAxis)
			for i, piece in pieces do
				local pose =
					WeaponFxMotion.pose(sign, hold.seat, hold.long, i, clock, 0, nil, { down.X, down.Y, down.Z })
				local cf = weapon.CFrame * WeaponFxLook.cframe(hold, pose)
				piece.root.CFrame = cf
				WeaponFxLook.resize(piece, pose.size)
				WeaponFxLook.fade(piece, pose.fade)
				for _, entry in piece.parts do
					entry.part.CFrame = cf * CFrame.new(entry.offset.Position * pose.size) * entry.offset.Rotation
				end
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
				if m.drag > 0 then
					m.vel *= math.max(0, 1 - m.drag * HALF * dt)
				end
				m.pos += m.vel * dt
				m.roll += m.turn * dt
				local size, alpha = PreviewFxPlan.look(m.size, m.alpha, t, m.hold)
				local sz = math.max(0.01, size)
				local turns = m.turns
				local wide = if turns then sz * PreviewFxPlan.turned(turns, t) else sz
				m.part.Size = Vector3.new(wide, sz, THIN)
				local mix = if turns then flash(turns, t, m.painted) else t
				m.part.CFrame = CFrame.lookAt(m.pos, eye) * CFrame.Angles(0, 0, m.roll)
				local fade = m.fade
				local decal = m.decal
				if decal then
					decal.Transparency = alpha
					if fade then
						decal.Color3 = m.tint:Lerp(fade, mix)
					end
				else
					m.part.Transparency = alpha
					if fade then
						m.part.Color = m.tint:Lerp(fade, mix)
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
				local fadeIn = if t < 0.15 then 1 - t / 0.15 else 0
				local fade = if t > 0.6 then (t - 0.6) / 0.4 else 0
				d.decal.Transparency = d.alpha + (1 - d.alpha) * math.max(fade, fadeIn)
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
	end)

	return {
		stop = function()
			if stopped then
				return
			end
			stopped = true
			connection:Disconnect()
			for _, pair in glows do
				pair[1]:Destroy()
			end
			folder:Destroy()
		end,
		replay = function()
			nextBurst = clock
		end,
	}
end

return PreviewFx
