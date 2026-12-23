--!strict
-- Boss films (bossy.film, 2026-12-23): every motion of a boss computed by the game's own modules (Logic/BipedMotion or
-- SpiritMotion on the boss's skeleton at its size in the game) and written as bone positions and turns, for render.py.
-- Usage (repo root): lune run tools/anim/bossfilm/dump.luau <out.json> <boss | boss:what[=file.luau]> ...
--   boss                 every action, regular blow, roar, death and state
--   boss:what            an action (Data/BossStyles), an attack (Data/Bosses), a pattern (Data/HazardPatterns) or a state
--   boss:what=file.luau  the action played from the file: a table Action as written in Data/BossStyles (before the
--                        mirror of Grimrok's style: the game mirrors it, so does this), or a function(kit) returning one;
--                        kit = { guard, pose(over), key(seg, u, ease, pose), old, mocap(action, clip, strike, follow,
--                        recover) }. `mirrored = true` in the table: already in the game's left-handed form.
-- The server's times (windup, hold) never change with a file. Metrics are printed per film.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local ActionFx = require("../../../src/shared/Logic/ActionFx")
local BipedMotion = require("../../../src/shared/Logic/BipedMotion")
local BipedPose = require("../../../src/shared/Logic/BipedPose")
local BipedRigs = require("../../../src/shared/Data/BipedRigs")
local BipedStyles = require("../../../src/shared/Data/BipedStyles")
local Bosses = require("../../../src/shared/Data/Bosses")
local Casts = require("./casts")
local MonsterAssets = require("../../../src/shared/Data/MonsterAssets")
local Rigs = require("./rigs")
local SpiritMotion = require("../../../src/shared/Logic/SpiritMotion")

type Vec = { number }
type Mat = { number }

local SIM = 60 -- the game's frames
local FILM = 30
local WARM = 1.5 -- seconds of the stance before the film
local PRE = 0.4 -- of them shown
local POST = 0.35
local FLIGHT = 14 -- BossScripts/vaelgrath FLIGHT_HEIGHT
local IDENTITY: Mat = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
local KEYS = BipedPose.KEYS
local apply = Rigs.apply

local function mul(a: Mat, b: Mat): Mat
	local o = table.create(9, 0)
	for r = 0, 2 do
		for c = 1, 3 do
			o[r * 3 + c] = a[r * 3 + 1] * b[c] + a[r * 3 + 2] * b[3 + c] + a[r * 3 + 3] * b[6 + c]
		end
	end
	return o
end
local function transpose(a: Mat): Mat
	return { a[1], a[4], a[7], a[2], a[5], a[8], a[3], a[6], a[9] }
end
local function add(a: Vec, b: Vec): Vec
	return { a[1] + b[1], a[2] + b[2], a[3] + b[3] }
end
local function sub(a: Vec, b: Vec): Vec
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end
local function len(a: Vec): number
	return math.sqrt(a[1] * a[1] + a[2] * a[2] + a[3] * a[3])
end
local function round(x: number, n: number): number
	local k = 10 ^ n
	return math.round(x * k) / k
end

---------------------------------------------------------------- a file's action

-- (Data/BossStyles mirrorAction, local there: Grimrok's cleaver is in the left hand)
local SIGN: { [string]: boolean } =
	{ px = true, pyaw = true, proll = true, syaw = true, sroll = true, hyaw = true, hroll = true }
local function mirrorPose(pose: any): any
	local out = {}
	for key, value in pose do
		local head, side, tail = string.match(key, "^([acefwt])([LR])(.*)$")
		if head and tail then
			local foot = head == "f" and (tail == "x" or tail == "yaw" or tail == "r")
			out[`{head}{if side == "L" then "R" else "L"}{tail}`] = if foot then -value else value
		else
			out[key] = if SIGN[key] then -value else value
		end
	end
	return out
end
local function mirrorAction(action: any): any
	local out = table.clone(action)
	if action.lag then
		out.lag = { head = action.lag.head }
	end
	if action.clip then
		out.clip = table.clone(action.clip)
		out.clip.mirror = not action.clip.mirror
	end
	out.keys = {}
	for i, k in action.keys do
		local key = table.clone(k)
		key.pose = mirrorPose(k.pose)
		out.keys[i] = key
	end
	return out
end

local function fileAction(id: string, name: string, path: string): any
	local style = BipedStyles.get(MonsterAssets[id].motion :: string) :: any
	local mirrors = id == "grimrok"
	local source: any = (require)("../../../" .. string.gsub(path, "%.luau$", ""))
	if type(source) == "function" then
		local guard = if mirrors then mirrorPose(style.guard) else table.clone(style.guard)
		local old = style.actions[name]
		source = source({
			guard = guard,
			old = if mirrors and old then mirrorAction(old) else old,
			pose = function(over: any): any
				local out = table.clone(guard)
				for k, v in over do
					out[k] = v
				end
				return out
			end,
			key = function(seg: string, u: number, ease: string, pose: any): any
				return { seg = seg, u = u, ease = ease, pose = pose }
			end,
			mocap = function(action: any, clip: any, strike: number, follow: number, recover: number): any
				local out = table.clone(action)
				out.clip, out.strike, out.follow, out.recover = clip, strike, follow, recover
				return out
			end,
		})
	end
	for _, field in { "strike", "follow", "recover" } do
		assert(type(source[field]) == "number", `{path}: no number '{field}'`)
	end
	assert(type(source.keys) == "table" and #source.keys > 0, `{path}: no keys`)
	local known: { [string]: boolean } =
		{ travel = true, tremble = true, spin = true, air = true, fade = true, shiver = true }
	for _, c in BipedPose.CONTROLS do
		known[c] = true
	end
	for i, k in source.keys do
		assert(string.find("ASHFR", k.seg, 1, true), `{path}: key {i} seg {k.seg}`)
		assert(type(k.pose) == "table", `{path}: key {i} has no pose (the guard is kit.guard)`)
		for c in k.pose do
			if not known[c] then
				print(`  UWAGA {path}: klucz {i} ma nieznany parametr '{c}' (gra go pominie)`)
			end
		end
	end
	return if mirrors and not source.mirrored then mirrorAction(source) else source
end

---------------------------------------------------------------- playing

-- World turns (root axes, over the rest) and joints of a pose: back from the Transforms the game writes on the bones.
local function solve(rig: Rigs.Rig, posed: BipedPose.Posed): ({ [string]: Mat }, { [string]: Vec })
	local skel = rig.skel
	local world: { [string]: Mat } = {}
	local shift: Vec = { 0, 0, 0 }
	for _, key in KEYS do
		local entry, bone = posed[key], skel.bones[key]
		local parent = BipedPose.PARENT[key]
		local pw = if parent then world[parent] or IDENTITY else IDENTITY
		if entry and bone then
			local r = bone.rest
			world[key] = mul(pw, mul(mul(r, entry.rot), transpose(r)))
			if key == "Hips" and entry.offset then
				shift = apply(r, entry.offset)
			end
		else
			world[key] = pw
		end
	end
	return world, BipedPose.positions(skel, world, shift)
end

local function smooth(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * (3 - 2 * t)
end

-- Degrees the added jaw is open at `t` of an action (client/Anim/MeshJaw's marks; closed at rest).
local function jawOpen(id: string, name: string, action: any, hit: number, t: number): number
	local jaw: any = BipedRigs.jaw(id)
	local keys = jaw and jaw.actions[name]
	if not keys then
		return 0
	end
	local lastT, last = 0, 0
	for _, k in keys do
		local seg, u = string.match(k.at, "^(%a)([%d%.]*)$")
		local at = if seg == "W" then hit else ActionFx.time(action, hit, { seg = seg, u = tonumber(u) or 0 } :: any)
		if t < at then
			return last + (k.open - last) * smooth((t - lastT) / math.max(1e-3, at - lastT))
		end
		lastT, last = at, k.open
	end
	return last
end

local HANDS = { "RightHand", "LeftHand" }
local STRIKERS: { [string]: { string } } = {
	hrimvald = { "RightHand", "LeftHand", "RightFoot", "LeftFoot" },
	vaelgrath = { "Head", "RightHand", "LeftHand", "Tail" }, -- (`Tail`: the mannequin's, rigid on the hips)
}
local PROBE = {
	"Spine2",
	"Head",
	"LeftArm",
	"LeftForeArm",
	"LeftHand",
	"RightArm",
	"RightForeArm",
	"RightHand",
	"LeftLeg",
	"LeftFoot",
	"RightLeg",
	"RightFoot",
}

-- `striker`: the joint an unarmed boss's blow is followed by (the film below finds it on a first pass)
local function play(id: string, cast: Casts.Cast, label: string, striker: string?): any
	local rig = Rigs.load(id)
	local skel, L = rig.skel, rig.skel.legLength
	local def = Bosses.byId[id]
	local styleId = MonsterAssets[id].motion :: string
	local spirit = SpiritMotion.handles(styleId)
	local mod: any = if spirit then SpiritMotion else BipedMotion
	local style = BipedStyles.get(styleId) :: any
	local inst = mod.new(skel, styleId, 3.1, MonsterAssets[id].grip)
	local state = cast.state
	local action = if state then nil else style.actions[cast.name]
	assert(state or action, `{id}: no action {cast.name}`)
	local hit = cast.hit
	local length = if action then BipedMotion.length(action, hit, cast.hold) else 4
	local own = action and BipedMotion.ownHit(action)
	local strikeAt = own or hit
	-- the blow falls on a film frame
	local pre = math.ceil((PRE + strikeAt) * FILM - 1e-6) / FILM - strikeAt
	local n = math.ceil((pre + length + POST) * FILM)
	local run: any = if action
		then {
			name = cast.name,
			start = 0,
			hit = hit,
			reach = cast.reach and table.clone(cast.reach),
			hold = cast.hold,
			turn = cast.turn,
			arc = cast.arc,
		}
		else nil
	local dead = cast.what == "śmierć"
	local walk = state == "walk"
	local flying = cast.flying or state == "flight"
	local speed = if walk then def.moveSpeed else 0
	local asset = MonsterAssets[id]
	local headY = (asset.hipHeight + asset.rootSize[2] / 2 + 3) * rig.size
	local rootX, rootZ, landed = 0, 0, false
	local rootY = if flying then FLIGHT else 0
	local bones = skel.bones
	local weapon = rig.weapon

	-- (dt of the simulation: two steps a film frame)
	local dt = 1 / SIM
	local steps = n * (SIM / FILM)
	local paths: { [string]: number } = {}
	local warm = math.ceil(WARM * SIM)
	local frames = {}
	local m = {
		slide = 0,
		slideTotal = 0,
		slideFoot = "",
		under = 0,
		underFoot = "",
		jump = 0,
		jumpKey = "",
		jumpAt = 0,
		peak = 0,
		peakAt = 0,
		clip = 0,
		clipSeconds = 0,
		clipWhat = "",
		still = 0,
		tipLow = math.huge,
	}
	local lastPosed: BipedPose.Posed? = nil
	local lastAt: { [string]: Vec }? = nil
	local lastTip: Vec? = nil
	local contact: { [string]: Vec? } = {} -- where each planted foot came down
	local lastFoot: { [string]: Vec? } = {}
	local stance: { [string]: Vec }? = nil
	local stillRun = 0
	local gather, gatherAt = 0, 0
	local track: { { t: number, d: number } } = {}
	local tipAtHit: Vec? = nil
	local hipsLow, hipsHigh, hipsFar = math.huge, -math.huge, 0
	local phases: { { number } } = {}
	local torsoR = len(sub(bones.LeftArm.pos, bones.RightArm.pos)) * 0.36
	local headR = len(sub(bones.Head.pos, bones.Neck.pos)) * 0.9
	local strike = if action then math.min(action.strike, strikeAt * 0.7) else 0

	-- the moments compared between actions (joints about the hips, leg lengths)
	local marks: { number } = {}
	if action then
		for i = 1, 8 do
			table.insert(marks, (strikeAt - strike) * i / 8)
		end
		for i = 1, 3 do
			table.insert(marks, strikeAt - strike + strike * i / 3)
		end
		for i = 1, 4 do
			table.insert(marks, strikeAt + (cast.hold or 0) + (action.follow + action.recover * 0.4) * i / 4)
		end
	end
	local nextMark = 1

	for i = -warm, steps do
		local t = -pre + i * dt
		if action and cast.arc and not landed and t >= strikeAt - 1e-6 and run.reach then
			-- (the hit frame still flies: the server's teleport reaches the client with the blow; from the next one on
			-- the root is there and the reach is dropped)
			if t > strikeAt + 1e-6 then
				landed = true
				rootX, rootZ = rootX + run.reach[1], rootZ + run.reach[3]
				run.reach = nil
			end
		end
		if walk then
			rootZ -= speed * dt
		end
		local flinchAt, side = nil, nil
		if state == "flinch" then
			local k = math.clamp(math.floor(t), 0, 2)
			flinchAt = k
			side = ({ "front", "left", "back" })[k + 1]
		end
		local playerZ = if walk then rootZ - cast.dist else -cast.dist
		local input: any = {
			now = 100 + t,
			dt = dt,
			speed = speed,
			yawRate = 0,
			combat = not dead and state ~= "idle",
			action = nil,
			look = if dead or state == "idle" then nil else { -rootX, 3 - headY - rootY, playerZ - rootZ },
			snap = i == -warm,
			flying = flying,
			gait = if state == "idle" then nil else "run",
			hitAt = if flinchAt and t >= 0 then 100 + flinchAt else nil,
			hitSide = side,
			enraged = state == "enraged",
			shielded = state == "shielded",
		}
		if run and t >= -1e-9 then
			run.start = 100
			input.action = run
		end
		local posed = mod.step(inst, input)
		local world, at = solve(rig, posed)
		if id == "vaelgrath" then
			at.Tail = add(at.Hips, apply(world.Hips, { 0, -0.5 * L, 2 * L }))
		end
		for _, p in at do
			p[1] += rootX
			p[2] += rootY
			p[3] += rootZ
		end
		local tip: Vec, grip: Vec? = at.RightHand, nil
		if weapon then
			local w, h = world[weapon.hand], at[weapon.hand]
			local g = add(h, apply(w, sub(weapon.grip, bones[weapon.hand].pos)))
			local d = apply(w, weapon.dir)
			grip = g
			tip = { g[1] + d[1] * weapon.length, g[2] + d[2] * weapon.length, g[3] + d[3] * weapon.length }
		else
			tip = at[striker or "RightHand"]
		end
		if i >= 0 then
			if t >= -1e-9 and t <= length then
				-- the feet in the world
				for _, s in { "Right", "Left" } do
					local toe, ankle = at[s .. "ToeBase"] or at[s .. "Foot"], at[s .. "Foot"]
					local toeRest = (bones[s .. "ToeBase"] or bones[s .. "Foot"]).pos[2] + rootY
					local ankleRest = bones[s .. "Foot"].pos[2] + rootY
					local sunk = math.max(toeRest - toe[2], ankleRest - 0.05 * L - ankle[2])
					if sunk > m.under then
						m.under, m.underFoot = sunk, s
					end
					local prev = lastFoot[s]
					local onGround = not flying and toe[2] - toeRest < 0.015 * L and ankle[2] - ankleRest < 0.05 * L
					if onGround and prev and not (landed and math.abs(prev[3] - toe[3]) > 5) then
						m.slideTotal += len({ toe[1] - prev[1], 0, toe[3] - prev[3] })
						local from = contact[s] or prev
						contact[s] = from
						local off = len({ toe[1] - from[1], 0, toe[3] - from[3] })
						if off > m.slide then
							m.slide, m.slideFoot = off, s
						end
					else
						contact[s] = nil
					end
					lastFoot[s] = toe
				end
				if lastPosed then
					for key, entry in posed do
						local p = lastPosed[key]
						if p then
							local rel = mul(transpose(p.rot), entry.rot)
							local a = math.deg(math.acos(math.clamp((rel[1] + rel[5] + rel[9] - 1) / 2, -1, 1)))
							if a > m.jump then
								m.jump, m.jumpKey, m.jumpAt = a, key, t
							end
						end
					end
				end
				if lastTip and not (landed and len(sub(tip, lastTip)) > 8) then
					local v = len(sub(tip, lastTip)) / dt
					if v > m.peak then
						m.peak, m.peakAt = v, t
					end
				end
				-- hands and weapon through the body
				local a, b = at.Hips, at.Neck
				local ab = sub(b, a)
				local ab2 = ab[1] * ab[1] + ab[2] * ab[2] + ab[3] * ab[3]
				local deepest = 0
				local function probe(p: Vec, r: number, what: string)
					local ap = sub(p, a)
					local k = math.clamp((ap[1] * ab[1] + ap[2] * ab[2] + ap[3] * ab[3]) / ab2, 0, 1)
					local d1 = torsoR + r - len(sub(ap, { ab[1] * k, ab[2] * k, ab[3] * k }))
					local d2 = headR + r - len(sub(p, at.Head))
					local d = math.max(d1, d2)
					if d > deepest then
						deepest = d
						if d > m.clip then
							m.clip, m.clipWhat = d, what
						end
					end
				end
				probe(at.LeftHand, 0, "lewa dłoń")
				probe(at.RightHand, 0, "prawa dłoń")
				if weapon and grip then
					for k = 1, 5 do
						local u = 0.2 + 0.16 * k
						local d = sub(tip, grip)
						probe({ grip[1] + d[1] * u, grip[2] + d[2] * u, grip[3] + d[3] * u }, 0, "broń")
					end
				end
				if deepest > 0.03 * L then
					m.clipSeconds += dt
				end
				m.tipLow = math.min(m.tipLow, tip[2])
				hipsLow, hipsHigh = math.min(hipsLow, at.Hips[2]), math.max(hipsHigh, at.Hips[2])
				if stance and lastAt then
					local moved, away = 0, 0
					for _, key in PROBE do
						moved += len(sub(sub(at[key], at.Hips), sub(lastAt[key], lastAt.Hips))) / #PROBE
						away += len(sub(sub(at[key], at.Hips), sub(stance[key], stance.Hips))) / #PROBE
					end
					moved += len(sub(at.Hips, lastAt.Hips)) * 0.5
					away += len(sub(at.Hips, stance.Hips)) * 0.5
					hipsFar = math.max(hipsFar, math.abs(at.Hips[3] - stance.Hips[3] - rootZ))
					if action and t < strikeAt - strike then
						table.insert(track, { t = t, d = away / L })
						gather = math.max(gather, away / L)
						stillRun = if moved / dt < 0.08 * L then stillRun + dt else 0
						m.still = math.max(m.still, stillRun)
					end
				end
				if action and math.abs(t - strikeAt) < dt * 0.6 then
					tipAtHit = tip
				end
				while nextMark <= #marks and t >= marks[nextMark] - 1e-6 do
					local sample = {}
					for _, key in PROBE do
						local d = sub(at[key], at.Hips)
						for _, x in d do
							table.insert(sample, x / L)
						end
					end
					table.insert(sample, (at.Hips[2] - bones.Hips.pos[2]) / L)
					table.insert(phases, sample)
					nextMark += 1
				end
			end
			if t <= 1e-9 then
				stance = at
			end
			if i % (SIM / FILM) == 0 then
				local b: { [string]: { number } } = {}
				for _, key in KEYS do
					local p, w = at[key], world[key]
					if p then
						local row = { round(p[1], 3), round(p[2], 3), round(p[3], 3) }
						for _, x in w do
							table.insert(row, round(x, 4))
						end
						b[key] = row
					end
				end
				table.insert(frames, {
					t = round(t, 4),
					root = { rootX, rootY, rootZ },
					player = { 0, playerZ },
					tip = { round(tip[1], 3), round(tip[2], 3), round(tip[3], 3) },
					fade = if spirit then round(SpiritMotion.fade(inst), 3) else nil,
					jaw = if action then round(jawOpen(id, cast.name, action, strikeAt, math.max(0, t)), 1) else nil,
					b = b,
				})
			end
		end
		-- (the way of each limb through the strike, about the body)
		if lastAt and not weapon and not striker and t > strikeAt - strike and t <= strikeAt + 1e-6 then
			for _, key in STRIKERS[id] or HANDS do
				local d = len(sub(sub(at[key], at.Hips), sub(lastAt[key], lastAt.Hips)))
				paths[key] = (paths[key] or 0) + d
			end
		end
		lastPosed, lastAt, lastTip = posed, at, tip
	end
	if not weapon and not striker then
		local best, most = "RightHand", 0
		for key, way in paths do
			if way > most then
				best, most = key, way
			end
		end
		return play(id, cast, label, best)
	end
	for _, e in track do
		if e.d >= gather * 0.3 then
			gatherAt = e.t
			break
		end
	end
	local rest: { [string]: Vec } = {}
	for key, bone in bones do
		rest[key] = bone.pos
	end
	local metrics: any = {
		legLength = round(L, 2),
		striker = if weapon then "broń" else striker,
		slide = round(m.slide, 2),
		slideFoot = m.slideFoot,
		slideTotal = round(m.slideTotal, 2),
		under = round(m.under, 2),
		underFoot = m.underFoot,
		jump = round(m.jump, 1),
		jumpKey = m.jumpKey,
		jumpAt = round(m.jumpAt, 2),
		windup = cast.windup,
		strikeEnd = round(strikeAt, 3),
		peakAt = round(m.peakAt, 3),
		peak = round(m.peak, 1),
		clip = round(m.clip, 2),
		clipSeconds = round(m.clipSeconds, 2),
		clipWhat = m.clipWhat,
		gather = round(gather, 3),
		gatherAt = round(gatherAt, 2),
		still = round(m.still, 2),
		hipsDrop = round((hipsHigh - hipsLow) / L, 2),
		hipsTravel = round(hipsFar / L, 2),
		tipLow = round(m.tipLow, 2),
		tipAtHit = tipAtHit and { round(tipAtHit[1], 1), round(tipAtHit[2], 1), round(-tipAtHit[3], 1) },
	}
	return {
		id = label,
		boss = id,
		name = cast.name,
		what = cast.what,
		note = cast.note,
		state = state,
		estimated = rig.estimated,
		floats = spirit,
		flying = flying,
		fps = FILM,
		hit = if action then strikeAt else nil,
		windup = if action then cast.windup else nil,
		hold = cast.hold,
		length = length,
		segments = if action
			then {
				A = strikeAt - strike,
				S = strikeAt,
				H = strikeAt + (if action.channel then cast.hold or 0 else 0),
				F = strikeAt + (if action.channel then cast.hold or 0 else 0) + action.follow,
				R = length,
			}
			else nil,
		clip = if action and action.clip then action.clip.name else nil,
		areas = cast.areas,
		dist = cast.dist,
		height = rig.height,
		scale = rig.scale,
		rest = rest,
		weapon = rig.weapon,
		metrics = metrics,
		phases = phases,
		frames = frames,
	}
end

---------------------------------------------------------------- what to film

local out = process.args[1] or error("dump.luau <out.json> <boss[:what[=file]]> ...")
type Job = { boss: string, cast: Casts.Cast, label: string, path: string? }
local jobs: { Job } = {}

local function same(a: Casts.Cast, b: Casts.Cast): boolean
	return a.name == b.name and math.abs(a.hit - b.hit) < 0.05 and math.abs((a.hold or 0) - (b.hold or 0)) < 0.05
end

for i = 2, #process.args do
	local arg = process.args[i]
	local head, path = string.match(arg, "^([^=]+)=(.+)$")
	local id, what = string.match(head or arg, "^([%w_]+):(.+)$")
	id = id or arg
	assert(Bosses.byId[id], `unknown boss '{id}'`)
	local casts = Casts.of(id)
	local style = BipedStyles.get(MonsterAssets[id].motion :: string) :: any
	if not what then
		local done: { Casts.Cast } = {}
		local named: { [string]: boolean } = {}
		for _, c in casts do
			local known = false
			for _, d in done do
				known = known or (same(c, d) and #d.areas == #c.areas)
			end
			if not known then
				table.insert(done, c)
				local label = if named[c.name] then `{c.name}.{string.gsub(c.what, " ", "-")}` else c.name
				named[c.name] = true
				table.insert(jobs, { boss = id, cast = c, label = `{id}_{label}` })
			end
		end
		local rest = {}
		for name in style.actions do
			if not named[name] then
				table.insert(rest, name)
			end
		end
		table.sort(rest)
		for _, name in rest do
			local c: any = { name = name, what = "nieużywany w walce", windup = 1.2, hit = 1.2, dist = 16, areas = {} }
			table.insert(jobs, { boss = id, cast = c, label = `{id}_{name}` })
		end
		for _, c in Casts.states(id) do
			table.insert(jobs, { boss = id, cast = c, label = `{id}_stan-{c.name}` })
		end
	else
		local pick: Casts.Cast? = nil
		-- (an attack or a pattern by its own id first: it names one timing; then the action's first)
		for _, field in { "what", "name" } do
			for _, c in casts do
				if not pick and (c :: any)[field] == what then
					pick = c
				end
			end
		end
		for _, c in Casts.states(id) do
			if not pick and (c.name == what or `stan-{c.name}` == what) then
				pick = c
			end
		end
		if not pick then
			local swap = ((require("../../../src/shared/Data/BossTuning") :: any).patterns[id] or {}).replace or {}
			for _, c in casts do
				if swap[what] and c.what == swap[what] then
					pick = c
				end
			end
		end
		if not pick and (style.actions[what] or path) then
			pick = { name = what, what = "nieużywany w walce", windup = 1.2, hit = 1.2, dist = 16, areas = {} } :: any
		end
		if not pick then
			error(`{id}: no action, attack, pattern or state '{what}'`)
		end
		local suffix = if path then "@" .. (string.match(path, "([^/]+)%.luau$") or "plik") else ""
		table.insert(jobs, { boss = id, cast = pick, label = `{id}_{what}{suffix}`, path = path })
	end
end

local films = {}
for _, job in jobs do
	local style = BipedStyles.get(MonsterAssets[job.boss].motion :: string) :: any
	local old = style.actions[job.cast.name]
	if job.path then
		style.actions[job.cast.name] = fileAction(job.boss, job.cast.name, job.path)
	end
	local film = play(job.boss, job.cast, job.label)
	style.actions[job.cast.name] = old
	table.insert(films, film)
end

-- the nearest other action of the same boss (a copy: under 0.05 of a leg)
for _, f in films do
	local best, who = math.huge, nil
	for _, g in films do
		if f ~= g and f.boss == g.boss and f.name ~= g.name and #f.phases > 0 and #f.phases == #g.phases then
			local sum, count = 0, 0
			for k, a in f.phases do
				for j, x in a do
					sum += (x - g.phases[k][j]) ^ 2
					count += 1
				end
			end
			local d = math.sqrt(sum / count * 3)
			if d < best then
				best, who = d, g.name
			end
		end
	end
	if who then
		f.metrics.near, f.metrics.nearBy = who, round(best, 3)
	end
end
for _, f in films do
	f.phases = nil
	local m = f.metrics
	print(`{f.id}  [{f.what}{if f.clip then ", klip " .. f.clip else ""}]{if f.note then "  !! " .. f.note else ""}`)
	if f.hit then
		print(
			`  windup {round(m.windup, 2)} s, cios {m.strikeEnd} s, najszybszy czubek {m.peakAt} s ({m.peak} st./s), hold {round(
				f.hold or 0,
				2
			)}, całość {round(f.length, 2)} s`
		)
		if math.abs(m.strikeEnd - m.windup) > 0.03 then
			print(`  !! cios mija się z serwerem o {round(m.strikeEnd - m.windup, 2)} s`)
		end
		local p = m.tipAtHit
		print(
			`  zamach {m.gather} nogi, widać od {m.gatherAt} s, bezruch w zapowiedzi {m.still} s; w ciosie {m.striker}: przód {p and p[3]}, bok {p and p[1]}, wys. {p and p[2]}`
		)
	end
	print(
		`  ślizg {m.slide} st. ({m.slideFoot}), stopa pod ziemią {m.under} st., skok stawu {m.jump}°/klatkę ({m.jumpKey}, {m.jumpAt} s), biodra góra-dół {m.hipsDrop} przód {m.hipsTravel} nogi`
	)
	print(
		`  w tułowiu: {if m.clip > 0 then `{m.clipWhat} {m.clip} st., {m.clipSeconds} s` else "nic"}{if m.near
			then `; najbliższy ruch: {m.near} ({m.nearBy})`
			else ""}`
	)
end
fs.writeFile(out, serde.encode("json", films))
print(`{#films} films -> {out}`)
