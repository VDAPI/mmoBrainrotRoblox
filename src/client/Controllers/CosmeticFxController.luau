--!strict
-- Owner 2026-12-12: the cosmetic effects that live on every client (Util/CosmeticLook builds them on the server):
--   * a trail (its hosts tagged CosmeticLook.RUN_TAG) emits only while its character runs: the root's flat speed over
--     Data/CosmeticStyles.RUN_SPEED ("only while running", never a bar behind a standing figure);
--   * a weapon effect's glowing copies and light (CosmeticLook.GLOW_TAG) flicker, breathe, beat or shift colour
--     (CosmeticLook.pulseGlow), each weapon on its own phase;
--   * the pieces of a worn light (Util/LightLook.TAG, 2026-12-22) circle, float or swing round their character: the C0 of
--     their weld from Logic/LightMotion at the server's time, so everyone sees the same moment (Config.WornLights: the
--     characters near the camera only, fewer and without tails on a phone or at low quality);
--   * the signature of a weapon effect (Util/WeaponFxLook.TAG, 2026-12-23) moves round its weapon by Logic/WeaponFxMotion,
--     which feels how the weapon is swung, and leaves its ribbons in a swing (Data/WeaponFx.MOVING: the nearest only);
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
local LightLook = require(ReplicatedStorage.Shared.Util.LightLook)
local LightMotion = require(ReplicatedStorage.Shared.Logic.LightMotion)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local State = require(script.Parent.Parent.UI.State)
local WeaponFx = require(ReplicatedStorage.Shared.Data.WeaponFx)
local WeaponFxLook = require(ReplicatedStorage.Shared.Util.WeaponFxLook)
local WeaponFxMotion = require(ReplicatedStorage.Shared.Logic.WeaponFxMotion)
local WornLight = require(ReplicatedStorage.Shared.Util.WornLight)
local WornLights = require(ReplicatedStorage.Shared.Logic.WornLights)

local CosmeticFxController = {
	Name = "CosmeticFxController",
	Deps = {},
}

local CHECK = 0.1 -- seconds between the running checks
local LIMIT_CHECK = 0.5 -- seconds between the checks of the lights' limit
local SETTLE = 5 -- how fast a floating piece takes up a change of its character's run (share per second)

-- The root of the character a host part is welded to.
local function rootOf(part: Instance): BasePart?
	local model = part:FindFirstAncestorOfClass("Model")
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function setRunning(part: Instance, on: boolean)
	for _, child in part:GetChildren() do
		if child:IsA("ParticleEmitter") and child.Enabled ~= on then
			child.Enabled = on
		end
	end
end

-- A phone or low quality: one light a player, no tails, fewer characters with moving pieces.
local function isLow(): boolean
	return Pool.isTouch() or State.Get({ "account", "settings", "quality" }) == "low"
end

-- The character that carries `item`: the one a pet belongs to (OwnerId on its model), else the model with a root over it
-- (a weapon's own model is skipped).
local function carrier(item: Instance): Instance?
	local at = item.Parent
	while at and at ~= Workspace do
		if at:IsA("Model") then
			local owner = at:GetAttribute("OwnerId")
			if type(owner) == "number" then
				local player = Players:GetPlayerByUserId(owner)
				return if player and player.Character then player.Character else at
			elseif at:FindFirstChild("HumanoidRootPart") then
				return at
			end
		end
		at = at.Parent
	end
	return nil
end

local function limitLights()
	local byCarrier: { [Instance]: { PointLight } } = {}
	for _, item in CollectionService:GetTagged(WornLight.TAG) do
		local who = if item:IsA("PointLight") and item:IsDescendantOf(Workspace) then carrier(item) else nil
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
					if tail.Enabled == low then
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

-- A weapon with a signature: its pieces by number, its hold, and how it is swung now.
type Signed = {
	id: string,
	hold: WeaponFxLook.Hold,
	pieces: { [number]: WeaponFxLook.Piece },
	tails: { Trail },
	tip: Vector3?, -- last frame, from the character's root
	swing: number,
	way: Vector3, -- in the weapon's frame
	phase: number,
}
local signed: { [BasePart]: Signed } = setmetatable({}, { __mode = "k" }) :: any
local near: { BasePart } = {}
local phases = Random.new()

-- The weapons whose signatures move now: the nearest ones to the camera.
local function pickSigned(low: boolean)
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local byWeapon: { [BasePart]: { Part } } = {}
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
	for i = #near, (if low then WeaponFx.MOVING.countLow else WeaponFx.MOVING.count) + 1, -1 do
		table.remove(near, i)
	end
	for _, weapon in before do
		local old = signed[weapon]
		if old and not table.find(near, weapon) then
			for _, tail in old.tails do
				tail.Enabled = false
			end
		end
	end
	for i = #near, 1, -1 do
		local weapon = near[i]
		local roots = byWeapon[weapon]
		local old = signed[weapon]
		local id = roots[1]:GetAttribute("FxId")
		-- (another effect put on, or pieces that came later: read them again)
		local fresh = not old or old.id ~= id
		for _, root in roots do
			local n = root:GetAttribute("FxPiece")
			fresh = fresh or (type(n) == "number" and (not old.pieces[n] or old.pieces[n].root ~= root))
		end
		if not fresh then
			continue
		end
		local hold = WeaponFxLook.hold(weapon)
		if type(id) ~= "string" or not hold then
			signed[weapon] = nil
			table.remove(near, i)
			continue
		end
		local entry: Signed = {
			id = id,
			hold = hold,
			pieces = {},
			tails = {},
			swing = 0,
			way = Vector3.zero,
			phase = if old then old.phase else phases:NextNumber(0, 60),
		}
		for _, root in roots do
			local n = root:GetAttribute("FxPiece")
			if type(n) == "number" then
				entry.pieces[n] = WeaponFxLook.read(root)
			end
			for _, child in root:GetChildren() do
				if child:IsA("Trail") then
					table.insert(entry.tails, child)
				end
			end
		end
		signed[weapon] = entry
	end
end

local function moveSigned(dt: number, clock: number, low: boolean)
	for _, weapon in near do
		local s = signed[weapon]
		local sign = if s then WeaponFx.get(s.id) else nil
		if not s or not sign or not weapon:IsDescendantOf(Workspace) then
			continue
		end
		local frame = weapon.CFrame * s.hold.frame
		local root = rootOf(weapon)
		local tip = frame * Vector3.new(0, s.hold.long, 0) - (if root then root.Position else Vector3.zero)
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
		for i, piece in s.pieces do
			local seat = piece.root:FindFirstChild(WeaponFxLook.SEAT)
			if seat and seat:IsA("Weld") then
				local pose = WeaponFxMotion.pose(sign, s.hold.seat, s.hold.long, i, clock + s.phase, s.swing, way)
				seat.C0 = WeaponFxLook.cframe(s.hold, pose)
				WeaponFxLook.resize(piece, pose.size)
			end
		end
		local on = not low and s.swing > WeaponFx.SWING.tails
		for _, tail in s.tails do
			if tail.Enabled ~= on then
				tail.Enabled = on
			end
		end
	end
end

function CosmeticFxController.Init(_registry) end

function CosmeticFxController.Start()
	local phase: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any
	local rng = Random.new()
	local clock = 0
	local untilCheck = 0
	local untilLimit = 0
	local frame = 0
	local low = false
	RunService.RenderStepped:Connect(function(dt: number)
		clock += dt
		for _, item in CollectionService:GetTagged(CosmeticLook.GLOW_TAG) do
			-- the copies and the light of one weapon share a phase (the weapon's main part)
			local key = item.Parent or item
			local p = phase[key]
			if not p then
				p = rng:NextNumber(0, 10)
				phase[key] = p
			end
			CosmeticLook.pulseGlow(item, clock + p)
		end
		untilLimit -= dt
		if untilLimit <= 0 then
			untilLimit = LIMIT_CHECK
			low = isLow()
			limitLights()
			pickSigned(low)
		end
		moveSigned(dt, clock, low)
		frame += 1
		moveLights(dt, frame, low)
		untilCheck -= dt
		if untilCheck > 0 then
			return
		end
		untilCheck = CHECK
		for _, part in CollectionService:GetTagged(CosmeticLook.RUN_TAG) do
			local root = rootOf(part)
			local v = if root then root.AssemblyLinearVelocity else Vector3.zero
			setRunning(part, Vector3.new(v.X, 0, v.Z).Magnitude > CosmeticStyles.RUN_SPEED)
		end
	end)
end

return CosmeticFxController
