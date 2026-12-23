--!strict
-- Test helper (S114, B4): the three layers of a skill's look (DESIGN-16 §2.6) and the signature that tells two skills
-- of one class apart (§2.7). Not a spec: tests/skillmotion.spec reads it.
--   PIECE_LAYER  every SkillVfx piece -> "core" (the flash), "body" (the skill's shape) or "trail" (what stays a moment)
--   layersOf     the layers of an entry: every list (impact, trigger, allies, strike), an object and a projectile
--                (body)
--   LAYER_EXCEPT skills allowed to miss a layer, with the reason
--   signature    silhouette at the event (6 joints, angles to 30°, the lift to 0.5 stud), whole-body flags over all keys
--                and the set of pieces; a duplicate = two skills of one class equal in all three
--   PIECE_COST   what one piece may hold at once (Vfx/Library): emitters, beams, lights, decals / ground images; a
--                cast's sum stays within Config.Vfx.perCast
--   beamLoadOf   owner 2026-11-10: what a cast's pieces hold against the beam limit (beams and ground images)
--   juiceCost    owner 2026-11-10: what the skill juice of one cast (Vfx/Juice) holds at once at its peak (the
--                flare, a full punch and the beats landing with it), the same columns; it stays within
--                Config.Vfx.juice.perCast

local Config = require("../src/shared/Config")
local SgVfxPieces = require("../src/shared/Data/SgVfxPieces")
local SkillJuice = require("../src/shared/Logic/SkillJuice")
local SkillMotions = require("../src/shared/Data/SkillMotions")
local SkillPose = require("../src/shared/Logic/SkillPose")
local SkillVfx = require("../src/shared/Data/SkillVfx")

local SkillLooks = {}

export type Layer = "core" | "body" | "trail"

SkillLooks.PIECE_LAYER = {
	falcon = "body",
	snare = "body", -- S115
} :: { [string]: Layer }

-- Skills allowed to miss a layer (reason). Every class is held to three layers (S114 Warrior and Cleric, S115 Hunter
-- and Mage).
SkillLooks.LAYER_EXCEPT = {
	camouflage = "no flash: the core is the short smoke puff the hunter vanishes into",
} :: { [string]: string }

-- What a piece may hold at once at its peak on a PC near the camera (emitter / beam / light / decal-or-ground-image
-- holders and PointLights of Vfx/Library; plain parts are not counted, the pool takes them back at once).
export type Cost = { emitters: number, beams: number, lights: number, decals: number }
local function c(emitters: number, beams: number, lights: number, decals: number): Cost
	return { emitters = emitters, beams = beams, lights = lights, decals = decals }
end
SkillLooks.PIECE_COST = {
	falcon = c(1, 0, 0, 0),
	snare = c(0, 0, 0, 0), -- S115: plain parts
} :: { [string]: Cost }

-- every skill's own pieces (Data/SgVfxPieces) bring their layer and cost
for name, spec in SgVfxPieces do
	if spec.phase == "impact" then
		SkillLooks.PIECE_LAYER[name] = spec.layer
		SkillLooks.PIECE_COST[name] = spec.cost
	end
end

-- Every piece name of an entry (each list once per name), the object and the projectile as their own names.
local function pieces(entry: SkillVfx.Entry): { string }
	local out: { string } = {}
	local seen: { [string]: boolean } = {}
	local function add(name: string)
		if not seen[name] then
			seen[name] = true
			table.insert(out, name)
		end
	end
	for _, list in { entry.impact, entry.trigger or {}, entry.allies or {}, entry.strike or {} } do
		for _, name in list do
			add(name)
		end
	end
	return out
end
SkillLooks.pieces = pieces

function SkillLooks.layersOf(entry: SkillVfx.Entry): { [Layer]: boolean }
	local out: { [Layer]: boolean } = {}
	for _, name in pieces(entry) do
		local layer = SkillLooks.PIECE_LAYER[name]
		if layer then
			out[layer] = true
		end
	end
	if entry.object ~= nil or entry.projectile ~= nil then
		out.body = true
	end
	return out
end

-- The cost of one cast's impact (every piece of the impact list once; later waves replay the same holders).
function SkillLooks.costOf(entry: SkillVfx.Entry): Cost
	local total = c(0, 0, 0, 0)
	for _, name in entry.impact do
		local cost = SkillLooks.PIECE_COST[name]
		if cost then
			total.emitters += cost.emitters
			total.beams += cost.beams
			total.lights += cost.lights
			total.decals += cost.decals
		end
	end
	return total
end

-- What one cast's impact holds against the device's beam limit: its beams and its ground images (every piece's
-- decals column holds "surface" holders, which Vfx/Pool counts against the beam limit).
function SkillLooks.beamLoadOf(entry: SkillVfx.Entry): number
	local load = 0
	for _, name in entry.impact do
		local cost = SkillLooks.PIECE_COST[name]
		if cost then
			load += cost.beams + cost.decals
		end
	end
	return load
end

-- Owner 2026-11-10 (skill juice; in group fights on a phone the juice took the pools the skills' own pieces need): what
-- a flare and a punch hold at once, in the columns of PIECE_COST. The flare: its core, its motes (emitters) and its
-- light; the punch: its core, rays, spray, puff and chips (emitters), its lightning arcs (beams), its light and its
-- ground ring (a ground image).
function SkillLooks.juiceOf(flare: SkillJuice.Layers?, punch: SkillJuice.Layers): Cost
	local total = c(1, punch.arcs, 0, if punch.ring then 1 else 0) -- the punch's core always plays
	for _, on in { punch.rays, punch.spray > 0, punch.puff > 0, punch.chips > 0 } do
		if on then
			total.emitters += 1
		end
	end
	if punch.light then
		total.lights += 1
	end
	if flare then
		total.emitters += if flare.motes > 0 then 2 else 1 -- the flare's core always plays
		if flare.light then
			total.lights += 1
		end
	end
	return total
end

-- The view that plays the most juice: our own skill near the camera on high on a PC (a phone and lower levels play
-- fewer particles, never more layers).
SkillLooks.JUICE_VIEW = { quality = "high", simple = false, own = true, touch = false } :: SkillJuice.View

-- Elements the look of a skill can take: its own (false) and every weapon element of an adaptive look (the event's
-- `el`, Logic/SkillJuice.plan).
SkillLooks.JUICE_ELEMENTS = { false, "fire", "ice", "lightning", "poison" } :: { any }

-- The juice of one cast of `skill` (its look `entry`) taking `element` (false = the skill's own) as `view` sees it
-- (default JUICE_VIEW) at its peak: the flare, the punch in full and the beats (core and ring, a step lighter) of the
-- Config.Vfx.juice.beats punches that may land with it (review 2026-11-10: Snarefield's snares, a chain's links, a
-- heal's further targets, a trap's springs; Logic/SkillJuice.momentPunch plays nothing past them). Every skill is
-- counted with them: items and nodes can add targets to any skill. A later wave, strike or shot (0.15 s after the
-- one before and more) is a beat too, in that moment or one of its own; the juice never takes the reserve of a
-- device's limit (Config.Vfx.juice.reserve), so whatever overlaps gives way to the pieces.
function SkillLooks.juiceCost(
	skill: SkillJuice.SkillLike,
	entry: SkillJuice.EntryLike?,
	element: any,
	view: SkillJuice.View?
): Cost
	local plan = SkillJuice.plan(skill, entry, element)
	local v = view or SkillLooks.JUICE_VIEW
	local total = SkillLooks.juiceOf(
		SkillJuice.flareLayers(plan.weight, v),
		SkillJuice.punchLayers(plan.style, plan.weight, v, plan.support, false)
	)
	local beat = SkillLooks.juiceOf(
		nil,
		SkillJuice.punchLayers(plan.style, SkillJuice.lighter(plan.weight), v, plan.support, true)
	)
	for _ = 1, Config.Vfx.juice.beats do
		total.emitters += beat.emitters
		total.beams += beat.beams
		total.lights += beat.lights
		total.decals += beat.decals
	end
	return total
end

local SILHOUETTE_JOINTS = { "rShoulder", "rElbow", "lShoulder", "lElbow", "waist", "root" }

local function round(v: number, step: number): number
	local r = math.floor(v / step + 0.5) * step
	return if r == 0 then 0 else r -- no "-0"
end

-- The moment the signature looks at: the hit (when after the start), else the release, else the loop's start, else
-- the first key.
function SkillLooks.eventTime(motion: SkillMotions.Motion): number
	if motion.hit and motion.hit > 0 then
		return motion.hit
	elseif motion.release then
		return motion.release
	elseif motion.loop then
		return motion.loop.from
	end
	return motion.keys[1].t
end

export type Signature = { silhouette: string, flags: string, effects: string }

function SkillLooks.signature(skillId: string): Signature
	local motion = assert(SkillMotions.get(skillId), skillId)
	local entry = assert(SkillVfx[skillId], skillId)
	local at = SkillLooks.eventTime(motion)
	local loopUntil = if motion.loop then motion.loop.to else nil
	local pose = SkillPose.sample(motion, at, { loopUntil = loopUntil })
	local parts: { string } = {}
	for _, joint in SILHOUETTE_JOINTS do
		local v = pose[joint] or {}
		local text = {}
		for i = 1, 3 do
			table.insert(text, tostring(round(v[i] or 0, 30)))
		end
		if joint == "root" then
			table.insert(text, tostring(round(v[4] or 0, 0.5)))
		end
		table.insert(parts, `{joint}={table.concat(text, ",")}`)
	end
	-- whole-body flags over every key
	local flags: { [string]: boolean } = {}
	local highest, lowest = 0, 0
	for _, key in motion.keys do
		local root = key.pose.root
		if root then
			highest = math.max(highest, root[4] or 0)
			lowest = math.min(lowest, root[4] or 0)
			if math.abs(root[2] or 0) >= 180 then
				flags.spin = true
			end
			if math.abs(root[1] or 0) >= 180 then
				flags.flip = true
			end
			local knee = math.max(key.pose.rKnee and key.pose.rKnee[1] or 0, key.pose.lKnee and key.pose.lKnee[1] or 0)
			if (root[4] or 0) <= -1.1 and knee >= 80 then
				flags.kneel = true
			end
		end
	end
	if highest >= 1.2 then
		flags.jump = true
	end
	if lowest <= -0.6 then
		flags.crouch = true
	end
	local rHip, lHip = pose.rHip, pose.lHip
	if (rHip and rHip[1] >= 40) or (lHip and lHip[1] >= 40) then
		flags.lunge = true
	end
	if motion.loop then
		flags.loop = true
	end
	local flagList = {}
	for name in flags do
		table.insert(flagList, name)
	end
	table.sort(flagList)
	-- effects
	local effects = pieces(entry)
	if entry.projectile then
		table.insert(effects, `projectile:{entry.projectile}`)
	end
	if entry.object then
		table.insert(effects, `object:{entry.object}`)
	end
	if entry.telegraph then
		table.insert(effects, `telegraph:{entry.telegraph}`)
	end
	table.sort(effects)
	return {
		silhouette = table.concat(parts, " "),
		flags = table.concat(flagList, ","),
		effects = table.concat(effects, ","),
	}
end

return SkillLooks
