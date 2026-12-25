--!nocheck
-- Skill effect film, step 1 (README.md): casts a skill with the game's REAL effect code on an artificial clock and
-- records everything it shows. mock.luau stands in for the engine; Controllers/VfxController plays the skill from the
-- same "SkillFx" events the server sends (the event lists below follow server/Skills/Types/* and SkillService), the
-- figure moves by Data/SkillMotions through Logic/SkillPose like Controllers/AnimationController.
--   lune run tools/vfx/film/dump.luau OUT_DIR [--dist N] [--hits N] [--rank N] [--low] [--extras] [--weapon type]
--       [--motion file.luau] [--seed N] [--el element|none] [--party N] [--window] -- id [id...]
-- Writes OUT_DIR/<id>.rec.json per skill (read by render.mjs). One Lune process films one skill at a time with a fresh
-- pool, so nothing leaks from one skill into the next: film.sh runs one process per skill.

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local M = require("./mock")

local Vector3, CFrame, Color3 = roblox.Vector3, M.CFrame, roblox.Color3
local Enum = roblox.Enum

local STEP = 1 / 60 -- the game's frame
local EVERY = 2 -- the film keeps every second frame: 30 fps
local MAX_SECONDS = 70 -- hard stop of the simulation
local PRE = 0.25 -- seconds of standing before the cast
local LASTING = 6 -- a buff or aura longer than this is played this long (--full: its real time)
local QUIET = 0.6 -- the film ends this long after the last thing seen

-- Arguments -----------------------------------------------------------------------------------------------------

local outDir = process.args[1]
local opt = { rank = 1, seed = 1 }
local ids = {}
do
	local i = 2
	local rest = false
	while i <= #process.args do
		local a = process.args[i]
		if a == "--" then
			rest = true
		elseif rest then
			table.insert(ids, a)
		elseif a == "--low" or a == "--extras" or a == "--ally" or a == "--full" or a == "--window" then
			opt[string.sub(a, 3)] = true
		elseif string.sub(a, 1, 2) == "--" then
			i += 1
			local v = process.args[i]
			opt[string.sub(a, 3)] = tonumber(v) or v
		else
			table.insert(ids, a)
		end
		i += 1
	end
end

-- Shared data ---------------------------------------------------------------------------------------------------

local SkillMotions = require("../../../src/shared/Data/SkillMotions")
local SkillPose = require("../../../src/shared/Logic/SkillPose")
local SkillData = require("../../../src/shared/Data/Skills")
local Skills = require("../../../src/shared/Logic/Skills")
local SkillVfx = require("../../../src/shared/Data/SkillVfx")
local SkillPools = require("../../../src/shared/Data/SkillPools")
local SkillGeom = require("../../../src/shared/Logic/SkillGeom")
local AttackMotions = require("../../../src/shared/Data/AttackMotions")
local HandFit = require("../../../src/shared/Logic/HandFit")
local TwoHands = require("../../../src/shared/Logic/TwoHands")
local WeaponLooks = require("../../../src/shared/Data/WeaponLooks")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")
local EffectStack = require("../../../src/shared/Logic/EffectStack")
local Config = require("../../../src/shared/Config")

local keyOfTexture = {}
for key, def in VfxTextures.list do
	if def.id ~= "" and not keyOfTexture[def.id] then
		keyOfTexture[def.id] = def.file
	end
end

-- the weapon a skill is cast with: its pool's first main weapon; Mages a staff (as tools/anim/film)
local weaponOf, poolOf = {}, {}
for cls, def in SkillPools.byClass do
	local default
	for _, pool in def.pools do
		local main = if cls == "Mage" then "staff" else pool.weapon.main[1]
		if pool.id == def.defaultPool then
			default = main
		end
		for _, id in pool.plan do
			weaponOf[id] = main
			poolOf[id] = pool.id
		end
	end
	for _, s in SkillData.byClass[cls] do
		if not weaponOf[s.id] then
			weaponOf[s.id] = default
			poolOf[s.id] = "common"
		end
	end
end

-- Figures -------------------------------------------------------------------------------------------------------

-- Body B (tools/anim/film/kin.py): joint pivots in the character's frame, origin at the hips, soles at -2.22.
local HIP = 2.22
local ROOT_UP = 1 -- HumanoidRootPart above the hips
local PIVOT = {
	root = Vector3.new(0, 0, 0),
	waist = Vector3.new(0, 0.46, 0),
	neck = Vector3.new(0, 1.86, 0),
	rShoulder = Vector3.new(0.95, 1.37, 0),
	rElbow = Vector3.new(0.96, 0.8, 0),
	rWrist = Vector3.new(0.96, 0.08, 0),
	lShoulder = Vector3.new(-0.95, 1.37, 0),
	lElbow = Vector3.new(-0.96, 0.8, 0),
	lWrist = Vector3.new(-0.96, 0.08, 0),
	rHip = Vector3.new(0.34, -0.03, 0),
	rKnee = Vector3.new(0.34, -1.02, 0),
	lHip = Vector3.new(-0.34, -0.03, 0),
	lKnee = Vector3.new(-0.34, -1.02, 0),
}
-- part, joint, parent part, centre at rest, size, colour
local PARTS = {
	{ "LowerTorso", "root", nil, { 0, 0.2, 0 }, { 1.3, 0.62, 0.86 }, "pants" },
	{ "UpperTorso", "waist", "LowerTorso", { 0, 1.14, 0 }, { 1.5, 1.42, 0.92 }, "shirt" },
	{ "Head", "neck", "UpperTorso", { 0, 2.42, 0 }, { 1.16, 1.14, 1.1 }, "skin" },
	{ "RightUpperArm", "rShoulder", "UpperTorso", { 0.96, 1.16, 0 }, { 0.48, 0.92, 0.5 }, "shirt" },
	{ "RightLowerArm", "rElbow", "RightUpperArm", { 0.96, 0.44, 0 }, { 0.44, 0.84, 0.46 }, "skin" },
	{ "RightHand", "rWrist", "RightLowerArm", { 0.96, -0.12, 0 }, { 0.42, 0.42, 0.46 }, "skin" },
	{ "LeftUpperArm", "lShoulder", "UpperTorso", { -0.96, 1.16, 0 }, { 0.48, 0.92, 0.5 }, "shirt" },
	{ "LeftLowerArm", "lElbow", "LeftUpperArm", { -0.96, 0.44, 0 }, { 0.44, 0.84, 0.46 }, "skin" },
	{ "LeftHand", "lWrist", "LeftLowerArm", { -0.96, -0.12, 0 }, { 0.42, 0.42, 0.46 }, "skin" },
	{ "RightUpperLeg", "rHip", "LowerTorso", { 0.34, -0.5, 0 }, { 0.6, 1.1, 0.62 }, "pants" },
	{ "RightLowerLeg", "rKnee", "RightUpperLeg", { 0.34, -1.45, 0 }, { 0.54, 1.0, 0.56 }, "pants" },
	{ "RightFoot", nil, "RightLowerLeg", { 0.34, -2.07, -0.1 }, { 0.54, 0.3, 0.84 }, "boots" },
	{ "LeftUpperLeg", "lHip", "LowerTorso", { -0.34, -0.5, 0 }, { 0.6, 1.1, 0.62 }, "pants" },
	{ "LeftLowerLeg", "lKnee", "LeftUpperLeg", { -0.34, -1.45, 0 }, { 0.54, 1.0, 0.56 }, "pants" },
	{ "LeftFoot", nil, "LeftLowerLeg", { -0.34, -2.07, -0.1 }, { 0.54, 0.3, 0.84 }, "boots" },
}
local LOOKS = {
	Warrior = { shirt = "#9A4038", pants = "#3A3A44", skin = "#D9A57E", boots = "#4A3528" },
	Hunter = { shirt = "#5F8A4C", pants = "#54422F", skin = "#D9A57E", boots = "#3E2E22" },
	Cleric = { shirt = "#D8C99C", pants = "#8C8470", skin = "#D9A57E", boots = "#5A4632" },
	Mage = { shirt = "#4A62AE", pants = "#2F3A66", skin = "#D9A57E", boots = "#3A2F4A" },
	ally = { shirt = "#7C8AA0", pants = "#4A5262", skin = "#CF9A74", boots = "#3A3230" },
	dummy = { shirt = "#8C6A44", pants = "#7A5B3A", skin = "#A8865C", boots = "#5C452C" },
}

local function v3(t)
	return Vector3.new(t[1], t[2], t[3])
end

local function jointCFrame(joint, v)
	local x, y, z = v[1] or 0, v[2] or 0, v[3] or 0
	local q
	if joint == "rKnee" or joint == "lKnee" then
		q = CFrame.fromEulerAnglesYXZ(math.rad(-x), 0, 0)
	else
		q = CFrame.fromEulerAnglesYXZ(math.rad(x), math.rad(y), math.rad(z))
	end
	if joint == "root" then
		q = CFrame.new(0, v[4] or 0, -(v[5] or 0)) * q
	end
	local p = PIVOT[joint]
	return CFrame.new(p) * q * CFrame.new(-p)
end

local figures = {}

local function figure(name, lookName, at, face, parent, entityId)
	local model = M.new("Model", name)
	local root = M.new("Part", "HumanoidRootPart")
	root.Size = Vector3.new(2, 2, 1)
	root.Transparency = 1
	root.Anchored = true
	rawset(root, "_kind", "world")
	root.Parent = model
	model.PrimaryPart = root
	local humanoid = M.new("Humanoid", "Humanoid")
	humanoid.HipHeight = HIP
	humanoid.Parent = model
	local look = LOOKS[lookName]
	local parts = {}
	for _, spec in PARTS do
		local p = M.new("Part", spec[1])
		p.Size = v3(spec[5])
		p.Color = Color3.fromHex(look[spec[6]])
		p.Anchored = true
		rawset(p, "_kind", "world")
		p.Parent = model
		parts[spec[1]] = p
	end
	model:SetAttribute("EntityId", entityId)
	model.Parent = parent
	local f = {
		name = name,
		model = model,
		root = root,
		parts = parts,
		base = CFrame.lookAt(at, Vector3.new(face.X, at.Y, face.Z)),
		weapons = {},
		look = lookName,
	}
	table.insert(figures, f)
	return f
end

local function weaponLook(kind)
	return WeaponLooks.list[kind] or WeaponLooks.list.sword1h
end

local AXES = {
	["+X"] = Vector3.new(1, 0, 0),
	["-X"] = Vector3.new(-1, 0, 0),
	["+Y"] = Vector3.new(0, 1, 0),
	["-Y"] = Vector3.new(0, -1, 0),
	["+Z"] = Vector3.new(0, 0, 1),
	["-Z"] = Vector3.new(0, 0, -1),
}

-- A held weapon: the part the effects ask for (VaelthornWeapon with its grip and tip) and the looks the film draws.
local function hold(f, kind, main)
	local look = weaponLook(kind)
	local side = if look.hand == "left" then "l" else "r"
	local mount = WeaponLooks.MOUNTS[kind]
	local asset = WeaponLooks.assets[kind .. "_10"] or WeaponLooks.assets[kind .. "_1"]
	local length = if asset then asset.length * (1 - asset.grip) else 2
	local w = { kind = kind, side = side, pieces = {} }
	for _, piece in look.pieces do
		local color = if piece.color == "rarity" then "#6FB7FF" else piece.color
		local rot = piece.rot or piece.turn or { 0, 0, 0 }
		table.insert(w.pieces, {
			size = piece.size,
			offset = CFrame.new(v3(piece.pos))
				* CFrame.fromOrientation(math.rad(rot[1] or 0), math.rad(rot[2] or 0), math.rad(rot[3] or 0)),
			color = color,
			glow = piece.material == "Neon",
			shape = piece.shape or "Block",
		})
	end
	if main then
		local part = M.new("Part", "VaelthornWeapon")
		part.Size = Vector3.new(0.4, 0.4, 0.4)
		part.Anchored = true
		part.Transparency = 1
		rawset(part, "_kind", "world")
		part:SetAttribute("WeaponType", kind)
		local grip = M.new("Attachment", "VaelthornGrip")
		grip.Parent = part
		local tip = M.new("Attachment", "VaelthornTip")
		tip.Position = AXES[if mount then mount.y else "-Z"] * length
		tip.Parent = part
		part.Parent = f.model
		w.part = part
	end
	table.insert(f.weapons, w)
end

local GRIP = { r = Vector3.new(0.96, -0.29, -0.01), l = Vector3.new(-0.96, -0.29, -0.01) }

local playing = {} -- [model] = { motion, start, loopUntil, frozenAt, line }

local function place(f, pose)
	f.root.CFrame = f.base
	for _, w in f.weapons do
		-- the hand round the handle as in the game (the class's skills say what the wrist angles point)
		local own = if w.part then playing[f.model] else nil
		pose = TwoHands.fit(pose, w.kind, nil, if own then own.line else nil)
	end
	local hips = f.base * CFrame.new(0, -ROOT_UP, 0)
	local world = {}
	for _, spec in PARTS do
		local base = if spec[3] then world[spec[3]] else hips
		local joint = spec[2]
		if joint and pose[joint] then
			base = base * jointCFrame(joint, pose[joint])
		end
		world[spec[1]] = base
		f.parts[spec[1]].CFrame = base * CFrame.new(v3(spec[4]))
	end
	for _, w in f.weapons do
		w.cf = world[if w.side == "l" then "LeftHand" else "RightHand"]
			* CFrame.new(GRIP[w.side])
			* CFrame.Angles(math.rad(WeaponLooks.MOUNTS[w.kind].fist or 0), 0, 0)
		if w.part then
			w.part.CFrame = w.cf
		end
	end
end

-- Animation (Controllers/AnimationController, Vfx/Library.weaponTrail ask for these) ----------------------------------

local motionFile = nil
if type(opt.motion) == "string" then
	motionFile = require("../../../" .. string.gsub(opt.motion, "%.luau$", ""))
end
local AnimationController = {}
function AnimationController.Skill(model, skillId, loopUntil, ctx)
	local base = motionFile or SkillMotions.get(skillId)
	if not base then
		return nil
	end
	local motion = base
	if base.variants then
		local weapon = model:FindFirstChild("VaelthornWeapon")
		local kind = if weapon then weapon:GetAttribute("WeaponType") else nil
		motion = SkillPose.pick(base, {
			weapon = if kind then AttackMotions.byWeapon[kind] else nil,
			hits = ctx and ctx.hits,
			move = ctx and ctx.move,
		})
	end
	playing[model] = {
		motion = motion,
		start = M.now,
		loopUntil = loopUntil,
		line = HandFit.skillLine((SkillData.get(skillId) or {}).class),
	}
	return motion
end
function AnimationController.StopSkill(model)
	playing[model] = nil
end
function AnimationController.Hitstop(model, seconds)
	local play = playing[model]
	if play and not play.frozenAt then
		play.frozenAt = M.now
		M.task.delay(seconds, function()
			if playing[model] == play and play.frozenAt then
				play.start += M.now - play.frozenAt
				play.frozenAt = nil
			end
		end)
	end
end

local function restPose(f)
	for _, w in f.weapons do
		local rest = w.part and WeaponLooks.restOf(w.kind)
		if rest then
			return WeaponLooks.REST_POSES[rest]
		end
	end
	return nil
end

local function animate(f)
	local rest = restPose(f)
	local pose = {}
	local play = playing[f.model]
	if play then
		local t = (play.frozenAt or M.now) - play.start
		local sampled, weight, done = SkillPose.sample(play.motion, t, { loopUntil = play.loopUntil })
		if done then
			playing[f.model] = nil
		else
			for joint, v in sampled do
				local scaled = {}
				for i, x in v do
					scaled[i] = x * weight
				end
				pose[joint] = scaled
			end
			if rest then
				pose = SkillPose.withGrip(pose, weight, rest, 1)
				for joint, v in rest do
					pose[joint] = pose[joint] or v
				end
			end
			place(f, pose)
			return
		end
	end
	pose = if rest then table.clone(rest) else {}
	if f.struck then
		-- a struck body leans back and springs up again (the film's own simple reaction)
		local t = M.now - f.struck
		if t < 0.45 then
			local k = if t < 0.06 then t / 0.06 else 1 - (t - 0.06) / 0.39
			pose.waist = { 16 * k, 0, 0 }
			pose.root = { 7 * k, 0, 0, 0, -0.25 * k }
			pose.neck = { 12 * k, 0, 0 }
			pose.rShoulder = { 8 * k, 0, 24 * k }
			pose.lShoulder = { 8 * k, 0, -24 * k }
		end
	end
	place(f, pose)
end

-- Stand-ins for the modules that need the game around them ------------------------------------------------------------

local sounds = {}
local Sfx = require("../../../src/shared/Data/Sfx")
local SfxController = {
	WhoOf = function()
		return "own"
	end,
	Play = function(key, where)
		local at = if M.isInstance(where) then where:GetPivot().Position else where
		table.insert(sounds, {
			t = M.now - M.START - PRE,
			key = key,
			playable = Sfx.playable(key) == true,
			at = at and { at.X, at.Y, at.Z },
		})
	end,
}

local handlers = {}
M.stubs["src/shared/Net"] = {
	On = function(name, fn)
		handlers[name] = fn
	end,
	Send = function() end,
	Invoke = function() end,
}
local settings = { quality = if opt.low then "low" else "high", shake = 1 }
M.stubs["src/client/UI/State"] = {
	Get = function(path)
		if path[1] == "account" and path[2] == "settings" then
			return settings[path[3]]
		end
		return nil
	end,
	Value = function()
		return {}
	end,
}
M.stubs["src/shared/Util/Locale"] = {
	T = function(key)
		return key
	end,
}

-- Recording -----------------------------------------------------------------------------------------------------

local function round(x, n)
	local k = 10 ^ (n or 3)
	return math.round(x * k) / k
end
local function num(x)
	return if x ~= x or math.abs(x) > 1e7 then 0 else round(x, 4)
end
local function vec(v)
	return { num(v.X), num(v.Y), num(v.Z) }
end
local function col(c)
	return { round(c.R), round(c.G), round(c.B) }
end
local function cfa(cf)
	local c = { cf:GetComponents() }
	for i, x in c do
		c[i] = num(x)
	end
	return c
end
local function nseq(s)
	local out = {}
	for _, k in s.Keypoints do
		table.insert(out, { round(k.Time, 4), round(k.Value, 4), round(k.Envelope, 4) })
	end
	return out
end
local function cseq(s)
	local out = {}
	for _, k in s.Keypoints do
		table.insert(out, { round(k.Time, 4), round(k.Value.R), round(k.Value.G), round(k.Value.B) })
	end
	return out
end
local function range(r)
	return { num(r.Min), num(r.Max) }
end
local unknownTextures = {}
local function tex(id)
	if id == nil or id == "" then
		return ""
	end
	local file = keyOfTexture[id]
	if file then
		return file
	elseif string.find(id, "sparkles_main", 1, true) then
		return "@sparkle"
	end
	unknownTextures[id] = true
	return "@sparkle"
end

local rec -- the film being recorded

local FLIP = { Grid2x2 = 2, Grid4x4 = 4, Grid8x8 = 8 }
local styleIds, styleKeys = {}, {}
local function emitterStyle(e)
	local layout = FLIP[e.FlipbookLayout.Name] or 0
	local style = {
		tex = tex(e.Texture),
		color = cseq(e.Color),
		size = nseq(e.Size),
		alpha = nseq(e.Transparency),
		squash = nseq(e.Squash),
		life = range(e.Lifetime),
		speed = range(e.Speed),
		spread = { num(e.SpreadAngle.X), num(e.SpreadAngle.Y) },
		accel = vec(e.Acceleration),
		drag = num(e.Drag),
		rot = range(e.Rotation),
		spin = range(e.RotSpeed),
		dir = e.EmissionDirection.Name,
		orient = e.Orientation.Name,
		shape = e.Shape.Name,
		surface = e.ShapeStyle.Name == "Surface",
		inout = e.ShapeInOut.Name,
		partial = num(e.ShapePartial),
		le = num(e.LightEmission),
		li = num(e.LightInfluence),
		bright = num(e.Brightness),
		z = num(e.ZOffset),
		locked = e.LockedToPart,
		grid = layout,
		mode = e.FlipbookMode.Name,
		fps = range(e.FlipbookFramerate),
		startRandom = e.FlipbookStartRandom,
	}
	local key = serde.encode("json", style)
	local id = styleIds[key]
	if not id then
		table.insert(styleKeys, style)
		id = #styleKeys - 1
		styleIds[key] = id
	end
	return id
end

local function filmTime()
	return round(M.now - M.START - PRE, 4)
end

local function emitterFrame(e)
	local parent = e._parent
	if not parent then
		return nil, nil
	end
	local cf = M.worldCFrame(parent)
	local size = if parent._info.supers.BasePart then parent.Size else Vector3.zero
	return cf, size
end

M.emitHook = function(e, count)
	if not rec or not M.inWorld(e) then
		return
	end
	local cf, size = emitterFrame(e)
	table.insert(
		rec.emits,
		{ t = filmTime(), e = e._id, s = emitterStyle(e), n = math.floor(count), cf = cfa(cf), size = vec(size) }
	)
	rec.touched[e._id] = true
end
M.clearHook = function(e)
	if rec and rec.touched[e._id] then
		table.insert(rec.clears, { t = filmTime(), e = e._id, n = #rec.emits })
	end
end

local MATERIALS = { Neon = "neon", ForceField = "force", Glass = "glass" }

-- What is on screen now: one row per visible thing (the renderer draws rows, it keeps no state but particles/trails).
local function sample()
	local frame =
		{ t = filmTime(), beams = {}, parts = {}, images = {}, lights = {}, trails = {}, streams = {}, locks = {} }
	local live = 0
	for i = #M.tracked, 1, -1 do
		local x = M.tracked[i]
		if x._destroyed then
			table.remove(M.tracked, i)
			continue
		end
		local kind = x._kind
		if kind == "world" or not M.inWorld(x) then
			continue
		end
		if kind == "emitter" then
			if x.Enabled and x.Rate > 0 then
				local cf, size = emitterFrame(x)
				table.insert(
					frame.streams,
					{ e = x._id, s = emitterStyle(x), r = num(x.Rate), cf = cfa(cf), size = vec(size) }
				)
				rec.touched[x._id] = true
			end
			if x.LockedToPart then
				local cf = emitterFrame(x)
				table.insert(frame.locks, { e = x._id, cf = cfa(cf) })
			end
		elseif kind == "beam" then
			local a0, a1 = x.Attachment0, x.Attachment1
			local seen = false
			for _, k in x.Transparency.Keypoints do
				if k.Value < 0.995 then
					seen = true
				end
			end
			if seen and a0 and a1 and x.Enabled then
				local c0, c1 = M.worldCFrame(a0), M.worldCFrame(a1)
				local texture = tex(x.Texture)
				table.insert(frame.beams, {
					id = x._id,
					p0 = vec(c0.Position),
					p1 = vec(c1.Position),
					x0 = vec(c0.XVector),
					x1 = vec(c1.XVector),
					y0 = vec(c0.YVector),
					y1 = vec(c1.YVector),
					c0 = num(x.CurveSize0),
					c1 = num(x.CurveSize1),
					w0 = num(x.Width0),
					w1 = num(x.Width1),
					seg = x.Segments,
					face = x.FaceCamera,
					tex = texture,
					mode = x.TextureMode.Name,
					len = num(x.TextureLength),
					speed = num(x.TextureSpeed),
					color = cseq(x.Color),
					alpha = nseq(x.Transparency),
					le = num(x.LightEmission),
					li = num(x.LightInfluence),
					bright = num(x.Brightness),
					z = num(x.ZOffset),
				})
			end
		elseif kind == "trail" then
			local a0, a1 = x.Attachment0, x.Attachment1
			if a0 and a1 then
				-- the look once per trail, a point per simulated frame (tracePoints)
				if not rec.trails[tostring(x._id)] then
					rec.trails[tostring(x._id)] = { points = {} }
				end
				local tr = rec.trails[tostring(x._id)]
				tr.tex = tex(x.Texture)
				tr.color = cseq(x.Color)
				tr.alpha = nseq(x.Transparency)
				tr.width = nseq(x.WidthScale)
				tr.life = num(x.Lifetime)
				tr.le = num(x.LightEmission)
				tr.li = num(x.LightInfluence)
				tr.bright = num(x.Brightness)
				tr.face = x.FaceCamera
				tr.mode = x.TextureMode.Name
				if x.Enabled then
					table.insert(frame.trails, x._id)
				end
			end
		elseif kind == "light" then
			local parent = x._parent
			if x.Enabled and x.Brightness > 0.01 and parent then
				table.insert(frame.lights, {
					id = x._id,
					p = vec(M.worldCFrame(parent).Position),
					c = col(x.Color),
					r = num(x.Range),
					b = num(x.Brightness),
				})
			end
		elseif kind == "surface" then
			local part = x._parent
			local image = x:FindFirstChildOfClass("ImageLabel")
			if part and image and x.Enabled and image.ImageTransparency < 0.995 then
				table.insert(frame.images, {
					id = x._id,
					cf = cfa(part.CFrame),
					size = vec(part.Size),
					tex = tex(image.Image),
					c = col(image.ImageColor3),
					flip = if image.ImageRectSize.X < 0 then true else nil,
					a = round(1 - image.ImageTransparency),
					bright = num(x.Brightness),
					glow = true,
				})
			end
		elseif kind == "decal" then
			local part = x._parent
			if part and part._info.supers.BasePart and x.Transparency < 0.995 and x.Texture ~= "" then
				table.insert(frame.images, {
					id = x._id,
					cf = cfa(part.CFrame),
					size = vec(part.Size),
					tex = tex(x.Texture),
					c = col(x.Color3),
					a = round(1 - x.Transparency),
					bright = 1,
					glow = false,
				})
			end
		elseif kind == "part" then
			live += 1
			if x.Transparency < 0.995 then
				local mesh = x:FindFirstChildOfClass("SpecialMesh")
				local shape = if x._class == "WedgePart"
					then "Wedge"
					elseif x._class == "Part" then x.Shape.Name
					else "Ball"
				if mesh and mesh.MeshType == Enum.MeshType.Sphere then
					shape = "Ball"
				end
				table.insert(frame.parts, {
					id = x._id,
					cf = cfa(x.CFrame),
					size = vec(x.Size),
					shape = shape,
					c = col(x.Color),
					a = round(1 - x.Transparency),
					m = MATERIALS[x.Material.Name] or "lit",
				})
			end
		elseif kind == "other" then
			rec.other[x._class] = true
		end
	end
	return frame
end

-- Trail points at every simulated frame (a trail adds one point a frame in the game too).
local function tracePoints()
	for _, x in M.tracked do
		if x._kind == "trail" and not x._destroyed and x.Enabled and M.inWorld(x) then
			local tr = rec.trails[tostring(x._id)]
			if tr and x.Attachment0 and x.Attachment1 then
				local a, b = M.worldCFrame(x.Attachment0).Position, M.worldCFrame(x.Attachment1).Position
				table.insert(tr.points, { filmTime(), num(a.X), num(a.Y), num(a.Z), num(b.X), num(b.Y), num(b.Z) })
			end
		end
	end
end

-- The 2D sprites over the window's viewport (Vfx/ViewportFx), in the order they are drawn.
local function sampleSprites(frame, viewport)
	frame.sprites = {}
	local layer = viewport:FindFirstChild("VaelthornFx")
	for _, l in if layer then layer:GetChildren() else {} do
		if l:IsA("ImageLabel") and l.Visible and l.ImageTransparency < 0.995 then
			local rect, from = l.ImageRectSize, l.ImageRectOffset
			table.insert(frame.sprites, {
				num(l.Position.X.Offset),
				num(l.Position.Y.Offset),
				num(l.Size.X.Offset),
				num(l.Size.Y.Offset),
				num(l.Rotation),
				tex(l.Image),
				col(l.ImageColor3),
				round(1 - l.ImageTransparency),
				{ num(from.X), num(from.Y), num(rect.X), num(rect.Y) },
			})
		end
	end
end

local function sampleFigures(frame)
	frame.figures = {}
	for i, f in figures do
		local parts = {}
		for _, spec in PARTS do
			table.insert(parts, cfa(f.parts[spec[1]].CFrame))
		end
		local weapons = {}
		for _, w in f.weapons do
			table.insert(weapons, cfa(w.cf))
		end
		frame.figures[i] = { parts = parts, weapons = weapons }
	end
	local humanoid = figures[1].model:FindFirstChildOfClass("Humanoid")
	local o = humanoid.CameraOffset
	frame.shake = { num(o.X), num(o.Y), num(o.Z) }
end

-- The server's part: which SkillFx events a cast sends and when --------------------------------------------------------

local ROOT_Y = HIP + ROOT_UP
local WINDOW_EYE, WINDOW_AT = Vector3.new(9.5, 11, -14), Vector3.new(-0.6, 2.9, 2.2) -- (Preview.luau EYE, AT)
local WINDOW_FAR_EYE, WINDOW_FAR_AT = Vector3.new(14, 19, -19), Vector3.new(-0.6, 1.5, 3.5) -- (FAR_EYE, FAR_AT, FAR)
local WINDOW_FAR = {
	advanceOrder = true,
	battleCry = true,
	divineIntervention = true,
	duel = true,
	guardianAngel = true,
	hammerOfHeaven = true,
	lastBastion = true,
	meteor = true,
	meteorStorm = true,
	snarefield = true,
	warBanner = true,
	wheelOfFortune = true,
}
local WINDOW_DUMMIES = { { 0, 6.5 }, { 4, 9.5 }, { -3, 11.5 } } -- (DUMMIES, STRIKES)
local WINDOW_STRIKES = {
	beam = true,
	chain = true,
	charge = true,
	circleSelf = true,
	circleTarget = true,
	cone = true,
	debuff = true,
	line = true,
	projectile = true,
	target = true,
}
local REACH = { circleSelf = 5, groupHeal = 5, groupBuff = 6, shout = 6 }
local SUPPORT = {
	buff = true,
	shield = true,
	hot = true,
	heal = true,
	channel = true,
	groupHeal = true,
	groupBuff = true,
	healZone = true,
	resurrect = true,
	companion = true,
	blink = true,
	guard = true,
	banner = true,
}

local function run(skillId)
	local base = SkillData.get(skillId)
	if not base then
		error(`no skill "{skillId}" (Data/Skills)`, 0)
	elseif base.type == "passive" then
		error(`{skillId} is a passive: nothing is cast`, 0)
	end
	local entry = SkillVfx[skillId]
	local skill = Skills.effective(base, opt.rank, nil, nil)
	if skill == base then
		skill = table.clone(base)
	end
	if type(opt.hits) == "number" then
		skill.hits = opt.hits
	end
	local class = skill.class
	local weapon = if type(opt.weapon) == "string" then opt.weapon else weaponOf[skillId] or "sword1h"
	local kind = skill.type
	local radius = skill.radius or 8

	local dist = if type(opt.dist) == "number"
		then opt.dist
		elseif kind == "cone" then math.clamp(radius * 0.55, 4, 14)
		elseif REACH[kind] then REACH[kind]
		elseif kind == "line" then math.min(12, (skill.length or 20) * 0.6)
		elseif kind == "banner" then 6
		elseif kind == "trap" then 11
		else math.clamp((skill.range or 9) * 0.55, 5, 16)

	-- the stage: the caster at the centre looking along -Z, the dummies in front
	local monsters = M.new("Folder", "Monsters")
	monsters.Parent = M.workspace
	local origin = Vector3.new(0, ROOT_Y, 0)
	local front = Vector3.new(0, ROOT_Y, -dist)
	-- --window: the skill window's preview (UI/Screens/SkillsWindow/Preview: the same camera, a copy looking along +Z)
	local windowWorld, windowFrame, windowCamera = nil, nil, nil
	local windowEye, windowAt = WINDOW_EYE, WINDOW_AT
	if opt.window then
		if WINDOW_FAR[skillId] then
			windowEye, windowAt = WINDOW_FAR_EYE, WINDOW_FAR_AT
		end
		windowFrame = M.new("ViewportFrame", "Preview")
		windowFrame._p.AbsoluteSize = roblox.Vector2.new(675, 425)
		windowCamera = M.new("Camera", "Camera")
		windowCamera.FieldOfView = 42
		windowCamera.CFrame = CFrame.lookAt(windowEye, windowAt)
		windowCamera.Parent = windowFrame
		windowFrame.CurrentCamera = windowCamera
		windowWorld = M.new("WorldModel", "World")
		windowWorld.Parent = windowFrame
		windowFrame.Parent = M.workspace
		front = Vector3.new(0, ROOT_Y, dist)
	end
	local caster = figure("Caster", class, origin, front, windowWorld or M.workspace, if windowWorld then nil else "p1")
	hold(caster, weapon, true)
	if poolOf[skillId] == "onehand" and string.sub(weapon, -2) == "1h" then
		hold(caster, "shield", false)
	end
	M.addPlayer("Filmowiec", caster.model, true)
	local dummies = {}
	local support = SUPPORT[kind] == true
	local allyTarget = nil
	local function dummy(x, z)
		local at = Vector3.new(x, ROOT_Y, z)
		local d = figure(`Dummy{#dummies + 1}`, "dummy", at, origin, monsters, `m{#dummies + 1}`)
		d.model:SetAttribute("MonsterId", "dummy")
		table.insert(dummies, d)
		return d
	end
	if windowWorld then
		for i, at in if WINDOW_STRIKES[kind] then WINDOW_DUMMIES else {} do
			if i == 1 or kind == "chain" then
				local d = figure(`Post{i}`, "dummy", Vector3.new(at[1], ROOT_Y, at[2]), origin, windowWorld, nil)
				d.model:SetAttribute("PreviewDummy", true)
				table.insert(dummies, d)
			end
		end
	elseif kind == "heal" or kind == "hot" or kind == "shield" or kind == "guard" or kind == "resurrect" then
		if opt.ally or kind == "guard" or kind == "resurrect" then
			local d = math.min(dist, 9)
			allyTarget = figure("Ally", "ally", Vector3.new(0, ROOT_Y, -d), origin, M.workspace, "p2")
			hold(allyTarget, "sword1h", true)
			M.addPlayer("Sojusznik", allyTarget.model, false)
		end
	elseif not support and not windowWorld then
		-- (a trap's prey starts outside it and walks in: HANDLE.trap)
		dummy(0, if kind == "trap" then -(if skill.target == "point" then dist else 0) - radius - 6 else -dist)
		if kind == "chain" then
			dummy(4.5, -dist - 3.5)
			dummy(-2.5, -dist - 7)
		elseif kind == "circleSelf" or kind == "shout" then
			dummy(dist * 0.87, dist * 0.5)
			dummy(-dist * 0.87, dist * 0.5)
		elseif kind == "cone" then
			dummy(dist * 0.55, -dist * 0.9)
			dummy(-dist * 0.55, -dist * 0.9)
		elseif kind == "circleTarget" then
			local s = math.min(radius * 0.6, 6)
			dummy(s, -dist - s * 0.4)
			dummy(-s * 0.8, -dist + s * 0.5)
		end
	end
	if opt.extras and entry and entry.extras and entry.extras.zenith then
		dummy(5, -dist - 2) -- the ray's jump
	end
	-- --party N: allies standing round the caster (p2, p3, ... after an --ally), the event's `al`
	local party = {}
	if type(opt.party) == "number" then
		local spots = { { -6, -4 }, { 6, -3 }, { 0, -9 }, { -4, 4 }, { 5, 5 }, { -9, 1 } }
		for i = 1, math.min(opt.party, #spots) do
			local at = Vector3.new(spots[i][1], ROOT_Y, spots[i][2])
			local uid = `p{i + (if allyTarget then 2 else 1)}`
			party[i] = figure(`Party{i}`, "ally", at, at + Vector3.new(0, 0, -20), M.workspace, uid)
			M.addPlayer(`Sojusznik{i}`, party[i].model, false)
		end
	end
	local target = dummies[1]
	for _, f in figures do
		animate(f)
	end

	-- the game's modules
	local VfxController = M.require("Controllers/VfxController")
	local AuraController = M.require("Controllers/StatusAuraController")
	local CameraShake = M.require("Vfx/CameraShake")
	local Pool = M.require("Vfx/Pool")
	local parts = {
		AnimationController = AnimationController,
		SfxController = SfxController,
		VfxController = VfxController,
		CombatFxController = {
			Callout = function() end,
			InterruptedRecently = function()
				return false
			end,
		},
	}
	local registry = {
		Get = function(name)
			return parts[name]
		end,
	}
	local shakes = {}
	VfxController.Init(registry)
	VfxController.SetShake(function(strength)
		table.insert(shakes, { t = filmTime(), s = round(strength) })
		CameraShake.Kick(strength)
	end)
	VfxController.Start()
	AuraController.Init(registry)
	AuraController.Start()

	rec = {
		id = skillId,
		class = class,
		type = kind,
		pool = poolOf[skillId],
		weapon = weapon,
		dist = dist,
		low = opt.low == true,
		radius = skill.radius,
		emits = {},
		clears = {},
		touched = {},
		trails = {},
		other = {},
		frames = {},
		events = {},
	}
	local events = rec.events
	local function mark(name, label)
		table.insert(events, { t = filmTime(), name = name, label = label })
	end

	-- the skill's element, else the weapon's (server Skills/Context: every event of the cast says it); --el sets it
	local element = skill.element
	if opt.el == "none" then
		element = nil
	elseif type(opt.el) == "string" then
		element = opt.el
	elseif not element and entry and entry.color == "element" then
		element = if weapon == "staff" then "fire" else nil
	end
	local function fx(data)
		data.s = data.s or skillId
		data.c = data.c or "p1"
		if element and data.el == nil then
			data.el = element
		end
		if handlers.SkillFx then
			handlers.SkillFx(data)
		end
	end
	local struckOnce = false
	local function strike(d)
		d.struck = M.now
		if not struckOnce then
			struckOnce = true
			mark("hit", "TRAFIENIE")
		end
	end
	local function strikeIn(at, r)
		for _, d in dummies do
			local p = d.base.Position
			if Vector3.new(p.X - at.X, 0, p.Z - at.Z).Magnitude <= r + 1.5 then
				strike(d)
			end
		end
	end
	local function ground(p)
		return Vector3.new(p.X, 0, p.Z)
	end
	local scaled = function(v)
		local seconds = Skills.scaled(skill, v, opt.rank)
		if not opt.full and seconds > LASTING then
			rec.shortened = math.max(rec.shortened or 0, seconds)
			return LASTING
		end
		return seconds
	end
	-- lasting auras (StatusAuraController reads the "Effects" attributes the server writes)
	local effects = {} -- [model] = list
	local function apply(f, effect, duration)
		local list = effects[f.model] or {}
		effects[f.model] = list
		table.insert(list, {
			kind = effect.kind,
			value = if type(effect.value) == "number" then effect.value else nil,
			expiresAt = M.now + duration,
			startedAt = M.now,
			duration = duration,
			sourceKey = "p1",
			skillId = skillId,
			category = effect.category,
		})
		local function publish()
			local alive = {}
			for _, e in list do
				if e.expiresAt > M.now + 1e-3 then
					table.insert(alive, e)
				end
			end
			f.model:SetAttribute("Effects", if #alive > 0 then EffectStack.encode(alive, M.now) else nil)
			f.model:SetAttribute("EffectSources", if #alive > 0 then EffectStack.encodeSources(alive, M.now) else nil)
		end
		publish()
		M.task.delay(duration, publish)
	end
	local function applyAll(side, list, only)
		for _, effect in skill.effects or {} do
			if
				not effect.face
				and Skills.effectSide(skill, effect) == side
				and (only == nil or only == effect.kind)
			then
				local d = scaled(effect.duration)
				if d > 0 then
					for _, f in list do
						apply(f, effect, d)
					end
				end
			end
		end
	end
	local function hurt(list, delay)
		M.task.delay(delay or 0, function()
			for _, d in list do
				strike(d)
			end
			applyAll("enemy", list)
		end)
	end

	local motion = motionFile or SkillMotions.get(skillId)
	local hitDelay = if kind == "resurrect"
			or kind == "channel"
			or kind == "beam"
		then 0
		else SkillMotions.hitDelay(skillId)
	local castTime = if type(skill.castTime) == "number" then skill.castTime else 0
	local hits = skill.hits or 1
	local interval = skill.interval or 0.5
	local rng = M.env.Random.new(77 + opt.seed)
	local impactLabel = false
	local function impact(data)
		if not impactLabel then
			impactLabel = true
			mark("impact", if support then "DZIAŁANIE" else "CIOS")
		end
		if #party > 0 and entry and entry.allies and data.al == nil and data.v == nil then
			data.al = {}
			for i, f in party do
				data.al[i] = f.model:GetAttribute("EntityId")
			end
		end
		fx(data)
	end
	local aimed = if kind == "circleTarget"
			or kind == "trap"
			or kind == "healZone"
			or kind == "banner"
			or kind == "rune"
		then ground(front)
		else nil
	-- a trap without a point (Frost Trap) lies at the caster's feet (Types/Movement.trap); its cast event has no `p`
	local atFeet = kind == "trap" and skill.target ~= "point"
	if kind == "healZone" or atFeet then
		aimed = ground(origin)
	elseif kind == "banner" then
		aimed = ground(origin + Vector3.new(1.45, 0, -0.6)) -- (beside the Warrior's foot, SkillService)
	end

	local HANDLE = {}
	HANDLE.target = function()
		if skillId == "falconDive" then
			-- one event, on the prey, with the damage (Companion.flyDive)
			impact({ v = "falconDive", t = "m1", d = 4 })
			hurt({ target })
			return
		end
		local delay = skill.delay or 0
		if skill.furyConsume then
			fx({ v = "furyConsume", t = "p1", n = 6 })
		end
		impact({
			t = "m1",
			d = if delay > 0 then delay else nil,
			bl = if skill.values.perBlock ~= nil then (if opt.extras then 3 else 0) else nil,
			fin = if skill.finisher and opt.extras then true else nil,
		})
		hurt({ target }, delay)
		if skill.values.detonate ~= nil then
			M.task.delay(delay, function()
				fx({ v = "detonate", p = target.base.Position, r = radius, n = 3 })
			end)
		end
		if skillId == "shatter" then
			fx({ v = "shatter", p = target.base.Position, t = "m1" })
		end
	end
	HANDLE.debuff = function()
		impact({ t = "m1" })
		hurt({ target })
	end
	HANDLE.projectile = function()
		for shot = 1, hits do
			M.task.delay((shot - 1) * interval, function()
				impact({ t = "m1", n = shot })
				local travel = math.clamp(dist / 90, 0.05, 0.6)
				hurt({ target }, travel)
				if skill.values.splash and skill.radius then
					M.task.delay(travel, function()
						fx({ v = "lightningBurst", p = target.base.Position, r = skill.radius })
					end)
				end
			end)
		end
	end
	HANDLE.chain = function()
		local path = { "p1" }
		for _, d in dummies do
			table.insert(path, d.model:GetAttribute("EntityId"))
		end
		impact({ path = path })
		hurt(dummies)
	end
	HANDLE.cone = function()
		impact({ cf = caster.base, r = skill.radius or 10, a = skill.angle or 90 })
		if skill.hits and #dummies > 0 then
			for i = 1, skill.hits do
				M.task.delay(i * 0.06, function()
					strike(dummies[(i - 1) % #dummies + 1])
				end)
			end
			applyAll("enemy", dummies)
		else
			hurt(dummies)
		end
	end
	HANDLE.line = function()
		local duration = scaled(skill.duration)
		impact({ cf = caster.base, l = skill.length or 20, w = skill.width or 4, d = duration })
		hurt({ target })
	end
	HANDLE.circleSelf = function()
		for n = 1, hits do
			M.task.delay((n - 1) * interval, function()
				impact({ p = caster.base.Position, r = radius, n = n })
				strikeIn(origin, radius)
				if n == 1 then
					applyAll("enemy", dummies)
				end
			end)
		end
		applyAll("self", { caster })
	end
	HANDLE.circleTarget = function()
		local delay = skill.delay or 0
		local storm = hits > 1 and delay > 0
		local travel = skill.travel
		if entry and entry.projectile and not travel then
			delay += math.clamp(dist / 140, 0.05, 0.8)
		end
		local perWave = entry ~= nil and entry.waves == true
		local impactRadius = if storm then math.max(4, radius / 3) else radius
		if not perWave then
			impact({ p = aimed, r = radius, d = delay + (hits - 1) * interval, n = hits })
		end
		local Chill = require("../../../src/shared/Logic/Chill")
		for wave = 1, hits do
			local at = aimed
			if storm then
				local a, d = rng:NextNumber() * math.pi * 2, rng:NextNumber() * (radius - impactRadius)
				at = aimed + Vector3.new(math.cos(a) * d, 0, math.sin(a) * d)
			end
			if travel then
				at = Vector3.new(0, 0, -Chill.orbAt(travel, wave, hits))
			end
			M.task.delay(delay + (wave - 1) * interval, function()
				if skill.randomTarget then
					local d = dummies[rng:NextInteger(1, #dummies)]
					fx({ v = "lightningBurst", p = d.base.Position, r = 3 })
					strike(d)
					return
				end
				if storm then
					fx({ v = "meteorImpact", p = at, r = impactRadius })
				end
				if perWave then
					impact({ p = at, r = radius, n = wave, d = 0.2 })
				end
				strikeIn(at, impactRadius)
				if wave == 1 then
					applyAll("enemy", dummies)
				end
				if wave == hits and skill.finale then
					fx({ v = "finale", p = at, r = radius })
				end
			end)
		end
	end
	HANDLE.beam = function()
		local ticks = Skills.beamTicks(skill)
		if type(opt.hits) == "number" then
			ticks = opt.hits
		end
		for n = 1, ticks do
			M.task.delay((n - 1) * interval + (if motion and motion.hit then motion.hit else 0), function()
				impact({ t = "m1", n = n })
				strike(target)
			end)
		end
		M.task.delay(ticks * interval, function()
			fx({ v = "beamEnd" })
		end)
	end
	HANDLE.channel = function()
		local d = scaled(skill.duration)
		impact({ t = "p1", d = d })
		M.task.delay(d, function()
			fx({ v = "channelEnd" })
		end)
	end
	local function withParty()
		local list = { caster }
		for _, f in party do
			table.insert(list, f)
		end
		return list
	end
	local function helped()
		return allyTarget or caster
	end
	HANDLE.heal = function()
		impact({ t = helped().model:GetAttribute("EntityId") })
		applyAll("allies", { helped() })
	end
	HANDLE.resurrect = HANDLE.heal
	HANDLE.hot = function()
		local d = scaled(skill.duration)
		impact({ t = helped().model:GetAttribute("EntityId"), d = d })
		apply(helped(), { kind = "hot" }, d)
	end
	HANDLE.shield = function()
		local d = scaled(skill.duration)
		impact({ t = helped().model:GetAttribute("EntityId"), d = d })
		if skill.effects and #skill.effects > 0 then
			applyAll("allies", { helped() })
			applyAll("self", { caster })
		else
			apply(helped(), { kind = "shield", value = 100 }, d)
			if skill.values.allies ~= nil then
				for _, f in party do
					apply(f, { kind = "shield", value = 100 }, d)
				end
			end
		end
	end
	HANDLE.buff = function()
		impact({ t = "p1", d = scaled(skill.duration) })
		applyAll("self", { caster })
		applyAll("allies", withParty())
	end
	HANDLE.groupBuff = function()
		impact({ p = caster.base.Position, r = radius })
		applyAll("allies", withParty())
		applyAll("self", { caster })
		if skillId == "fortuneDice" or skillId == "wheelOfFortune" then
			fx({ v = "dieFace", t = "p1", k = "wind", d = 8 })
		end
	end
	HANDLE.groupHeal = function()
		impact({ p = caster.base.Position, r = radius })
	end
	HANDLE.healZone = function()
		local d = scaled(skill.duration)
		impact({ p = aimed, r = radius, d = d })
		fx({ v = "lingering", p = aimed, r = radius, d = d, k = "heal" })
	end
	HANDLE.shout = function()
		local d = scaled(skill.duration)
		for _, effect in skill.effects or {} do
			d = math.max(d, scaled(effect.duration))
		end
		impact({ p = caster.base.Position, r = skill.hitRadius or radius, d = d })
		applyAll("allies", withParty())
		applyAll("self", { caster })
		hurt(dummies)
	end
	local function moveTo(at, face)
		caster.base = CFrame.lookAt(at, Vector3.new(face.X, at.Y, face.Z))
	end
	HANDLE.charge = function()
		local stop = Vector3.new(0, ROOT_Y, -math.max(0, dist - 3))
		impact({ t = "m1", p = stop, from = origin })
		moveTo(stop, front)
		hurt({ target }, 0.15)
	end
	HANDLE.blink = function()
		local back = skillId == "disengage"
		local at = Vector3.new(0, ROOT_Y, (skill.length or 15) * (if back then 1 else -1))
		impact({ p = at, from = origin })
		moveTo(at, if back then origin else at + Vector3.new(0, 0, -5))
		applyAll("self", { caster })
	end
	HANDLE.guard = function()
		local ally = allyTarget.base.Position
		local at = Vector3.new(0, ROOT_Y, ally.Z + 3)
		impact({ t = "p2", p = at, from = origin, d = scaled(skill.duration) })
		moveTo(at, Vector3.new(0, ROOT_Y, 20))
		applyAll("allies", { allyTarget })
		applyAll("self", { caster })
	end
	HANDLE.trap = function()
		local d = scaled(skill.duration)
		local spots = { aimed }
		local ring = skill.ringRadius or 0
		if hits > 1 and ring > 0 then
			spots = {}
			for _, p in SkillGeom.ringPoints(aimed.X, aimed.Z, ring, hits, SkillGeom.angle(0, 0, aimed.X, aimed.Z)) do
				table.insert(spots, Vector3.new(p.x, 0, p.z))
			end
		end
		for i, at in spots do
			impact({ p = at, r = skill.radius or 6, d = d, n = if #spots > 1 then i else nil })
		end
		-- the dummy walks in from beyond: the farthest snare springs under it 1.2 s later (the rest are left to lie)
		local spot = spots[1]
		for _, at in spots do
			if at.Z < spot.Z - 0.01 then
				spot = at
			end
		end
		local r, springs = skill.radius or 6, 1.2
		local inside = math.max(1.5, r - 2)
		local from, started = target.base.Position, M.now
		M.task.spawn(function()
			while M.now - started < springs do
				local u = (M.now - started) / springs
				local at = from:Lerp(Vector3.new(spot.X, ROOT_Y, spot.Z - inside), u)
				target.base = CFrame.lookAt(at, at + Vector3.new(0, 0, 10))
				M.task.wait()
			end
		end)
		M.task.delay(springs, function()
			fx({ v = "trapTrigger", p = spot, r = r })
			hurt({ target })
		end)
	end
	HANDLE.banner = function()
		impact({ p = aimed, r = radius })
		local model = M.new("Model", "Banner")
		local anchor = M.new("Part", "Anchor")
		anchor.Anchored = true
		anchor.Transparency = 1
		anchor.CFrame = CFrame.new(aimed)
		anchor.Parent = model
		model:SetAttribute("SkillId", skillId)
		model:SetAttribute("Radius", radius)
		local folder = M.workspace:FindFirstChild("Vaelthorn_Banners")
		model.Parent = folder
		M.task.delay(scaled(skill.duration), function()
			model:Destroy()
		end)
	end
	HANDLE.rune = function()
		local d = scaled(skill.duration)
		impact({ p = aimed, r = radius, d = d })
		-- the rune itself (RuneService): the clients draw its lasting circle (VfxController.watchRune)
		local model = M.new("Model", "Rune")
		local anchor = M.new("Part", "Anchor")
		anchor.Anchored = true
		anchor.Transparency = 1
		anchor.CFrame = CFrame.new(aimed)
		anchor.Parent = model
		model:SetAttribute("SkillId", skillId)
		model:SetAttribute("Kind", if skill.cage then "cage" else "weave")
		model:SetAttribute("Radius", radius)
		model:SetAttribute("Element", element)
		model:SetAttribute("EndsAt", M.workspace:GetServerTimeNow() + d)
		model.Parent = M.workspace:FindFirstChild("Vaelthorn_Runes")
		M.task.delay(d, function()
			model:Destroy()
		end)
	end
	HANDLE.companion = function()
		impact({ t = "p1", d = 4 })
		for i = 1, 2 do
			M.task.delay(1 + (i - 1) * 1.5, function()
				fx({ v = "falconStrike", t = "m1", d = 3 })
				strike(target)
			end)
		end
		M.task.delay(4.5, function()
			fx({ v = "falconEnd" })
		end)
	end
	if kind == "companion" and not windowWorld then
		dummy(0, -10)
		target = dummies[1]
		animate(target)
	end
	local folder = M.new("Folder", "Vaelthorn_Banners")
	folder.Parent = M.workspace
	local runes = M.new("Folder", "Vaelthorn_Runes")
	runes.Parent = M.workspace

	local function cast()
		mark("cast", "START")
		if motion and motion.release and not motion.hit then
			M.task.delay(if castTime > 0 then 0 else motion.release, function()
				if castTime <= 0 then
					mark("release", "WYPUSZCZENIE")
				end
			end)
		end
		if kind == "channel" then
			fx({ v = "cast", d = scaled(skill.duration), mv = skill.channelMove })
			HANDLE.channel()
			return
		end
		local tid = if dummies[1] and not aimed then "m1" elseif allyTarget then "p2" else nil
		if castTime > 0 then
			fx({ v = "cast", t = tid, p = aimed, ct = castTime, w = skill.hits })
			fx({ v = "aim", t = tid, p = aimed, d = castTime })
			M.task.delay(castTime, function()
				fx({ v = "aimEnd" })
				HANDLE[kind]()
			end)
			return
		end
		fx({
			v = "cast",
			t = tid,
			p = if atFeet then nil else aimed,
			d = if kind == "beam" then Skills.beamTicks(skill) * interval else nil,
			w = skill.hits,
		})
		M.task.delay(hitDelay, HANDLE[kind])
	end
	if not HANDLE[kind] then
		error(`{skillId}: no event list for the type {kind} (dump.luau HANDLE)`, 0)
	end
	if windowWorld then
		Pool.setOverride(windowWorld)
		M.task.delay(PRE, function()
			mark("cast", "START")
			VfxController.Preview(caster.model, skillId, target and target.model)
			M.task.delay(castTime + hitDelay, function()
				mark("impact", "CIOS")
			end)
		end)
	else
		M.task.delay(PRE, cast)
	end
	if skillId == "falconDive" and not windowWorld then
		-- the Falconer's own bird is already circling (Dive needs one)
		fx({ v = "falconCircle", d = 3 })
	end
	if opt.extras and entry and entry.extras then
		local k = 0
		for v in entry.extras do
			k += 1
			M.task.delay(PRE + hitDelay + 1.2 * k, function()
				mark("extra", v)
				fx({
					v = v,
					t = if target then "m1" else "p1",
					j = if v == "zenith" then { `m{#dummies}` } else nil,
					p = (target or caster).base.Position,
					r = radius,
					n = 3,
					d = 1,
				})
			end)
		end
	end

	-- the camera of the game view, for the pieces that ask where it looks from (render.mjs keeps the same numbers)
	local pitch, away = math.rad(34), 27
	local eye = Vector3.new(4, ROOT_Y + math.sin(pitch) * away, math.cos(pitch) * away)
	local lookAt = Vector3.new(0, ROOT_Y, if kind == "blink" then 0 else -4)
	M.camera.CFrame = CFrame.lookAt(eye, lookAt)
	-- (the film shows the middle of the 70 degree picture, larger)
	-- the side view: level, far enough for the caster, the target and most of the area
	local reach = if allyTarget then -allyTarget.base.Position.Z elseif support then 0 else dist
	local area = math.min((skill.radius or 3) + (skill.ringRadius or 0) * 1.5, 16)
	local span = math.max(15, reach + area * (if support or kind == "circleSelf" then 2 else 1) + 7)
	local mid = -reach / 2
	if kind == "circleSelf" or kind == "shout" then
		mid = 0
		span = area * 2 + 5
	elseif kind == "blink" then
		mid = if skillId == "disengage" then 7 else -7
		span = 22
	end
	rec.cameras = {
		{ eye = vec(eye), at = vec(lookAt), fov = if reach > 16 then 54 else 46 },
		{
			eye = vec(Vector3.new(span / 1.16, 4.6 + span * 0.12, mid + 1.5)),
			at = vec(Vector3.new(0, 3 + span * 0.05, mid)),
			fov = 40,
		},
	}

	if windowWorld then
		rec.window = true
		rec.cameras = { { eye = vec(windowEye), at = vec(windowAt), fov = 42 } }
	end

	-- run
	local peak = { emitters = 0, beams = 0, lights = 0, ground = 0, parts = 0, effects = 0 }
	local Clock = M.require("Vfx/Clock")
	local lastSeen = 0
	local frameIndex = 0
	local total = 0
	local before = #M.tracked
	_ = before
	while true do
		M.step(STEP, function()
			for _, f in figures do
				animate(f)
			end
		end)
		frameIndex += 1
		peak.emitters = math.max(peak.emitters, Pool.holderCount("emitter"))
		peak.beams = math.max(peak.beams, Pool.holderCount("beam"))
		peak.ground = math.max(peak.ground, Pool.holderCount("surface") + Pool.holderCount("decal"))
		peak.effects = math.max(peak.effects, Pool.activeCount())
		tracePoints()
		if frameIndex % EVERY == 0 then
			local frame = sample()
			sampleFigures(frame)
			if windowFrame then
				sampleSprites(frame, windowFrame)
			end
			peak.lights = math.max(peak.lights, #frame.lights)
			peak.parts = math.max(peak.parts, #frame.parts)
			table.insert(rec.frames, frame)
			local busy = #frame.beams
				+ #frame.images
				+ #frame.lights
				+ #frame.parts
				+ #frame.streams
				+ #(frame.sprites or {})
			for _, tr in frame.trails do
				_ = tr
				busy += 1
			end
			if busy > 0 or Pool.holderCount("emitter") > 0 or playing[caster.model] then
				lastSeen = M.now
			end
			total = M.now - M.START
			local waiting = M.pending()
			if
				(total > 1.5 and M.now - lastSeen > QUIET and waiting == 0 and Clock.pending() == 0)
				or total > MAX_SECONDS
			then
				break
			end
		end
	end

	-- leftovers
	local left = {}
	for _, kindName in { "emitter", "beam", "decal", "surface" } do
		local n = Pool.holderCount(kindName)
		if n > 0 then
			left[kindName] = n
		end
	end
	if Pool.lightCount() > 0 then
		left.light = Pool.lightCount()
	end
	for _, child in Pool.folder():GetChildren() do
		if child ~= caster.model and not child:GetAttribute("PreviewDummy") then
			left["part"] = (left["part"] or 0) + 1
		end
	end
	for _, row in effects do
		_ = row
	end
	rec.peak = peak
	rec.limits = {
		perCast = Config.Vfx.perCast,
		juice = Config.Vfx.juice.perCast,
	}
	rec.left = left
	rec.seconds = round(lastSeen - M.START - PRE)
	rec.cut = total > MAX_SECONDS
	rec.sounds = sounds
	rec.shakes = shakes
	rec.logs = M.logs
	for _, row in M.logs do
		row.t = round(row.t - PRE)
	end
	rec.styles = styleKeys
	rec.fps = 60 / EVERY
	rec.pre = PRE
	rec.touched = nil
	local names = {}
	for id in unknownTextures do
		table.insert(names, id)
	end
	rec.unknownTextures = names
	local others = {}
	for name in rec.other do
		table.insert(others, name)
	end
	rec.other = others
	rec.stage = { figures = {}, partSizes = {} }
	for _, spec in PARTS do
		table.insert(rec.stage.partSizes, spec[5])
	end
	for _, f in figures do
		local colors = {}
		for _, spec in PARTS do
			table.insert(colors, LOOKS[f.look][spec[6]])
		end
		local weapons = {}
		for _, w in f.weapons do
			local list = {}
			for _, p in w.pieces do
				table.insert(
					list,
					{ size = p.size, offset = cfa(p.offset), color = p.color, glow = p.glow, shape = p.shape }
				)
			end
			table.insert(weapons, list)
		end
		table.insert(rec.stage.figures, { name = f.name, colors = colors, weapons = weapons })
	end
	rec.motion = motion
		and { hit = motion.hit, release = motion.release, land = motion.land, last = motion.keys[#motion.keys].t }
	fs.writeFile(`{outDir}/{skillId}.rec.json`, serde.encode("json", rec))
end

M.seed = opt.seed
M.setRoot(process.cwd)
M.mount()
local ok, err = pcall(run, ids[1])
if not ok then
	print(`BŁĄD {ids[1]}: {err}`)
	for _, row in M.logs do
		print(`  {row.kind}: {row.text}`)
	end
	process.exit(1)
end
