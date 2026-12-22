--!strict
-- Skill-motion film (animacje umiejętności, 2026-12-22): samples Data/SkillMotions through Logic/SkillPose at a fixed
-- frame rate, so tools/anim/film/render.py can film each motion on body B in the cloud.
-- Usage: lune run tools/anim/film/dump.luau <out.json> [fps] [id ...] [id=path ...]   (no ids = every motion)
-- `id=path` films a new version of a motion: path (from the repo root, e.g. art/zespol/animacje/x/v1a.luau) is a
-- module returning a Data/SkillMotions Motion (self-contained; the motion's events must stay the same).
-- `id#weapon` (also `id#weapon=path`) films it with another weapon and that weapon's variant, e.g. mightyStrike#sword2h.
-- A channel (`loop`) is played until loop.to + 1.2 s. Joints the motion never moves are left out (rest in the film).

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local SkillMotions = require("../../../src/shared/Data/SkillMotions")
local SkillPose = require("../../../src/shared/Logic/SkillPose")
local Skills: any = require("../../../src/shared/Data/Skills")

local SkillPools: any = require("../../../src/shared/Data/SkillPools")
local AttackMotions: any = require("../../../src/shared/Data/AttackMotions")

-- the weapon a skill is cast with: its pool's first main weapon (common skills: the class's default pool); Mages
-- are filmed with a staff (every Mage pool takes wands and staffs)
local weaponOf: { [string]: string } = {}
local poolOf: { [string]: string } = {}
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
	for _, s in (require("../../../src/shared/Data/Skills") :: any).byClass[cls] do
		if not weaponOf[s.id] then
			weaponOf[s.id] = default
			poolOf[s.id] = "common"
		end
	end
end

local classOf: { [string]: string } = {}
for cls, list in Skills.byClass do
	for _, s in list do
		classOf[s.id] = cls
	end
end

local out = process.args[1] or "film.json"
local fps = tonumber(process.args[2]) or 30
local ids: { string } = {}
local overrides: { [string]: any } = {}
local labels: { [string]: string } = {}
for i = 3, #process.args do
	local arg = process.args[i]
	local id, path = string.match(arg, "^([%w_#]+)=(.+)$")
	if id and path then
		local name = (string.match(path, "([^/]+)%.luau$") or path)
		local key = `{id}@{name}`
		overrides[key] = require("../../../" .. string.gsub(path, "%.luau$", ""))
		labels[key] = id
		table.insert(ids, key)
	else
		table.insert(ids, arg)
	end
end
if #ids == 0 then
	for id in SkillMotions.motions do
		table.insert(ids, id)
	end
	table.sort(ids)
end

local result = {}
for _, id in ids do
	local full = labels[id] or id
	local skillId = string.match(full, "^[^#]+") :: string
	local base = overrides[id] or SkillMotions.motions[skillId]
	if not base then
		error("unknown motion " .. id)
	end
	local old = SkillMotions.motions[skillId]
	if overrides[id] and old then
		for _, e in { "hit", "release", "land", "lock" } do
			if (old :: any)[e] ~= (base :: any)[e] then
				error(`{id}: event {e} changed ({(old :: any)[e]} -> {(base :: any)[e]}); server times are fixed`)
			end
		end
	end
	local weapon = string.match(full, "#([%w]+)$") or weaponOf[skillId]
	local motion = SkillPose.pick(base, { weapon = weapon and AttackMotions.byWeapon[weapon] })
	local loopUntil = if motion.loop then motion.loop.to + 1.2 else nil
	local duration = SkillPose.duration(motion, loopUntil) + 0.25
	local frames = {}
	local weights = {}
	local n = math.ceil(duration * fps)
	-- the event falls exactly on a frame: the film starts up to one frame into the motion
	local event = motion.hit or motion.release or motion.land or 0
	local offset = event % (1 / fps)
	if offset > 1 / fps - 1e-4 then
		offset = 0
	end
	for f = 0, n do
		local pose, weight = SkillPose.sample(motion, f / fps + offset, { loopUntil = loopUntil })
		local frame = {}
		for joint, v in pose do
			local scaled = {}
			for i, x in v do
				scaled[i] = x * weight
			end
			frame[joint] = scaled
		end
		frames[f + 1] = frame
		weights[f + 1] = weight
	end
	table.insert(result, {
		id = id,
		class = classOf[skillId],
		weapon = weapon,
		pool = poolOf[skillId],
		variant = motion ~= base,
		fps = fps,
		duration = duration,
		offset = offset,
		hit = motion.hit and motion.hit - offset,
		release = motion.release and motion.release - offset,
		land = motion.land and motion.land - offset,
		loop = motion.loop,
		trail = motion.trail,
		clip = motion.clip and motion.clip.id or nil,
		frames = frames,
		weights = weights,
	})
end
fs.writeFile(out, serde.encode("json", result))
print(`{#result} motions -> {out}`)
