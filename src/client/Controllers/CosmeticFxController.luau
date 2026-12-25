--!strict
-- Owner 2026-12-12: the cosmetic effects that live on every client (Util/CosmeticLook builds them on the server):
--   * a trail (its hosts tagged CosmeticLook.RUN_TAG) emits only while its character runs: the root's flat speed over
--     Data/CosmeticStyles.RUN_SPEED ("only while running", never a bar behind a standing figure);
--   * a weapon effect's glowing copies and light (CosmeticLook.GLOW_TAG) flicker, breathe, beat or shift colour
--     (CosmeticLook.pulseGlow), each weapon on its own phase; every frame near the camera, less often beyond;
--   * the pieces of a worn light (Util/LightLook.TAG, 2026-12-22) circle, float or swing round their character: the C0 of
--     their weld from Logic/LightMotion at the server's time, so everyone sees the same moment (Config.WornLights: the
--     characters near the camera only, fewer and without tails on a phone or at low quality);
--   * the signature of a weapon effect (Util/WeaponFxLook.TAG, 2026-12-23) moves round its weapon by Logic/WeaponFxMotion,
--     which feels how the weapon is swung, and leaves round ribbons in a swing (Data/WeaponFx.MOVING: the nearest only); an
--     effect without a signature leaves one such ribbon (WeaponFxLook.RIBBON);
--   * an effect stays off until its texture has loaded (Vfx/TextureLoad.watch, 2026-12-24);
--   * the limit of the PointLights one player carries, the pet's among them (Logic/WornLights).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local CosmeticLights = require(ReplicatedStorage.Shared.Data.CosmeticLights)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local LightLook = require(ReplicatedStorage.Shared.Util.LightLook)
local LightMotion = require(ReplicatedStorage.Shared.Logic.LightMotion)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local State = require(script.Parent.Parent.UI.State)
local TextureLoad = require(script.Parent.Parent.Vfx.TextureLoad)
local WeaponFx = require(ReplicatedStorage.Shared.Data.WeaponFx)
local WeaponFxLook = require(ReplicatedStorage.Shared.Util.WeaponFxLook)
local WeaponFxMotion = require(ReplicatedStorage.Shared.Logic.WeaponFxMotion)
local WeaponWork = require(ReplicatedStorage.Shared.Logic.WeaponWork)
local WornLight = require(ReplicatedStorage.Shared.Util.WornLight)
local WornLights = require(ReplicatedStorage.Shared.Logic.WornLights)

local CosmeticFxController = {
	Name = "CosmeticFxController",
	Deps = {},
}

local CHECK = 0.1 -- seconds between the running checks
local LIMIT_CHECK = 0.5 -- seconds between the checks of the lights' limit
-- glowing weapons: studs from the camera within which they live every frame; to GLOW_OFF at every CHECK, not at all beyond
local GLOW_NEAR, GLOW_OFF = 90, 220
local SETTLE = 5 -- how fast a floating piece takes up a change of its character's run (share per second)

-- The root of the character a host part is welded to.
local function rootOf(part: Instance): BasePart?
	local model = part:FindFirstAncestorOfClass("Model")
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function setRunning(part: Instance, on: boolean)
	for _, child in part:GetChildren() do
		if child:IsA("ParticleEmitter") and child.Enabled ~= on and not (on and TextureLoad.held(child)) then
			child.Enabled = on
		end
	end
end

-- A phone or low quality: one light a player, no tails, fewer characters with moving pieces.
local function isLow(): boolean
	return Pool.isTouch() or State.Get({ "account", "settings", "quality" }) == "low"
end

local function limitLights()
	local byCarrier: { [Instance]: { PointLight } } = {}
	for _, item in CollectionService:GetTagged(WornLight.TAG) do
		local who = if item:IsA("PointLight") and item:IsDescendantOf(Workspace) then WornLight.carrier(item) else nil
		if who then
			local list = byCarrier[who]
			if not list then
				list = {}
				byCarrier[who] = list
			end
			table.insert(list, item :: PointLight)
		end
	end
	local max = if isLow() then Config.WornLights.maxLow else Config.WornLights.max
	for _, list in byCarrier do
		local slots = {}
		for i, light in list do
			slots[i] = light:GetAttribute(WornLight.SLOT)
		end
		for i, on in WornLights.pick(slots, max) do
			if list[i].Enabled ~= on then
				list[i].Enabled = on
			end
		end
	end
end

-- The glowing copies and lights by how far they are: `close` live every frame, `far` at every CHECK.
local function sortGlows(): ({ Instance }, { Instance })
	local close, far = {}, {}
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	for _, item in CollectionService:GetTagged(CosmeticLook.GLOW_TAG) do
		local part = if item:IsA("BasePart") then item else item:FindFirstAncestorWhichIsA("BasePart")
		if part and part:IsDescendantOf(Workspace) then
			local d = (part.Position - eye).Magnitude
			if d <= GLOW_NEAR then
				table.insert(close, item)
			elseif d <= GLOW_OFF then
				table.insert(far, item)
			end
		end
	end
	return close, far
end

-- `felt`, `ahead`: the run as a flying piece feels it (LightMotion.settle).
type Mover = { velocity: Vector3, felt: Vector3, ahead: Vector3, phase: number, seen: number }
-- The rope behind the start of a piece's ribbons in the world (LightMotion.rope) and how much of them shows.
type Ribbon = { rope: Vector3, shown: number, seen: number }
local ribbons: { [BasePart]: Ribbon } = setmetatable({}, { __mode = "k" }) :: any
local movers: { [BasePart]: Mover } = setmetatable({}, { __mode = "k" }) :: any
local glowing: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any

-- How much of a piece's ribbons shows: from the line they really drew in the world, the turns of the character included,
-- against the axis of the piece now.
local function ribbonShown(centre: BasePart, cf: CFrame, up: number, eye: Vector3, dt: number, frame: number): number
	local axis = cf.UpVector
	local tip = cf.Position + axis * up
	local ribbon = ribbons[centre]
	if not ribbon or ribbon.seen ~= frame - 1 then
		ribbons[centre] = { rope = tip, shown = 0, seen = frame }
		return 0
	end
	local old = ribbon.rope
	local rope = Vector3.new(LightMotion.rope(tip.X, tip.Y, tip.Z, old.X, old.Y, old.Z))
	local way, to = tip - rope, eye - tip
	local want = LightMotion.straight(axis.X, axis.Y, axis.Z, way.X, way.Y, way.Z)
		* LightMotion.across(way.X, way.Y, way.Z, to.X, to.Y, to.Z)
	local shown = LightMotion.show(ribbon.shown, want, dt)
	ribbon.rope, ribbon.shown, ribbon.seen = rope, shown, frame
	return shown
end

-- Moves the pieces of the worn lights near the camera for this frame (`frame` counts the frames).
local function moveLights(dt: number, frame: number, low: boolean)
	local pieces = CollectionService:GetTagged(LightLook.TAG)
	local camera = Workspace.CurrentCamera
	if #pieces == 0 or not camera then
		return
	end
	local eye = camera.CFrame.Position
	local now = Workspace:GetServerTimeNow()
	local left = if low then Config.WornLights.budgetLow else Config.WornLights.budget
	local skipped: { [BasePart]: boolean } = {}
	for _, centre in pieces do
		local seat = centre:FindFirstChild(LightLook.SEAT)
		local root = if seat and seat:IsA("Weld") then seat.Part0 else nil
		if not root or skipped[root] or not root:IsDescendantOf(Workspace) then
			continue
		end
		local id, index = centre:GetAttribute("LightId"), centre:GetAttribute("LightPiece")
		local light = if type(id) == "string" then CosmeticLights.get(id) else nil
		local piece = if light and type(index) == "number" then light.pieces[index] else nil
		if not piece then
			continue
		end
		local mover = movers[root]
		if not mover or mover.seen ~= frame then
			if left <= 0 or (root.Position - eye).Magnitude > Config.WornLights.radius then
				skipped[root] = true
				continue
			end
			left -= 1
			local v = root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
			if not mover then
				-- two players side by side never circle in step
				local player = Players:GetPlayerFromCharacter(root.Parent :: Instance)
				local phase = if player then (player.UserId % 97) * 1.7 else 0
				local fresh: Mover = { velocity = v, felt = v, ahead = v, phase = phase, seen = frame }
				mover = fresh
				movers[root] = fresh
			else
				mover.velocity = mover.velocity:Lerp(v, 1 - math.exp(-SETTLE * dt))
				local felt, ahead = mover.felt, mover.ahead
				local x, z, sx, sz = LightMotion.settle(felt.X, felt.Z, ahead.X, ahead.Z, v.X, v.Z, dt)
				mover.felt, mover.ahead = Vector3.new(x, 0, z), Vector3.new(sx, 0, sz)
				mover.seen = frame
			end
		end
		local m = mover :: Mover
		local t = now + m.phase
		local run = if piece.motion.reach then m.felt else m.velocity
		local pose = LightLook.pose(piece.motion, t, run.X, run.Z, root.CFrame:PointToObjectSpace(eye));
		(seat :: Weld).C0 = pose
		local glow = LightMotion.glow(piece.motion, t)
		if glow ~= 0 or glowing[centre] ~= 0 then
			glowing[centre] = glow
			LightLook.glow(centre, glow, LightMotion.upright(pose.UpVector.Y))
		end
		-- its ribbons: off on a weak device, faded out where they would break off the flame's line (a start, a stop, a turn
		-- of the character, the upright flame) and while it flies along the camera's axis
		if piece.tails then
			local shown = if low
				then 0
				else ribbonShown(centre, root.CFrame * pose, piece.tails[1].up or 0, eye, dt, frame)
			for _, tail in centre:GetChildren() do
				if tail:IsA("Trail") then
					if tail.Enabled == low and not TextureLoad.held(tail) then
						tail.Enabled = not low
					end
					if not low then
						LightLook.fadeTail(tail, shown)
					end
				end
			end
		end
	end
end

-- A ribbon of a swing: where its end has been (the newest first) and the curved beams through those places.
type Band = {
	piece: number?, -- nil: the weapon's own
	at: number, -- studs up the piece
	trim: boolean?, -- ends where the weapon turned back (Data/WeaponFx.Tail)
	width: number,
	alpha: number,
	points: { { number } },
	rim: Vector3?, -- a line on the outer rim of the weapon's own ribbon: from its middle to there, in the weapon's frame
	rims: { { number } }, -- ... in the world, for every point
	times: { number },
	beams: { Beam },
	shown: number,
	cut: boolean?, -- it went over the helmet: what it leaves next is not joined to what was before
}
-- A weapon with a signature (or, with `sign` nil, one that only leaves a ribbon): its pieces by number, its hold, and how it
-- is swung now.
type Signed = {
	id: string,
	sign: WeaponFx.Sign?,
	hold: WeaponFxLook.Hold,
	sheet: Vector3, -- where the weapon's own ribbon starts, in its frame
	pieces: { [number]: WeaponFxLook.Piece },
	free: { [number]: CFrame }, -- the weapon's frame when a loose piece left it
	bands: { Band },
	tip: Vector3?, -- last frame, from the character's root
	swing: number,
	way: Vector3, -- in the weapon's frame
	phase: number,
	dropped: boolean?, -- its ribbons are gone: it was out of the nearest ones
}
local signed: { [BasePart]: Signed } = setmetatable({}, { __mode = "k" }) :: any
local near: { BasePart } = {}
local phases = Random.new()

local function newBeam(color: Color3): Beam
	local terrain = Workspace.Terrain
	local beam = Instance.new("Beam")
	beam.Name = "WeaponRibbon"
	beam.Enabled = false
	beam.FaceCamera = true
	beam.Segments = WeaponFx.RIBBON.segments
	beam.LightEmission = WeaponFx.RIBBON.emission
	beam.LightInfluence = 0
	beam.Color = ColorSequence.new(color)
	local ends: { Attachment } = {}
	for i = 1, 2 do
		local a = Instance.new("Attachment")
		a.Name = "WeaponRibbon"
		a.Parent = terrain
		ends[i] = a
	end
	beam.Attachment0, beam.Attachment1 = ends[1], ends[2]
	beam.Parent = terrain
	return beam
end

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

-- The ribbons of the effect `id` on a weapon with this `seat`, their beams made at once; `sheet` = how wide the weapon's
-- own is here.
local function bandsOf(id: string, sign: WeaponFx.Sign?, seat: WeaponFx.Seat, sheet: number): { Band }
	local out: { Band } = {}
	local def = Cosmetics.get(id)
	local R = WeaponFx.RIBBON
	local function band(piece: number?, at: number, width: number, alpha: number, color: string, white: number?)
		local tone = Color3.fromHex(color):Lerp(Color3.new(1, 1, 1), white or 0)
		local beams = {}
		for i = 1, R.beams do
			beams[i] = newBeam(tone)
			beams[i].ZOffset = if white then 0.05 else 0 -- the line over the band it lies on
		end
		table.insert(out, {
			piece = piece,
			at = at,
			trim = if sign then sign.tail.trim else true,
			width = width,
			alpha = alpha,
			points = {},
			rims = {},
			times = {},
			beams = beams,
			shown = 0,
		})
	end
	if not sign then
		local style = CosmeticStyles.get(id, "weapon")
		local color = (style and style.swing) or (if def then def.color else "#FFFFFF")
		band(nil, 0, sheet, R.plain.alpha, color)
		local line = R.plain.line
		band(nil, 0, line.width, line.alpha, color, line.white)
		out[2].rim = vec(WeaponWork.rim(seat, sheet, line.width))
		return out
	end
	local tail = sign.tail
	local own = tail.sheet or (if def then def.color else tail.color)
	band(nil, 0, sheet, tail.sheetAlpha or R.sheet.alpha, own)
	local tails: { number } = sign.tails
	for _, i in tails do
		band(i, tail.at, tail.width, R.alpha, tail.color)
	end
	return out
end

local function dropBands(bands: { Band })
	for _, band in bands do
		for _, beam in band.beams do
			for _, a in { beam.Attachment0, beam.Attachment1 } :: { any } do
				a:Destroy()
			end
			beam:Destroy()
		end
		table.clear(band.beams)
		table.clear(band.points)
		table.clear(band.rims)
		table.clear(band.times)
		band.shown = 0
	end
end

-- X along the way of the ribbon: a beam's handles run along its attachments' X axes.
local function along(at: { number }, way: { number }): CFrame
	local x = vec(way)
	local other = if math.abs(x.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local z = x:Cross(other).Unit
	return CFrame.fromMatrix(vec(at), x, z:Cross(x), z)
end

-- Remembers where the ribbon's end is now (`place` nil: it leaves none), with the way to its outer rim, and lays its beams.
local function drawBand(band: Band, place: Vector3?, rim: Vector3, now: number)
	local R = WeaponFx.RIBBON
	local points, rims, times = band.points, band.rims, band.times
	while #times > 0 and now - times[#times] > R.life do
		table.remove(times)
		table.remove(points)
		table.remove(rims)
	end
	if place then
		if band.cut then
			table.clear(points)
			table.clear(rims)
			table.clear(times)
			band.cut = nil
		end
		table.insert(points, 1, { place.X, place.Y, place.Z })
		table.insert(rims, 1, { rim.X, rim.Y, rim.Z })
		table.insert(times, 1, now)
	elseif #times == 0 and band.shown == 0 then
		return
	end
	local ages = {}
	for i, at in times do
		ages[i] = now - at
	end
	local through, trim = points, band.trim
	if band.rim then
		through, ages = WeaponFxMotion.rim(points, rims, ages, R.life, trim)
		trim = false -- (cut already)
	end
	local bows = WeaponFxMotion.arc(through, ages, R.life, R.beams, trim)
	for i, bow in bows do
		local beam = band.beams[i]
		local a0, a1 = beam.Attachment0 :: Attachment, beam.Attachment1 :: Attachment
		a0.WorldCFrame, a1.WorldCFrame = along(bow.a, bow.da), along(bow.b, bow.db)
		beam.CurveSize0, beam.CurveSize1 = bow.reach, bow.reach
		local thin = if band.trim then 1 else 0.92
		beam.Width0, beam.Width1 = band.width * (1 - thin * bow.ua), band.width * (1 - thin * bow.ub)
		local cover = 1 - band.alpha
		beam.Transparency = NumberSequence.new(1 - cover * (1 - bow.ua), 1 - cover * (1 - bow.ub))
		beam.Enabled = true
	end
	for i = #bows + 1, band.shown do
		band.beams[i].Enabled = false
	end
	band.shown = #bows
end

-- The weapons whose signatures move and the ones that leave a ribbon now: of both the nearest ones to the camera.
local function pickSigned(low: boolean)
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local byWeapon: { [BasePart]: { Part } } = {}
	local plain: { [BasePart]: string } = {}
	for _, mark in CollectionService:GetTagged(WeaponFxLook.RIBBON) do
		local weapon, id = mark.Parent, mark:GetAttribute("FxId")
		if weapon and weapon:IsA("BasePart") and type(id) == "string" and weapon:IsDescendantOf(Workspace) then
			byWeapon[weapon], plain[weapon] = {}, id
		end
	end
	for _, root in CollectionService:GetTagged(WeaponFxLook.TAG) do
		local weapon = root.Parent
		if weapon and weapon:IsA("BasePart") and root:IsA("Part") and weapon:IsDescendantOf(Workspace) then
			local list = byWeapon[weapon] or {}
			byWeapon[weapon] = list
			table.insert(list, root)
		end
	end
	local before = near
	near = {}
	for weapon in byWeapon do
		if (weapon.Position - eye).Magnitude <= WeaponFx.MOVING.radius then
			table.insert(near, weapon)
		end
	end
	table.sort(near, function(a, b)
		return (a.Position - eye).Magnitude < (b.Position - eye).Magnitude
	end)
	local most = if low then WeaponFx.MOVING.countLow else WeaponFx.MOVING.count
	local signs, ribbons, kept = 0, 0, {}
	for _, weapon in near do
		if plain[weapon] then
			ribbons += 1
		else
			signs += 1
		end
		if (if plain[weapon] then ribbons else signs) <= most then
			table.insert(kept, weapon)
		end
	end
	near = kept
	for _, weapon in before do
		local old = signed[weapon]
		if old and not table.find(near, weapon) then
			dropBands(old.bands)
			old.dropped = true
		end
	end
	for i = #near, 1, -1 do
		local weapon = near[i]
		local roots = byWeapon[weapon]
		local old = signed[weapon]
		local id: any = plain[weapon] or roots[1]:GetAttribute("FxId")
		local sign = if plain[weapon] then nil else WeaponFx.get(id)
		-- (another effect put on, or pieces that came later: read them again)
		local fresh = not old or old.id ~= id or old.sign ~= sign or old.dropped == true
		for _, root in roots do
			local n = root:GetAttribute("FxPiece")
			fresh = fresh or (type(n) == "number" and (not old.pieces[n] or old.pieces[n].root ~= root))
		end
		if not fresh then
			continue
		end
		if old then
			dropBands(old.bands)
		end
		local hold = WeaponFxLook.hold(weapon)
		if type(id) ~= "string" or not hold then
			signed[weapon] = nil
			table.remove(near, i)
			continue
		end
		local sheet, wide =
			WeaponWork.sheet(hold.seat, (if sign then WeaponFx.RIBBON.sheet else WeaponFx.RIBBON.plain).width)
		local entry: Signed = {
			id = id,
			sign = sign,
			hold = hold,
			sheet = vec(sheet),
			pieces = {},
			free = {},
			bands = bandsOf(id, sign, hold.seat, wide),
			swing = 0,
			way = Vector3.zero,
			phase = if old then old.phase else phases:NextNumber(0, 60),
		}
		for _, root in roots do
			local n = root:GetAttribute("FxPiece")
			if type(n) == "number" then
				entry.pieces[n] = WeaponFxLook.read(root)
			end
		end
		signed[weapon] = entry
	end
end

local function moveSigned(dt: number, clock: number, low: boolean)
	for _, weapon in near do
		local s = signed[weapon]
		if not s or not weapon:IsDescendantOf(Workspace) then
			continue
		end
		local frame = weapon.CFrame * s.hold.frame
		local root = rootOf(weapon)
		local tip = frame * Vector3.new(0, s.hold.seat.to, 0) - (if root then root.Position else Vector3.zero)
		local last = s.tip
		s.tip = tip
		if last and dt > 1e-4 then
			local fly = (tip - last) / dt
			s.swing = WeaponFxMotion.swing(s.swing, fly.Magnitude, dt)
			if fly.Magnitude > WeaponFx.SWING.from then
				s.way = frame:VectorToObjectSpace(fly.Unit)
			end
		end
		local way = { s.way.X, s.way.Y, s.way.Z }
		local now = clock + s.phase
		local on = s.swing > WeaponFx.SWING.tails
		local ends: { [number]: Vector3 } = {}
		local sign = s.sign
		local fixed = if sign then WeaponFx.fixedOf(sign) else 0
		for i, piece in s.pieces do
			if not sign then
				break
			end
			local seat = piece.root:FindFirstChild(WeaponFxLook.SEAT)
			if not seat or not seat:IsA("Weld") then
				continue
			end
			local from = frame
			if i > fixed then
				-- a loose piece flies from where the weapon was when it left it
				if WeaponFxMotion.flying(sign, i - fixed, now) then
					from = s.free[i] or frame
					s.free[i] = from
				else
					s.free[i] = nil
				end
			end
			local down = from:VectorToObjectSpace(-Vector3.yAxis)
			local pose = WeaponFxMotion.pose(sign, s.hold.seat, i, now, s.swing, way, { down.X, down.Y, down.Z })
			local at = WeaponFxLook.cframe(s.hold, pose)
			if from ~= frame then
				at = weapon.CFrame:ToObjectSpace(from * s.hold.frame:Inverse()) * at
			end
			seat.C0 = at
			WeaponFxLook.resize(piece, pose.size)
			WeaponFxLook.fade(piece, pose.fade)
			if on then
				ends[i] = weapon.CFrame * at * (Vector3.new(sign.tail.across or 0, sign.tail.at, 0) * pose.size)
			end
		end
		for _, band in s.bands do
			local place: Vector3? = nil
			if on and band.piece then
				place = if low then nil else ends[band.piece]
			elseif on then
				place = frame * s.sheet
				if not sign and root and place then
					local at = root.CFrame:PointToObjectSpace(place)
					if WeaponWork.overHelmet(s.hold.seat, at.X, at.Y) then
						place, band.cut = nil, true
					end
				end
			end
			local rim = if band.rim then frame:VectorToWorldSpace(band.rim) else Vector3.zero
			drawBand(band, place, rim, clock)
		end
	end
end

function CosmeticFxController.Init(_registry) end

function CosmeticFxController.Start()
	TextureLoad.watch()
	local phase: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any
	local rng = Random.new()
	local clock = 0
	local untilCheck = 0
	local untilLimit = 0
	local frame = 0
	local low = false
	local closeGlows: { Instance }, farGlows: { Instance } = {}, {}
	local function pulse(list: { Instance })
		for _, item in list do
			local p = phase[item]
			if not p then
				-- the copies and the light of one weapon share a phase (the weapon's main part)
				local owner = item:FindFirstAncestor("VaelthornWeapon") or item.Parent or item
				p = phase[owner] or rng:NextNumber(0, 10)
				phase[owner], phase[item] = p, p
			end
			CosmeticLook.pulseGlow(item, clock + p)
		end
	end
	RunService.RenderStepped:Connect(function(dt: number)
		clock += dt
		pulse(closeGlows)
		untilLimit -= dt
		if untilLimit <= 0 then
			untilLimit = LIMIT_CHECK
			low = isLow()
			limitLights()
			pickSigned(low)
			closeGlows, farGlows = sortGlows()
		end
		moveSigned(dt, clock, low)
		frame += 1
		moveLights(dt, frame, low)
		untilCheck -= dt
		if untilCheck > 0 then
			return
		end
		untilCheck = CHECK
		pulse(farGlows)
		for _, part in CollectionService:GetTagged(CosmeticLook.RUN_TAG) do
			local root = rootOf(part)
			local v = if root then root.AssemblyLinearVelocity else Vector3.zero
			setRunning(part, Vector3.new(v.X, 0, v.Z).Magnitude > CosmeticStyles.RUN_SPEED)
		end
	end)
end

return CosmeticFxController
