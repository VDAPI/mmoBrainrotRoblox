--!strict
-- mounts.json (S97, DESIGN-15 §2 / §6): the riding numbers (Config.Mount), every published mount (2026-12-15: its tier
-- and speed range, where it comes from, the chance, kills and sure kill of a boss mount, the swatch of its look), the
-- levels 1..maxLevel of every tier (speed, mounting, Condition, the shoeing from Data/Mounts.UPGRADE) and the mount skins (Data/Cosmetics kind "mountskin": shop,
-- boss or quest, never a price). Reads Data/Mounts, Config, Logic/Mounts, Data/Cosmetics, Data/Bosses and the quest
-- titles; NEVER Data/Products: a premium mount (source "premium") is left out always, like every `wiki == false` one.

local Config = require("../../src/shared/Config")
local Cosmetics = require("../../src/shared/Data/Cosmetics")
local MountData = require("../../src/shared/Data/Mounts")
local MountLogic = require("../../src/shared/Logic/Mounts")
local Names = require("./Names")
local Schema = require("./Schema")

local S = Schema
local arr, rec = S.arr, S.rec

local Mounts = {}

S.file(
	"mounts",
	rec("MountsFile", {
		config = rec("MountConfig", {
			minLevel = "int",
			maxLevel = "int",
			baseMul = "number",
			maxMul = "number",
			tierStep = "number",
			mountTime = "number",
			mountTimeFast = "number",
			fastFromLevel = "int",
			gearOnMount = "number",
			ridePerStuds = "int",
			rideDaily = "int",
			oatsCond = "int",
			oatsPerDay = "int",
			oatsGoldPerLevel = "int",
		}),
		mounts = arr(rec("Mount", {
			id = "string",
			name = "name",
			["desc?"] = "name",
			tier = "int",
			minMul = "number",
			maxMul = "number",
			source = "string",
			["boss?"] = "ref:bosses",
			["chance?"] = "number",
			["kills?"] = "int",
			["pity?"] = "int",
			color = "color",
			["color2?"] = "color",
		})),
		levels = arr(rec("MountLevel", {
			tier = "int",
			level = "int",
			speedMul = "number",
			mountTime = "number",
			["cond?"] = "int",
			["charLevel?"] = "int",
			["gold?"] = "int",
			["materials?"] = arr(rec("MountMaterial", { id = "ref:items", n = "int" })),
		})),
		skins = arr(rec("MountSkin", {
			id = "string",
			name = "name",
			["mount?"] = "string", -- the only mount that wears it
			source = "string",
			["boss?"] = "ref:bosses",
			["chance?"] = "number",
			["quest?"] = "name",
		})),
	})
)

local function round(n: number, digits: number): number
	local k = 10 ^ digits
	return math.floor(n * k + 0.5) / k
end

-- The boss that drops a mount skin and its chance (Data/Mounts.BOSS_DROPS).
local function skinDrop(id: string): (string?, number?)
	for bossId, drop in MountData.BOSS_DROPS do
		if drop.skin == id then
			return bossId, drop.skinChance
		end
	end
	return nil, nil
end

function Mounts.build(ctx: any): any
	local M = Config.Mount
	local mounts = {}
	for _, def in MountData.list do
		-- premium mounts never (whatever their product says), unpublished ones neither
		if def.source == "premium" or def.wiki == false or ctx.hidden[def.id] then
			continue
		end
		local drop = if def.source == "boss" and def.boss then MountData.BOSS_DROPS[def.boss] else nil
		local chance = if drop and drop.mount == def.id then drop.mountChance else nil
		table.insert(mounts, {
			id = def.id,
			name = Names.of(def.nameKey),
			desc = Names.opt(`mount.{def.id}.desc`),
			tier = def.tier,
			minMul = round(MountLogic.speedMul(def.id, 1), 4),
			maxMul = round(MountLogic.maxMulOf(def.id), 4),
			source = def.source,
			boss = if def.source == "boss" and def.boss and not ctx.hidden[def.boss] then def.boss else nil,
			chance = chance,
			kills = if chance then math.floor(MountLogic.expectedKills(chance) + 0.5) else nil,
			pity = if chance then MountLogic.pityKills(chance) else nil,
			color = def.look.colors.base,
			color2 = def.look.colors.accent,
		})
	end
	local levels = {}
	for tier = 1, #MountData.UPGRADE do
		local steps = MountData.UPGRADE[tier]
		for level = 1, M.maxLevel do
			local step = if level >= 2 then steps[level] else nil
			local materials = nil
			if step then
				materials = {}
				for _, m in step.materials do
					table.insert(materials, { id = m.id, n = m.n })
				end
			end
			table.insert(levels, {
				tier = tier,
				level = level,
				speedMul = round(MountLogic.tierMul(tier, level), 4),
				mountTime = MountLogic.mountTime(level),
				cond = MountData.CONDITION.toLevel[level],
				charLevel = if step then step.level else nil,
				gold = if step then step.gold else nil,
				materials = materials,
			})
		end
	end
	local skins = {}
	for _, c in Cosmetics.list do
		if c.kind ~= "mountskin" or ctx.hidden[c.id] then
			continue
		end
		local obtain = c.obtain
		local bossId, chance = skinDrop(c.id)
		local source = if obtain and obtain.boss then "boss" elseif obtain and obtain.quest then "quest"
			elseif obtain and obtain.arena then "arena"
			else "shop"
		table.insert(skins, {
			id = c.id,
			name = Names.of(c.nameKey),
			mount = c.mount,
			source = source,
			boss = if source == "boss" then bossId or (obtain and obtain.boss) else nil,
			chance = if source == "boss" then chance else nil,
			quest = if source == "quest"
					and obtain
					and obtain.quest
				then Names.of(`quest.{obtain.quest}.title`)
				else nil,
		})
	end
	return {
		config = {
			minLevel = M.minLevel,
			maxLevel = M.maxLevel,
			baseMul = M.baseMul,
			maxMul = round(MountLogic.tierMul(#MountData.UPGRADE, M.maxLevel), 4),
			tierStep = M.tierStep,
			mountTime = M.mountTime,
			mountTimeFast = M.mountTimeFast,
			fastFromLevel = M.fastFromLevel,
			gearOnMount = M.gearOnMount,
			ridePerStuds = MountData.CONDITION.ridePerStuds,
			rideDaily = MountData.CONDITION.rideDaily,
			oatsCond = MountData.OATS.cond,
			oatsPerDay = MountData.OATS.perDay,
			oatsGoldPerLevel = MountData.OATS.goldPerLevel,
		},
		mounts = mounts,
		levels = levels,
		skins = skins,
	}
end

return Mounts
