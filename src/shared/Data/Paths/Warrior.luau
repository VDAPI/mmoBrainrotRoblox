--!strict
-- Warrior tree (drzewka 2.0, owner 2026-12-15: variant A "Shield, Fury, Duel"; docs/zespol/drzewka/KONTRAKT.md, design
-- in zespol/drzewka/wojownik/A/PROJEKT.md). Three exclusive directions: Guardian (tank and party cover), Berserker (area
-- and Fury), Champion (one foe: a boss or a player). Each direction has a trunk of 5 rows (10-33) and splits at 40 into
-- branches of 9 rows; the main branch ends in a keystone with a drawback (60) and its polish (70-90). The old
-- Standard-Bearer is the Guardian's branch `standard` (its title path_standard follows the branch, Logic/Titles).
-- Rank-dependent numbers sit in `values` ({ rank 1, rank max }, linear); passive names the field, in modify.bp a number
-- is { ref = "<field>" }. Hooks: the S64 / S72 names (Logic/Fury, CombatService) plus the drzewka 2.0 hooks listed in
-- art/zespol/drzewka/wojownik/WPISY.md (their value fields are documented there). `reference` and `itemWeights` never
-- reach the wiki. Shape check: lune run tools/tree_check.luau Warrior.

local SkillData = require("../Skills")
local WarriorRules = require("../WarriorRules")
local Types = require("./Types")

type PathNode = Types.PathNode
type TreeRow = Types.TreeRow
type BranchDef = Types.BranchDef
type DirectionDef = Types.DirectionDef
type WeaponReq = Types.WeaponReq
type Rotation = { { [string]: any } }

local SHIELD: WeaponReq = { offhand = { "shield" } }
local ONEHAND: WeaponReq = { main = { "sword1h", "axe1h", "mace1h", "saber1h" } }
local TWOHAND: WeaponReq = { main = { "sword2h", "axe2h", "hammer2h", "spear2h" } }

local function node(dir: string, name: string, kind: string, maxRank: number, glyph: string, fields: any): PathNode
	local out: any = {
		id = `{dir}_{name}`,
		kind = kind,
		maxRank = maxRank,
		glyph = glyph,
		nameKey = `path.{dir}.{name}.name`,
		descKey = `path.{dir}.{name}.desc`,
	}
	for key, value in fields do
		out[key] = value
	end
	return out :: PathNode
end

-- A keystone: one rank, its drawback text under path.<dir>.<name>.drawback.
local function keystone(dir: string, name: string, glyph: string, fields: any): PathNode
	local out: any = node(dir, name, "keystone", 1, glyph, fields)
	out.drawbackKey = `path.{dir}.{name}.drawback`
	return out :: PathNode
end

-- A skill node: the skill's own glyph and texts. `glyph` covers a skill another session adds (Duel).
local function skill(dir: string, skillId: string, glyph: string?): PathNode
	local def = SkillData.get(skillId)
	local out: any = {
		id = `{dir}_{skillId}`,
		kind = "skill",
		maxRank = 1,
		skill = skillId,
		glyph = if def then def.glyph else glyph or "⚔",
		nameKey = `skill.{skillId}.name`,
		descKey = `skill.{skillId}.desc`,
	}
	return out :: PathNode
end

local function needs(n: PathNode, weapon: WeaponReq): PathNode
	local out: any = n
	out.weapon = weapon
	return out :: PathNode
end

local function ref(field: string): any
	return { ref = field }
end

-- PROJEKT §2.1: trunk rows 10 / 15 / 20 (choice) / 26 (skill) / 33, need 0 / 2 / 4 / 6 / 7 in the trunk.
local TRUNK: { any } = {
	{ level = 10, need = 0, kind = "normal" },
	{ level = 15, need = 2, kind = "normal" },
	{ level = 20, need = 4, kind = "choice" },
	{ level = 26, need = 6, kind = "skill" },
	{ level = 33, need = 7, kind = "normal" },
}
-- Branch rows 40 (10 in the trunk), 44 (choice), 48, 52, 56 (choice), 60 keystone, polish 70 / 80 / 90; the need of
-- rows 2..9 counts the branch. Row 4 is a skill row where the branch has a skill (Order to Advance).
local BRANCH: { any } = {
	{ level = 40, need = 10, kind = "normal", scope = "trunk" },
	{ level = 44, need = 2, kind = "choice" },
	{ level = 48, need = 4, kind = "normal" },
	{ level = 52, need = 6, kind = "normal" },
	{ level = 56, need = 7, kind = "choice" },
	{ level = 60, need = 10, kind = "keystone" },
	{ level = 70, need = 11, kind = "polish" },
	-- PROJEKT §2.5: the 80 row is a choice too (1 of 2); the contract has one kind per row, so it is a polish row with
	-- two nodes (WPISY.md: the engine treats a polish row with 2+ nodes as a choice)
	{ level = 80, need = 13, kind = "polish" },
	{ level = 90, need = 15, kind = "polish" },
}

local function trunk(rows: { { PathNode } }): { TreeRow }
	assert(#rows == #TRUNK, "Paths/Warrior: a trunk has 5 rows")
	local out: { TreeRow } = {}
	for i, nodes in rows do
		local shape: any = TRUNK[i]
		table.insert(out, { level = shape.level, need = shape.need, kind = shape.kind, nodes = nodes })
	end
	return out
end

local function branchRows(rows: { { PathNode } }): { TreeRow }
	assert(#rows == #BRANCH, "Paths/Warrior: a branch has 9 rows")
	local out: { TreeRow } = {}
	for i, nodes in rows do
		local shape: any = BRANCH[i]
		local kind = shape.kind
		if i == 4 and nodes[1].kind == "skill" then
			kind = "skill"
		end
		table.insert(out, {
			level = shape.level,
			need = shape.need,
			needScope = shape.scope,
			kind = kind,
			nodes = nodes,
		})
	end
	return out
end

local function branch(dir: string, id: string, glyph: string, weaponLabel: string?, rows: { { PathNode } }): BranchDef
	return {
		id = id,
		nameKey = `path.{dir}.branch.{id}.name`,
		descKey = `path.{dir}.branch.{id}.desc`,
		glyph = glyph,
		weaponLabel = weaponLabel,
		rows = branchRows(rows),
	}
end

local G, B, C = "guardian", "berserker", "champion"

-- GUARDIAN -------------------------------------------------------------------------------------------------------
local guardianTrunk = trunk({
	{
		node(G, "frontline", "passive", 3, "🚩", {
			values = { frontline = { 1.5, 3.5 } },
			passive = { hooks = { guardPerEnemy = "frontline" } },
		}),
	},
	{
		node(G, "menace", "passive", 3, "☠", {
			values = { menaceThreat = { 30, 100 }, menaceDamage = { 2, 6 } },
			passive = { hooks = { threat = "menaceThreat", damagePerEnemy = "menaceDamage" } },
		}),
	},
	{
		node(G, "vow", "modify", 3, "✋", {
			values = { vow = { 4, 8 } },
			modify = {
				skill = "taunt",
				bp = {
					shieldPerHit = { hpPct = "vowShield", max = 5, duration = 6 },
					values = { vowShield = ref("vow") },
				},
			},
		}),
		node(G, "retaliation", "passive", 3, "⇐", {
			values = { retaliation = { 4, 12 } },
			passive = { hooks = { riposte = "retaliation" } },
		}),
	},
	{ skill(G, "lastBastion") },
	{
		-- PROJEKT §3.1: rank 5 also cuts Last Bastion's cooldown once per 60 s; linear here (6 -> 30 s), WPISY.md
		node(G, "grit", "passive", 5, "✊", {
			soon = true, -- gritBastion: not in the code yet (BRAKI-HAKOW.md)
			values = { grit = { 4, 12 }, gritBastion = { 6, 30 } },
			passive = { hooks = { lastStand = "grit", gritBastion = "gritBastion" } },
		}),
	},
})

local bastion = branch(G, "bastion", "◈", "path.weapon.shield", {
	{
		-- Block with a shield, Parry (the hit halved, the `parry` hook) with a two-handed weapon (PROJEKT §3.2); a
		-- one-handed weapon without a shield gets neither
		node(G, "block", "passive", 3, "◈", {
			values = { block = { 4, 10 } },
			variants = {
				{ weapon = SHIELD, passive = { hooks = { block = "block" } } },
				{ weapon = TWOHAND, passive = { hooks = { parry = "block" } } },
			} :: { any },
		}),
	},
	{
		needs(
			node(G, "shieldMastery", "passive", 3, "⬢", {
				values = { shieldMastery = { 5, 15 } },
				passive = { hooks = { block = "shieldMastery" } },
			}),
			SHIELD
		),
		node(G, "stance", "passive", 3, "⛰", {
			values = { stillStance = { 4, 10 } },
			passive = { hooks = { stillStance = "stillStance" } },
		}),
	},
	{
		node(G, "ironAnswer", "passive", 3, "⚒", {
			soon = true, -- ironAnswer: not in the code yet (BRAKI-HAKOW.md)
			values = { ironAnswer = { 10, 30 } },
			passive = { hooks = { ironAnswer = "ironAnswer" } },
		}),
	},
	{
		node(G, "unyielding", "passive", 1, "🗿", {
			soon = true, -- bastionUnyielding: not in the code yet (BRAKI-HAKOW.md)
			values = { unyielding = 1 },
			passive = { hooks = { bastionUnyielding = "unyielding" } },
		}),
	},
	{
		node(G, "vigil", "modify", 3, "⌛", {
			values = { vigil = { 0.9, 0.7 } },
			modify = { skill = "lastBastion", bp = { mul = { cooldown = ref("vigil") } } },
		}),
		needs(
			node(G, "spikedShield", "passive", 3, "✴", {
				soon = true, -- blockThorns: not in the code yet (BRAKI-HAKOW.md)
				values = { spiked = { 20, 60 } },
				passive = { hooks = { blockThorns = "spiked" } },
			}),
			SHIELD
		),
	},
	{
		keystone(G, "livingFortress", "★", {
			soon = true, -- blockCap, blockZone: not in the code yet (BRAKI-HAKOW.md)
			values = { fortressCap = 10, fortressZone = 50, fortressMove = -15 },
			passive = {
				pct = { moveSpeed = "fortressMove" },
				hooks = { blockCap = "fortressCap", blockZone = "fortressZone" },
			},
			disables = { skills = { "charge" } },
		}),
	},
	{
		-- Shield Wall is the one-handed U; with a two-handed weapon the node shortens Last Bastion instead
		node(G, "citadel", "modify", 5, "🏰", {
			soon = true, -- wallStance: not in the code yet (BRAKI-HAKOW.md)
			values = { citadel = { 0.95, 0.75 }, wallStance = 4 },
			modify = { skill = "shieldWall", bp = { mul = { cooldown = ref("citadel") } } },
			passive = { hooks = { wallStance = "wallStance" } },
			variants = {
				{
					weapon = TWOHAND,
					modify = { skill = "lastBastion", bp = { mul = { cooldown = ref("citadel") } } },
					passive = { hooks = {} },
					descKey = "path.guardian.citadel.desc2h",
				},
			},
		}),
	},
	{
		node(G, "ironWall", "passive", 3, "▣", {
			soon = true, -- blockCap: not in the code yet (BRAKI-HAKOW.md)
			values = { ironWall = { 2, 5 } },
			passive = { hooks = { blockCap = "ironWall" } },
		}),
		-- the drawback eased: movement up by 4 -> 10 %, Charge back with a x2 -> x1.5 cooldown (fortressCharge)
		node(G, "mobileFortress", "passive", 3, "»", {
			soon = true, -- fortressCharge: not in the code yet (BRAKI-HAKOW.md)
			values = { mobileMove = { 4, 10 }, mobileCharge = { 2, 1.5 } },
			passive = { pct = { moveSpeed = "mobileMove" }, hooks = { fortressCharge = "mobileCharge" } },
		}),
	},
	{
		node(G, "lastRedoubt", "passive", 1, "🧱", {
			soon = true, -- redoubtBastion: not in the code yet (BRAKI-HAKOW.md)
			-- redoubtCd: the shared lock of every 1 HP save (Data/WarriorRules.lastStand), read for the text
			values = { redoubtCd = WarriorRules.lastStand.lock, redoubt = 1 },
			passive = { hooks = { lastStandShared = "redoubtCd", redoubtBastion = "redoubt" } },
		}),
	},
})

local keeper = branch(G, "keeper", "🛡", "path.weapon.onehand", {
	{
		node(G, "cover", "aura", 3, "🛡", {
			values = { cover = { 4, 10 } },
			aura = { category = "allyGuard", stats = { value = "cover" }, radius = 15, shape = "behind" },
		}),
	},
	{
		needs(
			node(G, "sacrifice", "modify", 3, "⇄", {
				values = { sacrificeTime = { 0.5, 1.5 }, sacrifice = { 5, 15 } },
				modify = {
					skill = "intercept",
					bp = {
						add = { effectDuration = ref("sacrificeTime") },
						values = { sacrificeGuard = ref("sacrifice") },
						selfEffect = {
							kind = "damageReduction",
							duration = 4,
							value = "sacrificeGuard",
							target = "self",
							category = "own",
						},
					},
				},
			}),
			ONEHAND
		),
		-- a circle of 10 studs at x0.6 of Cover (one allyGuard category: behind you Cover wins, around you this)
		node(G, "wideCover", "aura", 3, "◯", {
			values = { wideCover = { 2.4, 6 } },
			aura = { category = "allyGuard", stats = { value = "wideCover" }, radius = 10, shape = "circle" },
		}),
	},
	{
		needs(
			node(G, "martyr", "passive", 3, "💔", {
				values = { martyr = { 5, 15 } },
				passive = { hooks = { interceptMitigation = "martyr" } },
			}),
			ONEHAND
		),
	},
	{
		needs(
			node(G, "twinGuard", "modify", 1, "⇒", {
				values = { twinGuard = 100 },
				modify = { skill = "intercept", bp = { secondTarget = ref("twinGuard") } },
			}),
			ONEHAND
		),
	},
	{
		needs(
			node(G, "retribution", "passive", 3, "✴", {
				values = { retribution = { 10, 30 } },
				passive = { hooks = { interceptThorns = "retribution" } },
			}),
			ONEHAND
		),
		needs(
			node(G, "aegis", "modify", 3, "◎", {
				values = { aegis = { 5, 15 } },
				modify = {
					skill = "intercept",
					bp = {
						allyShield = { hpPct = "aegisShield", duration = 4 },
						values = { aegisShield = ref("aegis") },
					},
				},
			}),
			ONEHAND
		),
	},
	{
		keystone(G, "oathKeeper", "★", {
			-- wardTaken / wardLoss: the drawback's numbers for its text, read from the rule (Data/WarriorRules.ward)
			values = { ward = 25, wardTaken = WarriorRules.ward.takenPct, wardLoss = WarriorRules.ward.lossPct },
			passive = { hooks = { ward = "ward" } },
		}),
	},
	{
		node(G, "valor", "passive", 5, "❣", {
			soon = true, -- guardRegen: not in the code yet (BRAKI-HAKOW.md)
			values = { valor = { 0.2, 1 } },
			passive = { hooks = { guardRegen = "valor" } },
		}),
	},
	{
		node(G, "twoWards", "passive", 3, "🤝", {
			soon = true, -- wardSecond: not in the code yet (BRAKI-HAKOW.md)
			values = { wardSecond = { 10, 15 } },
			passive = { hooks = { wardSecond = "wardSecond" } },
		}),
		node(G, "armorBond", "passive", 3, "⛓", {
			soon = true, -- wardArmor: not in the code yet (BRAKI-HAKOW.md)
			values = { wardArmor = { 20, 50 } },
			passive = { hooks = { wardArmor = "wardArmor" } },
		}),
	},
	{
		node(G, "lastSacrifice", "passive", 1, "🎖", {
			soon = true, -- wardSave: not in the code yet (BRAKI-HAKOW.md)
			values = { wardSave = 90 },
			passive = { hooks = { wardSave = "wardSave" } },
		}),
	},
})

local standard = branch(G, "standard", "🚩", nil, {
	{
		node(G, "command", "modify", 3, "🗣", {
			values = { command = { 2, 5 } },
			modify = {
				skill = "battleCry",
				bp = {
					values = { cmdAtk = ref("command") },
					allyEffect = {
						kind = "statBuff",
						duration = 20,
						stats = { physAtk = "cmdAtk", magAtk = "cmdAtk" },
						pct = true,
						target = "allies",
						category = "allyAttack",
					},
				},
			},
		}),
	},
	{
		node(G, "formation", "modify", 3, "▣", {
			values = { formation = { 4, 10 } },
			modify = {
				skill = "battleCry",
				bp = {
					values = { cmdVigor = ref("formation") },
					allyEffect = {
						kind = "statBuff",
						duration = 20,
						stats = { armor = "cmdVigor", mres = "cmdVigor" },
						pct = true,
						target = "allies",
						category = "allyVigor",
					},
				},
			},
		}),
		node(G, "rally", "modify", 3, "❖", {
			values = { rally = { 3, 8 } },
			modify = {
				skill = "battleCry",
				bp = { allyHeal = { hpPct = "rallyHeal" }, values = { rallyHeal = ref("rally") } },
			},
		}),
	},
	{
		needs(
			node(G, "colours", "modify", 3, "🚩", {
				values = { colours = { 2, 6 }, coloursRadius = { 2, 6 } },
				modify = {
					skill = "warBanner",
					bp = { add = { duration = ref("colours"), radius = ref("coloursRadius") } },
				},
			}),
			ONEHAND
		),
	},
	{ skill(G, "advanceOrder") },
	{
		needs(
			node(G, "inspire", "modify", 3, "💫", {
				values = { inspire = { 2, 5 } },
				modify = {
					skill = "warBanner",
					bp = {
						values = { inspireCrit = ref("inspire") },
						allyEffect = {
							kind = "statBuff",
							duration = 1.5,
							stats = { critChance = "inspireCrit" },
							target = "allies",
							category = "allyCrit",
						},
					},
				},
			}),
			ONEHAND
		),
		node(G, "glory", "modify", 3, "☀", {
			values = { glory = { 2, 6 } },
			modify = { skill = "advanceOrder", bp = { add = { effectDuration = ref("glory") } } },
		}),
	},
	{
		-- Battle Cry through its modify (+10 studs, +5 s: with Herald at most its cooldown, ROZWOJ 7.3; PROJEKT's x2
		-- would outlast the cooldown); Order to Advance through legionOrder (+10 studs, x2 duration: cooldown 60 s)
		keystone(G, "legion", "★", {
			soon = true, -- legionOrder: not in the code yet (BRAKI-HAKOW.md)
			values = { legionRadius = 10, legionTime = 5, legionOrder = 1, legionSelf = -20 },
			modify = {
				skill = "battleCry",
				bp = { add = { allyRadius = ref("legionRadius"), effectDuration = ref("legionTime") } },
			},
			passive = {
				pct = { physAtk = "legionSelf", magAtk = "legionSelf" },
				hooks = { legionOrder = "legionOrder" },
			},
		}),
	},
	{
		node(G, "herald", "modify", 5, "♪", {
			values = { herald = { 1, 5 } },
			modify = { skill = "battleCry", bp = { add = { effectDuration = ref("herald") } } },
		}),
	},
	{
		needs(
			node(G, "drill", "modify", 3, "⚒", {
				values = { drill = { 0.95, 0.85 } },
				modify = { skill = "warBanner", bp = { mul = { cooldown = ref("drill") } } },
			}),
			ONEHAND
		),
		node(G, "breath", "modify", 3, "☁", {
			values = { breath = { 0.9, 0.7 } },
			modify = { skill = "battleCry", bp = { mul = { cost = ref("breath") } } },
		}),
	},
	{
		node(G, "standardSave", "passive", 1, "🎌", {
			soon = true, -- allySave: not in the code yet (BRAKI-HAKOW.md)
			values = { standardSave = 1 },
			passive = { hooks = { allySave = "standardSave" } },
		}),
	},
})

-- BERSERKER ------------------------------------------------------------------------------------------------------
local berserkerTrunk = trunk({
	{
		-- Fury with any weapon (furyAny: the cap without Rage, furyDamage % per stack, furySpeed % attack speed per
		-- stack like the old Battle Rhythm: keeps S91 T-SK2 of the Fury build at 20); with Rage the cap grows
		node(B, "bloodCall", "passive", 3, "♬", {
			values = { bloodCallAny = { 3, 5 }, bloodCall = { 1, 3 }, bloodCallDmg = 0.3, bloodCallSpeed = { 0.3, 1 } },
			passive = {
				hooks = {
					furyAny = "bloodCallAny",
					furyDamage = "bloodCallDmg",
					furyMax = "bloodCall",
					furySpeed = "bloodCallSpeed",
				},
			},
		}),
	},
	{
		node(B, "wounds", "passive", 3, "♦", {
			values = { wounds = { 10, 30 } },
			passive = { hooks = { bleedDamage = "wounds" } },
		}),
	},
	{
		node(B, "amok", "passive", 3, "»", {
			soon = true, -- furyDecay: not in the code yet (BRAKI-HAKOW.md)
			values = { amok = { 1, 3 } },
			passive = { hooks = { furyDecay = "amok" } },
		}),
		node(B, "bloodWave", "passive", 3, "🌊", {
			soon = true, -- killFury: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodWave = { 1, 3 } },
			passive = { hooks = { killFury = "bloodWave" } },
		}),
	},
	-- PROJEKT §8.3: Carnage without the two-handed requirement
	{ skill(B, "carnage") },
	{
		node(B, "drinker", "passive", 5, "⚗", {
			values = { drinker = { 1, 4 } },
			passive = { hooks = { killHeal = "drinker" } },
		}),
	},
})

local hurricane = branch(B, "hurricane", "🌀", nil, {
	{
		node(B, "wideSwing", "passive", 3, "◯", {
			soon = true, -- areaFury: not in the code yet (BRAKI-HAKOW.md)
			values = { wideSwing = { 10, 30 }, wideFury = 1 },
			passive = { hooks = { areaRadius = "wideSwing", areaFury = "wideFury" } },
		}),
	},
	{
		node(B, "centrifugal", "passive", 3, "🔄", {
			soon = true, -- areaPull: not in the code yet (BRAKI-HAKOW.md)
			values = { centrifugal = { 2, 4 } },
			passive = { hooks = { areaPull = "centrifugal" } },
		}),
		node(B, "laceration", "passive", 3, "✂", {
			soon = true, -- areaBleed: not in the code yet (BRAKI-HAKOW.md)
			values = { laceration = { 20, 50 } },
			passive = { hooks = { areaBleed = "laceration" } },
		}),
	},
	{
		node(B, "rhythm", "passive", 3, "🎵", {
			values = { rhythm = { 0.5, 1.5 } },
			passive = { hooks = { furySpeed = "rhythm" } },
		}),
	},
	{
		node(B, "furyWhirl", "passive", 1, "🌀", {
			soon = true, -- furyCleave: not in the code yet (BRAKI-HAKOW.md)
			values = { furyWhirl = 60 },
			passive = { hooks = { furyCleave = "furyWhirl" } },
		}),
	},
	{
		node(B, "relentless", "passive", 3, "🛡", {
			values = { relentless = { 5, 15 } },
			passive = { hooks = { furyGuard = "relentless" } },
		}),
		node(B, "bloodfury", "passive", 3, "♥", {
			values = { bloodfury = { 0.3, 1 } },
			passive = { hooks = { furyLifesteal = "bloodfury" } },
		}),
	},
	{
		keystone(B, "eternalWhirl", "★", {
			soon = true, -- furyHold, loneTargetPenalty: not in the code yet (BRAKI-HAKOW.md)
			values = { eternalWhirl = 3, furyHold = 1, lonePenalty = 20 },
			passive = {
				hooks = {
					damagePerEnemy = "eternalWhirl",
					furyHold = "furyHold",
					loneTargetPenalty = "lonePenalty",
				},
			},
		}),
	},
	{
		node(B, "endlessCarnage", "modify", 5, "☄", {
			values = { endless = { 0.2, 1 }, endlessMax = 5 },
			modify = {
				skill = "carnage",
				bp = {
					extendOnKill = { seconds = ref("endless"), max = "endlessCap" },
					values = { endlessCap = ref("endlessMax") },
				},
			},
		}),
	},
	{
		node(B, "eyeOfStorm", "passive", 3, "◉", {
			soon = true, -- loneTargetRelief: not in the code yet (BRAKI-HAKOW.md)
			values = { eyeOfStorm = { 5, 10 } },
			passive = { hooks = { loneTargetRelief = "eyeOfStorm" } },
		}),
		node(B, "stormOfSteel", "passive", 3, "⚔", {
			values = { stormOfSteel = { 0.5, 1.5 } },
			passive = { hooks = { damagePerEnemy = "stormOfSteel" } },
		}),
	},
	{
		node(B, "steelHurricane", "passive", 1, "🌪", {
			soon = true, -- furyWave: not in the code yet (BRAKI-HAKOW.md)
			values = { furyWave = 60 },
			passive = { hooks = { furyWave = "furyWave" } },
		}),
	},
})

local butcher = branch(B, "butcher", "🩸", nil, {
	{
		node(B, "rendingCuts", "passive", 3, "≈", {
			soon = true, -- bleedDuration: not in the code yet (BRAKI-HAKOW.md)
			values = { rendingCuts = { 1, 3 } },
			passive = { hooks = { bleedDuration = "rendingCuts" } },
		}),
	},
	{
		node(B, "openWounds", "passive", 3, "✂", {
			values = { openWounds = { 10, 25 } },
			passive = { hooks = { bleedDamage = "openWounds" } },
		}),
		node(B, "bloodPlague", "passive", 3, "☣", {
			soon = true, -- bleedSpread: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodPlague = { 1, 2 } },
			passive = { hooks = { bleedSpread = "bloodPlague" } },
		}),
	},
	{
		node(B, "tasteOfBlood", "passive", 3, "♥", {
			soon = true, -- bleedLifesteal: not in the code yet (BRAKI-HAKOW.md)
			values = { tasteOfBlood = { 1, 2 } },
			passive = { hooks = { bleedLifesteal = "tasteOfBlood" } },
		}),
	},
	{
		node(B, "outpour", "passive", 1, "💧", {
			-- outpour: the stacks of the player's bleeds on one target that set off the burst (WarriorService.burst)
			values = { outpour = 3, outpourSplash = WarriorRules.bleedBurst.splash * 100 },
			passive = { hooks = { bleedBurst = "outpour" } },
		}),
	},
	{
		node(B, "bloodthirsty", "passive", 3, "⚱", {
			soon = true, -- bleedBurstHeal: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodthirsty = { 10, 30 } },
			passive = { hooks = { bleedBurstHeal = "bloodthirsty" } },
		}),
		node(B, "deepWound", "passive", 3, "♦", {
			soon = true, -- bleedBurstRebleed: not in the code yet (BRAKI-HAKOW.md)
			values = { deepWound = { 20, 50 } },
			passive = { hooks = { bleedBurstRebleed = "deepWound" } },
		}),
	},
	{
		keystone(B, "bloodbath", "★", {
			soon = true, -- bleedFury, healTakenPenalty: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodbath = 3, bloodbathFury = 2, bloodbathHeal = 30 },
			passive = {
				hooks = {
					bleedStacks = "bloodbath",
					bleedFury = "bloodbathFury",
					healTakenPenalty = "bloodbathHeal",
				},
			},
		}),
	},
	{
		node(B, "bloodthirst", "passive", 5, "⚰", {
			soon = true, -- bleedStackDamage: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodthirst = { 1, 3 } },
			passive = { hooks = { bleedStackDamage = "bloodthirst" } },
		}),
	},
	{
		node(B, "infection", "passive", 3, "☣", {
			soon = true, -- bleedExtraChance: not in the code yet (BRAKI-HAKOW.md)
			values = { infection = { 33, 100 } },
			passive = { hooks = { bleedExtraChance = "infection" } },
		}),
		node(B, "bloodletting", "passive", 3, "⚕", {
			soon = true, -- healTakenRelief: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodletting = { 5, 15 } },
			passive = { hooks = { healTakenRelief = "bloodletting" } },
		}),
	},
	{
		node(B, "riverOfBlood", "passive", 1, "🌊", {
			soon = true, -- bleedBurstStun: not in the code yet (BRAKI-HAKOW.md)
			values = { riverOfBlood = 1 },
			passive = { hooks = { bleedBurstStun = "riverOfBlood" } },
		}),
	},
})

-- CHAMPION -------------------------------------------------------------------------------------------------------
local championTrunk = trunk({
	{
		node(C, "faceToFace", "passive", 3, "⚔", {
			-- one hook: % more damage to the Challenged and % less from it (Logic/WarriorHooks.challengedPct)
			values = { faceToFace = { 3, 8 } },
			passive = { hooks = { challenged = "faceToFace" } },
		}),
	},
	{
		node(C, "executioner", "passive", 3, "⚰", {
			values = { executioner = { 5, 15 } },
			passive = { hooks = { executioner = "executioner" } },
		}),
	},
	{
		node(C, "quickFeet", "passive", 3, "»", {
			soon = true, -- challengedCritCharge: not in the code yet (BRAKI-HAKOW.md)
			values = { quickFeet = { 1, 3 } },
			passive = { hooks = { challengedCritCharge = "quickFeet" } },
		}),
		-- Crushing Blow (one-handed) or Sunder (two-handed) also weakens the target's attack
		node(C, "disarm", "modify", 3, "✋", {
			values = { disarm = { 5, 15 } },
			modify = {
				skill = "crushingBlow",
				bp = {
					values = { disarmWeaken = ref("disarm") },
					effect = { kind = "weaken", duration = 6, value = "disarmWeaken", category = "enemyDamageDown" },
				},
			},
			variants = {
				{
					weapon = TWOHAND,
					modify = {
						skill = "sunder",
						bp = {
							values = { disarmWeaken = ref("disarm") },
							effect = {
								kind = "weaken",
								duration = 6,
								value = "disarmWeaken",
								category = "enemyDamageDown",
							},
						},
					},
				},
			},
		}),
	},
	-- Duel: the skill comes with the drzewka hooks session (Data/Skills/Warrior); the node only names it
	{ skill(C, "duel", "⚔") },
	{
		-- Execute's finisher threshold (two-handed); Vindicate gets a finisher of its own (one-handed)
		node(C, "reaper", "modify", 5, "⚕", {
			values = { reaper = { 31, 35 } },
			modify = { skill = "vindicate", bp = { finisher = { hp = ref("reaper"), mul = 1.5 } } },
			variants = {
				{ weapon = TWOHAND, modify = { skill = "execute", bp = { finisher = { hp = ref("reaper") } } } },
			},
		}),
	},
})

local slayer = branch(C, "slayer", "👑", nil, {
	{
		node(C, "giantSlayer", "passive", 3, "👑", {
			soon = true, -- bossRamp: not in the code yet (BRAKI-HAKOW.md)
			values = { giantSlayer = { 3, 9 }, bossRamp = 1 },
			passive = {
				hooks = { bossDamage = "giantSlayer", eliteDamage = "giantSlayer", bossRamp = "bossRamp" },
			},
		}),
	},
	{
		node(C, "weakSpot", "passive", 3, "◎", {
			soon = true, -- challengedArmorShred: not in the code yet (BRAKI-HAKOW.md)
			values = { weakSpot = { 1, 2 } },
			passive = { hooks = { challengedArmorShred = "weakSpot" } },
		}),
		node(C, "patience", "passive", 3, "⌛", {
			soon = true, -- dodgeZoneStrike: not in the code yet (BRAKI-HAKOW.md)
			values = { patience = { 25, 50 } },
			passive = { hooks = { dodgeZoneStrike = "patience" } },
		}),
	},
	{
		node(C, "armorCrush", "modify", 3, "⛏", {
			values = { armorCrush = { 2, 6 } },
			modify = { skill = "crushingBlow", bp = { add = { armorBreakDuration = ref("armorCrush") } } },
			variants = {
				{
					weapon = TWOHAND,
					modify = { skill = "sunder", bp = { add = { armorBreakDuration = ref("armorCrush") } } },
				},
			},
		}),
	},
	{
		node(C, "fatesVerdict", "passive", 1, "⚖", {
			soon = true, -- finisherReset: not in the code yet (BRAKI-HAKOW.md)
			values = { fatesVerdict = 10 },
			passive = { hooks = { finisherReset = "fatesVerdict" } },
		}),
	},
	{
		node(C, "unbending", "passive", 3, "⛰", {
			soon = true, -- bossCcReduce: not in the code yet (BRAKI-HAKOW.md)
			values = { unbending = { 5, 15 } },
			passive = { hooks = { bossCcReduce = "unbending" } },
		}),
		node(C, "vengeance", "passive", 3, "☠", {
			soon = true, -- zoneHitDamage: not in the code yet (BRAKI-HAKOW.md)
			values = { vengeance = { 10, 25 } },
			passive = { hooks = { zoneHitDamage = "vengeance" } },
		}),
	},
	{
		keystone(C, "titanslayer", "★", {
			soon = true, -- titanRamp, areaNoFury, titanCap, offTargetPenalty: not in the code yet (BRAKI-HAKOW.md)
			values = { titanRamp = 4, titanCap = 40, offTarget = 40, areaNoFury = 1 },
			passive = {
				hooks = {
					titanRamp = "titanRamp",
					titanCap = "titanCap",
					offTargetPenalty = "offTarget",
					areaNoFury = "areaNoFury",
				},
			},
		}),
	},
	{
		node(C, "duelRhythm", "passive", 5, "♬", {
			soon = true, -- titanGrace: not in the code yet (BRAKI-HAKOW.md)
			values = { duelRhythm = { 2, 6 } },
			passive = { hooks = { titanGrace = "duelRhythm" } },
		}),
	},
	{
		node(C, "quickRamp", "passive", 3, "⏩", {
			soon = true, -- titanInterval: not in the code yet (BRAKI-HAKOW.md)
			values = { quickRamp = { 0.33, 1 } },
			passive = { hooks = { titanInterval = "quickRamp" } },
		}),
		node(C, "bigCap", "passive", 3, "▲", {
			soon = true, -- titanCap: not in the code yet (BRAKI-HAKOW.md)
			values = { bigCap = { 3.3, 10 } },
			passive = { hooks = { titanCap = "bigCap" } },
		}),
	},
	{
		node(C, "finalBlow", "passive", 1, "💥", {
			soon = true, -- titanCrit: not in the code yet (BRAKI-HAKOW.md)
			values = { finalBlow = 1 },
			passive = { hooks = { titanCrit = "finalBlow" } },
		}),
	},
})

local gladiator = branch(C, "gladiator", "🗡", "path.weapon.shield", {
	{
		node(C, "interrupt", "passive", 3, "✋", {
			values = { interrupt = { 1, 3 } },
			passive = { hooks = { interruptLock = "interrupt" } },
		}),
	},
	{
		needs(
			node(C, "shieldReflect", "passive", 3, "⬢", {
				soon = true, -- ccReflect: not in the code yet (BRAKI-HAKOW.md)
				values = { shieldReflect = { 16, 10 } },
				passive = { hooks = { ccReflect = "shieldReflect" } },
			}),
			SHIELD
		),
		node(C, "sidestep", "passive", 3, "↪", {
			soon = true, -- chargeAway: not in the code yet (BRAKI-HAKOW.md)
			values = { sidestep = { 0.5, 1.5 } },
			passive = { hooks = { chargeAway = "sidestep" } },
		}),
	},
	{
		node(C, "willToFight", "passive", 3, "✊", {
			soon = true, -- ccReduce: not in the code yet (BRAKI-HAKOW.md)
			values = { willToFight = { 8, 20 } },
			passive = { hooks = { ccReduce = "willToFight" } },
		}),
	},
	{
		node(C, "exposed", "passive", 1, "△", {
			values = { exposed = 30, exposedTime = WarriorRules.exposed.duration },
			passive = { hooks = { exposed = "exposed" } },
		}),
	},
	{
		node(C, "bloodyDuel", "passive", 3, "♥", {
			soon = true, -- challengedHealCut: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodyDuel = { 15, 30 } },
			passive = { hooks = { challengedHealCut = "bloodyDuel" } },
		}),
		node(C, "masterCounter", "passive", 3, "⇐", {
			soon = true, -- counterStun: not in the code yet (BRAKI-HAKOW.md)
			values = { masterCounter = { 20, 50 }, counterStun = 0.5 },
			passive = { hooks = { counterDamage = "masterCounter", counterStun = "counterStun" } },
		}),
	},
	{
		keystone(C, "arenaLaw", "★", {
			-- arenaPenalty / arenaRadius: the rule's numbers for the texts (Data/WarriorRules.soloArena)
			values = {
				arenaLaw = 12,
				arenaPenalty = WarriorRules.soloArena.penalty,
				arenaRadius = WarriorRules.soloArena.radius,
				arenaCrowd = WarriorRules.soloArena.crowd,
			},
			passive = { hooks = { soloArena = "arenaLaw" } },
		}),
	},
	{
		node(C, "bloodOnSand", "passive", 5, "❣", {
			soon = true, -- ccHeal: not in the code yet (BRAKI-HAKOW.md)
			values = { bloodOnSand = { 1, 5 } },
			passive = { hooks = { ccHeal = "bloodOnSand" } },
		}),
	},
	{
		node(C, "arenaMaster", "passive", 3, "⚔", {
			soon = true, -- soloArenaTwo: not in the code yet (BRAKI-HAKOW.md)
			values = { arenaMaster = { 0.6, 0.8 } },
			passive = { hooks = { soloArenaTwo = "arenaMaster" } },
		}),
		node(C, "loneWolf", "passive", 3, "🐺", {
			soon = true, -- soloArenaRelief: not in the code yet (BRAKI-HAKOW.md)
			values = { loneWolf = { 4, 10 } },
			passive = { hooks = { soloArenaRelief = "loneWolf" } },
		}),
	},
	{
		node(C, "lastWord", "passive", 1, "🗝", {
			soon = true, -- lastWordImmune: not in the code yet (BRAKI-HAKOW.md)
			values = { lastWordCd = WarriorRules.lastStand.lock, lastWord = 1.5 },
			passive = { hooks = { lastStandShared = "lastWordCd", lastWordImmune = "lastWord" } },
		}),
	},
})

-- Model builds (ROZWOJ 7.5, PROJEKT §10, §12a): one per branch, each spends pointsAt(100) = 50 points in purchase order
-- (the trunk by level, the main branch to its keystone, the polish, 3 rows of a side branch, 1-2 rows of another
-- direction's trunk as the touch); `ranks` = the order the model buys skill ranks in, `bar` the bar's priority.
local function build(
	id: string,
	main: string,
	offhand: string?,
	stats: { [string]: number },
	nodes: { { any } },
	bp: { [string]: "a" | "b" },
	rotation: Rotation,
	ranks: { string },
	bar: { string },
	damageReference: boolean?
): Types.ReferenceBuild
	-- only the choices of skills the build ranks (a choice of a skill it never has is an error, paths.spec)
	local own: { [string]: "a" | "b" } = {}
	for key, choice in bp do
		local skillId = string.match(key, "^(.-):")
		if skillId and table.find(ranks, skillId) then
			own[key] = choice :: any
		end
	end
	return {
		id = id,
		damageReference = damageReference,
		bar = bar,
		weapon = { main = main, offhand = offhand },
		nodes = nodes,
		bp = own,
		stats = stats,
		rotation = rotation,
		ranks = ranks,
	}
end

-- `first` in front, then the rest of `list` without repeats and without `drop`.
local function order(first: { string }, list: { string }, drop: { [string]: boolean }?): { string }
	local out: { string } = {}
	for _, part in { first, list } do
		for _, id in part do
			if not table.find(out, id) and not (drop and drop[id]) then
				table.insert(out, id)
			end
		end
	end
	return out
end

local function rotation(first: Rotation, rest: Rotation, drop: { [string]: boolean }?): Rotation
	local out: Rotation = {}
	for _, part in { first, rest } do
		for _, entry in part do
			if not (drop and drop[entry.skill]) then
				table.insert(out, entry)
			end
		end
	end
	return out
end

local function nodes(first: { { any } }, rest: { { any } }): { { any } }
	local out = table.clone(first)
	for _, entry in rest do
		table.insert(out, entry)
	end
	return out
end

-- Sword and Shield
local ONEHAND_BP: { [string]: "a" | "b" } = {
	["intercept:5"] = "a",
	["intercept:10"] = "b",
	["shieldWall:5"] = "b",
	["shieldWall:10"] = "a",
	["lastBastion:5"] = "b",
	["lastBastion:10"] = "b",
	["taunt:5"] = "b",
	["taunt:10"] = "b",
	["shieldSweep:5"] = "b",
	["shieldSweep:10"] = "b",
	["shieldBash:5"] = "b",
	["shieldBash:10"] = "a",
	["vindicate:5"] = "a",
	["vindicate:10"] = "b",
	["battleCry:5"] = "b",
	["battleCry:10"] = "a",
	["warBanner:5"] = "a",
	["warBanner:10"] = "a",
	["crushingBlow:5"] = "b",
	["crushingBlow:10"] = "b",
	["advanceOrder:5"] = "a",
	["advanceOrder:10"] = "a",
}
local ONEHAND_RANKS = {
	"mightyStrike",
	"shieldSweep",
	"intercept",
	"taunt",
	"fortitude",
	"crushingBlow",
	"shieldBash",
	"earthquake",
	"shieldWall",
	"steelSkin",
	"riposte",
	"vindicate",
	"battleCry",
	"warBanner",
	"charge",
}
local ONEHAND_BAR = {
	"intercept",
	"taunt",
	"shieldWall",
	"crushingBlow",
	"mightyStrike",
	"shieldSweep",
	"earthquake",
	"shieldBash",
	"vindicate",
	"battleCry",
	"charge",
}
local function tankRotation(intercept: { [string]: any }): Rotation
	return {
		intercept,
		{ skill = "taunt" },
		{ skill = "shieldWall" },
		{ skill = "battleCry" },
		{ skill = "crushingBlow" },
		{ skill = "vindicate" },
		{ skill = "mightyStrike" },
		{ skill = "shieldSweep" },
		{ skill = "shieldBash" },
		{ skill = "earthquake" },
		{ skill = "charge" },
	}
end

-- Two-Handed
local TWOHAND_BP: { [string]: "a" | "b" } = {
	["brutalStrike:5"] = "b",
	["brutalStrike:10"] = "b",
	["bladeWhirl:5"] = "b",
	["bladeWhirl:10"] = "a",
	["cleave:5"] = "a",
	["cleave:10"] = "a",
	["rend:5"] = "a",
	["rend:10"] = "a",
	["titansWrath:5"] = "b",
	["titansWrath:10"] = "a",
	["carnage:5"] = "a",
	["carnage:10"] = "a",
	["bloodlust:5"] = "b",
	["bloodlust:10"] = "b",
	["sunder:5"] = "b",
	["sunder:10"] = "b",
	["warStomp:5"] = "b",
	["warStomp:10"] = "b",
	["execute:5"] = "b",
	["execute:10"] = "b",
	["lastBastion:5"] = "b",
	["lastBastion:10"] = "b",
	["taunt:5"] = "b",
	["taunt:10"] = "b",
}
local TWOHAND_RANKS = {
	"brutalStrike",
	"cleave",
	"rend",
	"sunder",
	"bloodlust",
	"rage",
	"bladeWhirl",
	"execute",
	"titansWrath",
	"steelSkin",
	"unstoppable",
	"battleCry",
	"warStomp",
	"charge",
	"taunt",
}
local TWOHAND_BAR = {
	"brutalStrike",
	"rend",
	"execute",
	"sunder",
	"bladeWhirl",
	"titansWrath",
	"cleave",
	"bloodlust",
	"battleCry",
	"warStomp",
	"charge",
}
-- minFury holds only with Fury (Rage from 20, or Call of Blood; tests/SkillModel)
local FURY_ROTATION: Rotation = {
	{ skill = "battleCry" },
	{ skill = "bloodlust" },
	{ skill = "sunder" },
	{ skill = "rend", minFury = 8 },
	{ skill = "execute", minFury = 8 },
	{ skill = "titansWrath", minEnemies = 3 },
	{ skill = "warStomp", minEnemies = 2 },
	{ skill = "brutalStrike" },
	{ skill = "cleave" },
	{ skill = "bladeWhirl" },
	{ skill = "charge" },
}

local NO_CHARGE = { charge = true }

local GUARDIAN_TRUNK_VOW: { { any } } = {
	{ "guardian_frontline", 3 },
	{ "guardian_menace", 3 },
	{ "guardian_vow", 3 },
	{ "guardian_lastBastion", 1 },
	{ "guardian_grit", 5 },
}

local guardianStats = { str = 7, vit = 5 }
local berserkerStats = { str = 4, vit = 1 }
local championStats = { str = 5, vit = 2 }

-- Bastion with a shield: block to 35 %, spikes, no Charge (Living Fortress)
-- Bastion with a two-handed hammer: parry (the hit halved), Stone Stance, the strong blow after a parry
bastion.reference = {
	build(
		"loner",
		"sword1h",
		"shield",
		guardianStats,
		nodes(GUARDIAN_TRUNK_VOW, {
			{ "guardian_block", 3 },
			{ "guardian_shieldMastery", 3 },
			{ "guardian_ironAnswer", 3 },
			{ "guardian_unyielding", 1 },
			{ "guardian_spikedShield", 3 },
			{ "guardian_livingFortress", 1 },
			{ "guardian_citadel", 5 },
			{ "guardian_ironWall", 3 },
			{ "guardian_lastRedoubt", 1 },
			{ "guardian_cover", 3 },
			{ "guardian_wideCover", 3 },
			{ "guardian_martyr", 3 },
			{ "champion_faceToFace", 3 },
		}),
		ONEHAND_BP,
		rotation(
			{ { skill = "lastBastion", belowHp = 50 } },
			tankRotation({ skill = "intercept", target = "self" }),
			NO_CHARGE
		),
		order({ "lastBastion" }, ONEHAND_RANKS, NO_CHARGE),
		order(ONEHAND_BAR, { "lastBastion" }, NO_CHARGE)
	),
	build(
		"parry",
		"hammer2h",
		nil,
		guardianStats,
		nodes(GUARDIAN_TRUNK_VOW, {
			{ "guardian_block", 3 },
			{ "guardian_stance", 3 },
			{ "guardian_ironAnswer", 3 },
			{ "guardian_unyielding", 1 },
			{ "guardian_vigil", 3 },
			{ "guardian_livingFortress", 1 },
			{ "guardian_citadel", 5 },
			{ "guardian_mobileFortress", 3 },
			{ "guardian_lastRedoubt", 1 },
			{ "guardian_cover", 3 },
			{ "guardian_wideCover", 3 },
			{ "berserker_bloodCall", 3 },
			{ "berserker_wounds", 3 },
		}),
		TWOHAND_BP,
		rotation({ { skill = "taunt" }, { skill = "lastBastion", belowHp = 50 } }, FURY_ROTATION),
		order({ "taunt", "lastBastion" }, TWOHAND_RANKS),
		order({ "taunt", "lastBastion" }, TWOHAND_BAR)
	),
}

-- Keeper: Intercept on the ally in a red zone, the ward from 60
keeper.reference = {
	build(
		"defender",
		"sword1h",
		"shield",
		guardianStats,
		nodes(GUARDIAN_TRUNK_VOW, {
			{ "guardian_cover", 3 },
			{ "guardian_sacrifice", 3 },
			{ "guardian_martyr", 3 },
			{ "guardian_twinGuard", 1 },
			{ "guardian_aegis", 3 },
			{ "guardian_oathKeeper", 1 },
			{ "guardian_valor", 5 },
			{ "guardian_armorBond", 3 },
			{ "guardian_lastSacrifice", 1 },
			{ "guardian_block", 3 },
			{ "guardian_shieldMastery", 3 },
			{ "guardian_ironAnswer", 3 },
			{ "champion_faceToFace", 3 },
		}),
		ONEHAND_BP,
		rotation(
			{ { skill = "lastBastion", belowHp = 50 } },
			tankRotation({ skill = "intercept", target = "allyInZone" })
		),
		order({ "lastBastion" }, ONEHAND_RANKS),
		order(ONEHAND_BAR, { "lastBastion" })
	),
}

-- Banner: the cries for 40 studs and twice as long, the banner first
standard.reference = {
	build(
		"commander",
		"sword1h",
		"shield",
		{ str = 3, vit = 2 },
		{
			{ "guardian_frontline", 3 },
			{ "guardian_menace", 3 },
			{ "guardian_retaliation", 3 },
			{ "guardian_lastBastion", 1 },
			{ "guardian_grit", 5 },
			{ "guardian_command", 3 },
			{ "guardian_formation", 3 },
			{ "guardian_colours", 3 },
			{ "guardian_advanceOrder", 1 },
			{ "guardian_inspire", 3 },
			{ "guardian_legion", 1 },
			{ "guardian_herald", 5 },
			{ "guardian_drill", 3 },
			{ "guardian_standardSave", 1 },
			{ "guardian_cover", 3 },
			{ "guardian_wideCover", 3 },
			{ "guardian_martyr", 3 },
			{ "champion_faceToFace", 3 },
		},
		ONEHAND_BP,
		{
			{ skill = "warBanner", opener = true },
			{ skill = "battleCry" },
			{ skill = "advanceOrder" },
			{ skill = "crushingBlow" },
			{ skill = "vindicate" },
			{ skill = "mightyStrike" },
			{ skill = "shieldSweep" },
			{ skill = "shieldBash" },
			{ skill = "earthquake" },
			{ skill = "charge" },
		},
		order(
			{ "mightyStrike", "shieldSweep", "crushingBlow", "battleCry", "warBanner", "advanceOrder" },
			ONEHAND_RANKS
		),
		{
			"warBanner",
			"battleCry",
			"advanceOrder",
			"crushingBlow",
			"vindicate",
			"mightyStrike",
			"shieldSweep",
			"earthquake",
			"shieldBash",
			"charge",
		}
	),
}

-- Hurricane: the damage reference of every class (ROZWOJ 7.5); the pack pulled in, the basic attack cleaves at full Fury
hurricane.reference = {
	build(
		"fury",
		"axe2h",
		nil,
		berserkerStats,
		{
			{ "berserker_bloodCall", 3 },
			{ "berserker_wounds", 3 },
			{ "berserker_bloodWave", 3 },
			{ "berserker_carnage", 1 },
			{ "berserker_drinker", 5 },
			{ "berserker_wideSwing", 3 },
			{ "berserker_centrifugal", 3 },
			{ "berserker_rhythm", 3 },
			{ "berserker_furyWhirl", 1 },
			{ "berserker_relentless", 3 },
			{ "berserker_eternalWhirl", 1 },
			{ "berserker_endlessCarnage", 5 },
			{ "berserker_stormOfSteel", 3 },
			{ "berserker_steelHurricane", 1 },
			{ "berserker_rendingCuts", 3 },
			{ "berserker_openWounds", 3 },
			{ "berserker_tasteOfBlood", 3 },
			{ "guardian_frontline", 3 },
		},
		TWOHAND_BP,
		rotation({ { skill = "carnage", minFury = 10 } }, FURY_ROTATION),
		order(TWOHAND_RANKS, { "carnage" }),
		order({ "brutalStrike", "rend", "execute", "carnage" }, TWOHAND_BAR),
		true
	),
}

-- Butcher: bleeds stacking to 3, Outpour on every Fury spender
butcher.reference = {
	build(
		"butcher",
		"axe2h",
		nil,
		berserkerStats,
		{
			{ "berserker_bloodCall", 3 },
			{ "berserker_wounds", 3 },
			{ "berserker_amok", 3 },
			{ "berserker_carnage", 1 },
			{ "berserker_drinker", 5 },
			{ "berserker_rendingCuts", 3 },
			{ "berserker_openWounds", 3 },
			{ "berserker_tasteOfBlood", 3 },
			{ "berserker_outpour", 1 },
			{ "berserker_bloodthirsty", 3 },
			{ "berserker_bloodbath", 1 },
			{ "berserker_bloodthirst", 5 },
			{ "berserker_infection", 3 },
			{ "berserker_riverOfBlood", 1 },
			{ "berserker_wideSwing", 3 },
			{ "berserker_laceration", 3 },
			{ "berserker_rhythm", 3 },
			{ "guardian_frontline", 3 },
		},
		TWOHAND_BP,
		rotation({ { skill = "carnage", minFury = 10 } }, FURY_ROTATION),
		order(TWOHAND_RANKS, { "carnage" }),
		order({ "brutalStrike", "rend", "execute", "carnage" }, TWOHAND_BAR)
	),
}

-- Slayer: dodge the red zones, every dodge a big blow, +40 % after 50 s on the boss
slayer.reference = {
	build(
		"slayer",
		"sword2h",
		nil,
		championStats,
		{
			{ "champion_faceToFace", 3 },
			{ "champion_executioner", 3 },
			{ "champion_disarm", 3 },
			{ "champion_duel", 1 },
			{ "champion_reaper", 5 },
			{ "champion_giantSlayer", 3 },
			{ "champion_patience", 3 },
			{ "champion_armorCrush", 3 },
			{ "champion_fatesVerdict", 1 },
			{ "champion_vengeance", 3 },
			{ "champion_titanslayer", 1 },
			{ "champion_duelRhythm", 5 },
			{ "champion_bigCap", 3 },
			{ "champion_finalBlow", 1 },
			{ "champion_interrupt", 3 },
			{ "champion_sidestep", 3 },
			{ "champion_willToFight", 3 },
			{ "berserker_bloodCall", 3 },
		},
		TWOHAND_BP,
		rotation({ { skill = "duel", opener = true } }, FURY_ROTATION),
		order(TWOHAND_RANKS, { "duel" }),
		order({ "duel", "brutalStrike", "rend", "execute" }, TWOHAND_BAR)
	),
}

-- Gladiator: Duel locks the rival, Shield Bash interrupts, less healing for the Challenged
gladiator.reference = {
	build(
		"gladiator",
		"saber1h",
		"shield",
		championStats,
		{
			{ "champion_faceToFace", 3 },
			{ "champion_executioner", 3 },
			{ "champion_quickFeet", 3 },
			{ "champion_duel", 1 },
			{ "champion_reaper", 5 },
			{ "champion_interrupt", 3 },
			{ "champion_shieldReflect", 3 },
			{ "champion_willToFight", 3 },
			{ "champion_exposed", 1 },
			{ "champion_bloodyDuel", 3 },
			{ "champion_arenaLaw", 1 },
			{ "champion_bloodOnSand", 5 },
			{ "champion_loneWolf", 3 },
			{ "champion_lastWord", 1 },
			{ "champion_giantSlayer", 3 },
			{ "champion_weakSpot", 3 },
			{ "champion_armorCrush", 3 },
			{ "guardian_frontline", 3 },
		},
		ONEHAND_BP,
		{
			{ skill = "duel", opener = true },
			{ skill = "shieldBash" },
			{ skill = "crushingBlow" },
			{ skill = "vindicate" },
			{ skill = "battleCry" },
			{ skill = "mightyStrike" },
			{ skill = "shieldSweep" },
			{ skill = "earthquake" },
			{ skill = "charge" },
		},
		order(ONEHAND_RANKS, { "duel" }),
		order({ "duel", "shieldBash", "crushingBlow", "vindicate" }, ONEHAND_BAR)
	),
}

local guardian: DirectionDef = {
	id = G,
	class = "Warrior",
	order = 1,
	role = "tank",
	nameKey = "path.guardian.name",
	descKey = "path.guardian.desc",
	titleId = "path_guardian",
	weapon = { main = { "sword1h", "axe1h", "mace1h", "saber1h" }, offhand = { "shield" } },
	statPlan = guardianStats,
	itemWeights = {
		axes = { surv = 1.5, dmg = 0.7 },
		stats = { blockChance = 1.3, energyRegen = 1.7 },
		traits = { swordplay = 1.9, bonebreaker = 0.9, reaping = 0.7, twinCut = 1.4 },
	},
	trunk = guardianTrunk,
	branches = { bastion, keeper, standard },
}

local berserker: DirectionDef = {
	id = B,
	class = "Warrior",
	order = 2,
	role = "damage",
	nameKey = "path.berserker.name",
	descKey = "path.berserker.desc",
	titleId = "path_berserker",
	weapon = { main = { "sword2h", "axe2h", "hammer2h", "spear2h" } },
	statPlan = berserkerStats,
	itemWeights = {
		axes = { dmg = 1.2, surv = 0.8 },
		stats = {
			woundChance = 1.25,
			dotPower = 1.25,
			lifesteal = 1.6,
			vit = 1.25,
			maxHp = 1.25,
			blockChance = 0,
		},
		traits = { rendingGash = 1.1, sundering = 0.85, runThrough = 0.85 },
	},
	trunk = berserkerTrunk,
	branches = { hurricane, butcher },
}

-- PROJEKT §5: one foe at a time; crits and finishers count, the survival only against that foe
local champion: DirectionDef = {
	id = C,
	class = "Warrior",
	order = 3,
	role = "damage",
	nameKey = "path.champion.name",
	descKey = "path.champion.desc",
	titleId = "path_champion",
	-- the tab icon and STATY 3 (blocks nothing): swords of both pools and the saber, any off-hand
	weapon = { main = { "sword2h", "sword1h", "saber1h" } },
	statPlan = championStats,
	itemWeights = {
		axes = { dmg = 1.2, surv = 1.0 },
		stats = { critChance = 1.3, critDmg = 1.3, atkSpeed = 1.1, blockChance = 0.8 },
		traits = { swordplay = 1.3, runThrough = 1.1, twinCut = 1.1 },
	},
	trunk = championTrunk,
	branches = { slayer, gladiator },
}

local tree: Types.TreeDef = {
	version = 1,
	layout = {
		chooseLevel = 10,
		directionPick = "firstPoint",
		branchPick = "firstPoint",
		side = { max = 1, maxRows = 3 },
		touch = { rows = 2 },
		keystoneMax = 1,
	},
	directions = { guardian, berserker, champion },
}

return tree
