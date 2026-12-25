--!strict
-- The weapon signatures at given moments, from the game's own data and functions, as JSON for render.py.
--   lune run tools/postac/bron/klatki.luau IN.json OUT.json
-- IN: { { id, weapon, long, t, dt?, path? = { { speed, x, y, z } } } }: `path` = the speed of the weapon's tip and its way
-- in the weapon's frame, frame after frame `dt` seconds apart, the last one at `t`; `down` = the world's down there. Or
-- { arc = { { x, y, z } } }: the places a ribbon went through, the newest first, `dt` apart, `trim`, and `rims` = the way
-- to the outer rim at each (Logic/WeaponFxMotion.rim) -> its beams (`bows`). OUT: `jobs` with the pieces' poses at every
-- `box` = { lo, hi } of the weapon in its frame and `marks` (Data/WeaponWork.Marks) give its working part (Logic/WeaponWork),
-- `work` = Data/WeaponWork.Work, `off` = { weapon, box } an off-hand's. frame of the path (only the last without one), and what the renders need of the data (`styles`, `weapons`, `attacks`).

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local AttackPose = require("../../../src/shared/Logic/AttackPose")
local CharacterLife = require("../../../src/shared/Data/CharacterLife")
local CosmeticStyles = require("../../../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local WeaponFx = require("../../../src/shared/Data/WeaponFx")
local WeaponFxMotion = require("../../../src/shared/Logic/WeaponFxMotion")
local WeaponLooks = require("../../../src/shared/Data/WeaponLooks")
local WeaponMount = require("../../../src/shared/Logic/WeaponMount")
local WeaponWork = require("../../../src/shared/Logic/WeaponWork")
local WorkData = require("../../../src/shared/Data/WeaponWork")

local function work(of: any, id: string): any
	local seat = WeaponWork.of(of.weapon, of.box[1], of.box[2], of.marks, of.work)
	local size, rate = WeaponWork.motes(seat)
	local tip, foot = WeaponWork.sweep(seat)
	local style = CosmeticStyles.get(id, "weapon") :: any
	local layers = {}
	for i, l in style.layers do
		layers[i] = WeaponWork.fitted(seat, l)
	end
	local kind = WeaponWork.offhand(of.weapon)
	local places = WeaponWork.places(seat)
	local on = {}
	for i, l in style.layers do
		on[i] = WeaponWork.placesOf(places, l)
	end
	local sheet, sheetWidth = WeaponWork.sheet(seat, WeaponFx.RIBBON.sheet.width)
	return {
		layers = layers,
		on = on,
		haft = WeaponWork.veil(seat, style.glow.haft, style.glow.bare),
		butt = WeaponWork.butt(seat),
		spots = if kind and style.marks then WeaponWork.spots(seat, style.spots) else nil,
		seat = seat,
		places = places,
		size = size,
		rate = rate,
		sweep = { tip, foot },
		sheet = sheet,
		sheetWidth = sheetWidth,
		rim = WeaponWork.rim(seat, sheetWidth, WeaponFx.RIBBON.plain.line.width),
		veil = (if style.marks then WorkData.OFFHAND.marked else WorkData.OFFHAND.veil)[kind or ""],
	}
end

local jobs = serde.decode("json", fs.readFile(process.args[1])) :: { any }
local out = {}
for n, job in jobs do
	if job.arc then
		local ages = {}
		for k in job.arc do
			ages[k] = (k - 1) * job.dt
		end
		if job.rims then
			job.arc, ages = WeaponFxMotion.rim(job.arc, job.rims, ages, WeaponFx.RIBBON.life, job.trim)
			job.trim = false
		end
		out[n] = { bows = WeaponFxMotion.arc(job.arc, ages, WeaponFx.RIBBON.life, WeaponFx.RIBBON.beams, job.trim) }
		continue
	end
	local sign = WeaponFx.get(job.id)
	local fit = work(job, job.id)
	local seat = fit.seat
	local row: any = { frames = {}, swing = 0, work = fit, off = if job.off then work(job.off, job.id) else nil }
	if sign then
		local names = WeaponFx.modelsOf(sign)
		row.models = names
		row.heart = WeaponFxMotion.heart(sign, seat)
		local swing, dt = 0, job.dt or 1 / 60
		local path = job.path or { { 0, 0, 0, 0 } }
		for k, step in path do
			swing = WeaponFxMotion.swing(swing, step[1], dt)
			local poses = {}
			for i in names do
				local way = { step[2], step[3], step[4] }
				local t = job.t + (k - #path) * dt
				poses[i] = WeaponFxMotion.pose(sign, seat, i, t, swing, way, job.down)
			end
			row.frames[k] = { swing = swing, poses = poses }
		end
		row.swing = swing
	end
	out[n] = row
end

local styles = {}
for _, def in Cosmetics.list do
	if def.kind == "weapon" then
		local style = CosmeticStyles.get(def.id, "weapon") :: any
		local pulses = {}
		for k = 0, 600 do
			local f, mix = CosmeticStyles.pulse(style.glow.pulse, k / 60)
			pulses[k + 1] = { f, mix }
		end
		styles[def.id] = {
			color = def.color,
			color2 = def.color2 or def.color,
			style = style,
			before = CosmeticStyles.before[def.id],
			pulses = pulses,
			sign = WeaponFx.get(def.id),
		}
	end
end
local weapons = {}
for id, look in WeaponLooks.list do
	local mount = WeaponLooks.MOUNTS[id]
	if mount and (WeaponFx.SEATS[id] or WeaponWork.offhand(id)) then
		local x, y, z = WeaponMount.basis(mount)
		local asset = WeaponLooks.assets[`{id}_20`]
		-- the first blow of its basic attack, 60 frames a second
		local motion = AttackPose.motionFor(if WeaponFx.SEATS[id] then id else "sword1h")
		local blow = {}
		for k = 0, math.floor(AttackPose.timing(motion).total * 60) do
			local pose, _, weight = AttackPose.sample(motion, k / 60)
			blow[k + 1] = { pose = pose, weight = weight }
		end
		weapons[id] = {
			hand = look.hand,
			basis = { x, y, z },
			at = mount.at or { 0, 0, 0 },
			length = asset.length,
			grip = asset.grip,
			rest = WeaponLooks.REST_POSES[WeaponLooks.restOf(id) or ""],
			stance = CharacterLife.STANCES[CharacterLife.FAMILY[id]],
			seat = WeaponFx.SEATS[id] or { form = "off" },
			blow = blow,
			hit = AttackPose.timing(motion).hitAt,
		}
	end
end
fs.writeFile(
	process.args[2],
	serde.encode("json", {
		jobs = out,
		styles = styles,
		weapons = weapons,
		models = WeaponFx.models,
		ribbon = WeaponFx.RIBBON,
		helmet = WorkData.HELMET,
		edge = WeaponFx.EDGE,
		swing = WeaponFx.SWING,
		tailsFrom = WeaponFx.SWING.tails,
		cover = WorkData.COVER,
		share = WorkData.OFFHAND.share,
		rim = WorkData.OFFHAND.rim,
	})
)
