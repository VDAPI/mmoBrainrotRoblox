--!strict
-- Mage tree 2.0, variant A v2 "Three oaths" (owner's pick 2026-12-15; design: zespol/drzewka/mag/A/PROJEKT.md and
-- drzewo.json, engine contract: docs/zespol/drzewka/KONTRAKT.md). Returns a TreeDef: three exclusive directions
-- (Destroyer = area, Arcanist = single target and duels, Runist = support and control), each with a trunk (10-24),
-- two branches (28-88: the main one to the end, a side one up to row 36), one keystone with a drawback, two master
-- nodes after it and one bridge per foreign direction (a node only the listed main direction may buy).
-- Every node has one rank and costs 2-8 points: trunk 12 + branch 14 + keystone 4 + master 14 = 44 of the 50 points
-- of level 100; the side branch (6) and a bridge (4) tempt for the other 6 (54 in all, so 4 always stay unbought).
-- Nodes marked ELEMENT change with the weapon's element (`variants`, weapon.element = fire / ice / lightning).
-- `todo` = a mechanic no hook covers yet; the list with files and sizes: zespol/drzewka/mag/WDROZENIE.md. Until the
-- engine (Logic/Paths, Paths/Types TreeDef) is on main this file is loaded by nothing but the checks; then
-- Data/Paths/Mage returns it (and the skill unlocks move: Vortex and Discharge to 10, Cataclysm and Torrent to 40).

local SkillData = require("../Skills")

local function ref(field: string): any
	return { ref = field }
end

-- A one-rank node: id "<dir>_<name>", texts path.<dir>.<name>.name / .desc (reused keys keep their old placeholders).
local function node(dir: string, name: string, kind: string, glyph: string, cost: number, fields: any?): any
	local out: any = {
		id = `{dir}_{name}`,
		kind = kind,
		maxRank = 1,
		cost = cost,
		glyph = glyph,
		nameKey = `path.{dir}.{name}.name`,
		descKey = `path.{dir}.{name}.desc`,
	}
	for key, value in fields or {} do
		out[key] = value
	end
	return out
end

-- A skill node. A skill the data does not have yet (a new skill of the design) keeps its future id and the texts
-- skill.<id>.name / .desc of the tree section; `todo` says it waits for the skill.
local function skill(dir: string, skillId: string, cost: number, glyph: string?): any
	local def = SkillData.get(skillId)
	local out: any = {
		id = `{dir}_{skillId}`,
		kind = "skill",
		maxRank = 1,
		cost = cost,
		skill = skillId,
		glyph = if def then def.glyph else glyph or "✽",
		nameKey = `skill.{skillId}.name`,
		descKey = `skill.{skillId}.desc`,
	}
	if not def then
		out.todo = "new skill (WDROZENIE.md, skills)"
	end
	return out
end

-- The three element versions of an ELEMENT node: per element its values and text path.<dir>.<name>.<element>;
-- `extra` (optional) holds per element the other variant fields (passive, modify).
local function elements(dir: string, name: string, values: { [string]: any }, extra: { [string]: any }?): any
	local out = {}
	for _, element in { "fire", "ice", "lightning" } do
		local variant: any = {
			weapon = { element = { element } },
			values = values[element],
			descKey = `path.{dir}.{name}.{element}`,
		}
		for key, value in (extra and extra[element]) or {} do
			variant[key] = value
		end
		table.insert(out, variant)
	end
	return out
end

-- A bridge: bought from this direction's column only by a character whose main direction is `owner`.
local function bridge(dir: string, name: string, owner: string, glyph: string, fields: any): any
	local out = node(dir, name, "passive", glyph, 4, fields)
	out.bridge = { ["for"] = { owner } }
	return out
end

local function row(level: number, need: number, kind: string, nodes: { any }, extra: any?): any
	local out: any = { level = level, need = need, kind = kind, nodes = nodes }
	for key, value in extra or {} do
		out[key] = value
	end
	return out
end

-- The branch rows share the levels, needs and costs (PROJEKT.md "Ekonomia punktów"): 28 counts the trunk's 12, the rest
-- the points of the branch itself; the master row 88 is a choice of two.
local function branchRows(
	r28: any,
	r32: { any },
	r36: any,
	r40: any,
	r46: { any },
	r52: any,
	key: any,
	r72: any,
	r88: { any }
): { any }
	return {
		row(28, 12, "normal", { r28 }, { needScope = "trunk" }),
		row(32, 2, "choice", r32),
		row(36, 4, "normal", { r36 }),
		row(40, 6, "skill", { r40 }),
		row(46, 8, "choice", r46),
		row(52, 11, "normal", { r52 }),
		row(60, 14, "keystone", { key }),
		row(72, 18, "polish", { r72 }),
		-- one of the two (QUESTION for the engine: a polish row with two nodes is a choice; `choice` marks it)
		row(88, 24, "polish", r88, { choice = true }),
	}
end

local D, A, R = "destroyer", "arcanist", "runist"

-- Destroyer ---------------------------------------------------------------------------------------------------------
local destroyer = {
	id = D,
	class = "Mage",
	order = 1,
	role = "damage",
	nameKey = "path.destroyer.name",
	descKey = "path.destroyer.tree",
	titleId = "path_destroyer",
	weapon = { main = { "staff", "wand" }, offhand = { "orb" } },
	statPlan = { int = 4, vit = 1 },
	itemWeights = {
		stats = {
			dotPower = 1.3,
			costReduce = 1.3,
			manaRegen = 1.3,
			maxMana = 1.3,
			skillDmg = 1.15,
			magAtk = 1.15,
			int = 1.15,
			basicDmg = 0.7,
		},
		traits = {
			elementalMight = 1.3,
			powerLens = 1.2,
			elementalSpark = 1,
			learnedFormulae = 0.6,
			runicSeal = 0.3,
		},
	},
	trunk = {
		row(10, 0, "skill", { skill(D, "elementalVortex", 2) }),
		row(13, 2, "normal", {
			-- ELEMENT: a status of the Mage on a dying enemy goes on
			node(D, "spill", "passive", "≈", 2, {
				values = { jumps = 2, slow = 0 },
				variants = elements(D, "spill", {
					fire = { jumps = 2, slow = 0 },
					ice = { jumps = 2, slow = 30 },
					lightning = { jumps = 3, slow = 0 },
				}),
				-- server/Skills/Tree/Destroyer (spill): burn to the nearest / slow / arc jumps
				passive = { hooks = { spillJumps = "jumps", spillSlow = "slow" } },
			}),
		}),
		row(16, 4, "choice", {
			node(D, "hordes", "passive", "◎", 2, {
				values = { hordes = -20, hordesMin = 4 },
				-- areaCost only after an area cast that hit hordesMin+ enemies (Skills/Tree/Destroyer costHooks)
				passive = { hooks = { hordes = "hordes", hordesMin = "hordesMin" } },
			}),
			node(D, "focusRing", "passive", "◉", 2, {
				values = { focusRing = 25 },
				passive = { hooks = { focusRing = "focusRing" } },
			}),
		}),
		row(20, 6, "normal", {
			-- ELEMENT: the Elemental Trail ground (areaLingering, the element's zone) plus the element's extra
			node(D, "trace", "passive", "♨", 3, {
				values = { trace = 2, freezeAfter = 0, boltEvery = 0 },
				passive = {
					hooks = { areaLingering = "trace", traceFreeze = "freezeAfter", traceBolt = "boltEvery" },
				},
				variants = elements(D, "trace", {
					fire = { trace = 2, freezeAfter = 0, boltEvery = 0 },
					ice = { trace = 2, freezeAfter = 3, boltEvery = 0 },
					lightning = { trace = 2, freezeAfter = 0, boltEvery = 1 },
				}),
			}),
		}),
		row(24, 9, "choice", {
			node(D, "mantle", "passive", "🛡", 3, {
				values = { mantle = 15 },
				passive = { hooks = { vortexGuard = "mantle" } },
			}),
			node(D, "cascade", "passive", "≈", 3, {
				values = { cascade = 3 },
				passive = { hooks = { areaKillMana = "cascade" } },
			}),
		}),
		-- bridges of the other directions into the Destroyer's column
		row(30, 0, "normal", {
			bridge(D, "shards", A, "✳", {
				values = { shards = 30, shardsRadius = 6 },
				passive = { hooks = { shards = "shards", shardsRadius = "shardsRadius" } },
			}),
			bridge(D, "blastRunes", R, "☄", {
				values = { blastRunes = 2 },
				-- Rune Burst's circle x blastRunes; the burst carries the rune's status (RuneService.fade)
				passive = { hooks = { blastRunes = "blastRunes" } },
			}),
		}),
	},
	branches = {
		{
			id = "doom",
			nameKey = "path.destroyer.branch.doom.name",
			descKey = "path.destroyer.branch.doom.desc",
			glyph = "☄",
			rows = branchRows(
				node(D, "burden", "passive", "⛰", 2, {
					-- heavyCd: the text's number; the rule is Data/Paths/DestroyerRules.heavyCd
					values = { burden = 30, burdenCast = 0.4, heavyCd = 20 },
					passive = { hooks = { burden = "burden", burdenCast = "burdenCast" } },
				}),
				{
					node(D, "gravity", "passive", "◉", 2, {
						values = { gravity = 2 },
						passive = { hooks = { gravity = "gravity" } },
					}),
					node(D, "rift", "passive", "⛰", 2, {
						values = { rift = 6 },
						passive = { hooks = { rift = "rift" } },
					}),
				},
				node(D, "calm", "passive", "○", 2, {
					values = { calm = 40, calmWait = 3, calmRadius = 20 },
					passive = { hooks = { calm = "calm", calmWait = "calmWait", calmRadius = "calmRadius" } },
				}),
				skill(D, "cataclysm", 2),
				{
					-- ELEMENT
					node(D, "detonation", "passive", "✴", 3, {
						values = { blast = 60, shatter = 0, jumps = 0 },
						variants = elements(D, "detonation", {
							fire = { blast = 60, shatter = 0, jumps = 0 },
							ice = { blast = 0, shatter = 80, jumps = 0 },
							lightning = { blast = 0, shatter = 0, jumps = 4 },
						}),
						passive = {
							hooks = { detonateBlast = "blast", detonateShatter = "shatter", detonateJumps = "jumps" },
						},
					}),
					node(D, "bedrock", "passive", "■", 3, {
						values = { bedrock = 1 },
						passive = { hooks = { bedrock = "bedrock" } },
					}),
				},
				node(D, "doomEcho", "passive", "↗", 3, {
					values = { doomEcho = 2 },
					passive = { hooks = { doomEcho = "doomEcho" } },
				}),
				node(D, "apocalypse", "keystone", "☄", 4, {
					values = { apocalypse = 1.5, apocalypseCap = 2.1, missiles = -50, lockout = 1.5 },
					drawbackKey = "path.destroyer.apocalypse.drawback",
					passive = {
						hooks = {
							apocalypse = "apocalypse",
							apocalypseCap = "apocalypseCap",
							apocalypseMissiles = "missiles",
							apocalypseLock = "lockout",
						},
					},
				}),
				node(D, "skyfire", "modify", "🔥", 6, {
					values = { skyfire = 4, skyfirePct = 20 },
					-- the field (bp lingering); the second pull half way: Skills/Tree/Destroyer
					modify = {
						skill = "cataclysm",
						bp = { lingering = { pct = ref("skyfirePct"), duration = ref("skyfire"), kind = "element" } },
					},
					passive = { hooks = { skyfire = "skyfire" } },
				}),
				{
					node(D, "starCrater", "passive", "★", 8, {
						values = { starCrater = 1 },
						passive = { hooks = { starCrater = "starCrater" } },
					}),
					node(D, "doomStar", "passive", "☆", 8, {
						values = { doomStar = 1 },
						passive = { hooks = { doomStar = "doomStar" } },
					}),
				}
			),
		},
		{
			id = "storm",
			nameKey = "path.destroyer.branch.storm.name",
			descKey = "path.destroyer.branch.storm.desc",
			glyph = "⚡",
			rows = branchRows(
				-- ELEMENT
				node(D, "chain", "passive", "↗", 2, {
					values = { chainCd = 8, slow = 0, jumps = 0 },
					variants = elements(D, "chain", {
						fire = { chainCd = 8, slow = 0, jumps = 0 },
						ice = { chainCd = 8, slow = 20, jumps = 0 },
						lightning = { chainCd = 8, slow = 0, jumps = 2 },
					}),
					passive = { hooks = { chainCd = "chainCd", chainSlow = "slow", chainJumps = "jumps" } },
				}),
				{
					node(D, "tailwind", "passive", "»", 2, {
						values = { tailwind = 1 },
						passive = { hooks = { tailwind = "tailwind" } },
					}),
					node(D, "converge", "passive", "◎", 2, {
						values = { converge = 1 },
						passive = { hooks = { converge = "converge" } },
					}),
				},
				node(D, "wrath", "modify", "⚡", 2, {
					values = { wrath = 0.5 },
					modify = { skill = "elementalVortex", bp = { cdrPerTarget = { sec = ref("wrath"), max = 5 } } },
					-- the other spells' hits shorten the Vortex too (Skills/Tree/Destroyer)
					passive = { hooks = { wrath = "wrath" } },
				}),
				skill(D, "elementalBurst", 2, "✳"),
				{
					node(D, "leap", "passive", "»", 3, {
						values = { leap = 40 },
						passive = { hooks = { leap = "leap" } },
					}),
					node(D, "deluge", "passive", "✳", 3, {
						values = { deluge = 5 },
						-- Elemental Burst's charges (Skills/Tree/Destroyer, Logic/TreeDestroyer.burstMax)
						passive = { hooks = { deluge = "deluge" } },
					}),
				},
				node(D, "cycloneEye", "passive", "◉", 3, {
					values = { cycloneEye = 1 },
					passive = { hooks = { cycloneEye = "cycloneEye" } },
				}),
				node(D, "endlessStorm", "keystone", "⚡", 4, {
					values = { stormBurn = 2, stormGap = 2 },
					drawbackKey = "path.destroyer.endlessStorm.drawback",
					disables = { nodes = { "destroyer_cascade", "destroyer_tailwind" } },
					passive = { hooks = { stormBurn = "stormBurn", stormGap = "stormGap" } },
				}),
				node(D, "stormHeart", "passive", "❖", 6, {
					values = { stormHeart = 10 },
					passive = { hooks = { stormHeart = "stormHeart" } },
				}),
				{
					node(D, "livingBolt", "passive", "⚡", 8, {
						values = { livingBolt = 6 },
						passive = { hooks = { livingBolt = "livingBolt" } },
					}),
					node(D, "anchoredVortex", "passive", "◎", 8, {
						values = { anchoredVortex = 1 },
						passive = { hooks = { anchoredVortex = "anchoredVortex" } },
					}),
				}
			),
		},
	},
}

-- Arcanist ----------------------------------------------------------------------------------------------------------
local arcanist = {
	id = A,
	class = "Mage",
	order = 2,
	role = "damage",
	nameKey = "path.arcanist.name",
	descKey = "path.arcanist.tree",
	titleId = "path_arcanist",
	weapon = { main = { "runestaff", "wand" }, offhand = { "tome" } },
	statPlan = { int = 5 },
	itemWeights = {
		stats = {
			critChance = 1.2,
			critDmg = 1.2,
			magicPierce = 1.2,
			skillDmg = 1.2,
			maxMana = 1.2,
			manaRegen = 1.2,
			costReduce = 1.2,
			dotPower = 0.8,
			basicDmg = 0.6,
		},
		traits = {
			runicSeal = 1.3,
			learnedFormulae = 1.3,
			elementalSpark = 1,
			powerLens = 0.6,
			elementalMight = 0.3,
		},
	},
	trunk = {
		row(10, 0, "skill", { skill(A, "arcaneDischarge", 2) }),
		row(13, 2, "normal", {
			node(A, "recoup", "passive", "⇄", 2, {
				-- a Discharge of recoupCharges+ charges gives back recoup % of the mana of the spells since the last one
				values = { recoup = 15, recoupCharges = 4 },
				passive = { hooks = { recoup = "recoup", recoupCharges = "recoupCharges" } },
			}),
		}),
		row(16, 4, "choice", {
			node(A, "resonance", "passive", "♒", 2, {
				values = { resonance = 15 },
				passive = { hooks = { resonance = "resonance" } },
			}),
			node(A, "overflow", "passive", "⚠", 2, {
				values = { overflowMax = 6, overflowCost = 4.3 },
				-- up to overflowMax charges (SkillService's cap); the surcharge per charge doubles (chargeCost = +
				-- Data/Skills ARCANE_CHARGES.cost)
				passive = { hooks = { chargeCost = "overflowCost", chargeMax = "overflowMax" } },
			}),
		}),
		row(20, 6, "normal", {
			-- ELEMENT
			node(A, "brand", "passive", "◈", 3, {
				-- Discharge marks the target for brand s: fire = your burn on it never ends, ice = castSlow % attack slow,
				-- lightning = the bolt jumps to `jumps` more enemies at jumpPct % (Skills/Tree/Arcanist)
				values = { brand = 6 },
				passive = {
					hooks = {
						brand = "brand",
						brandBurn = "burn",
						brandCastSlow = "castSlow",
						brandJumps = "jumps",
						brandJumpPct = "jumpPct",
					},
				},
				variants = elements(A, "brand", {
					fire = { brand = 6, burn = 1 },
					ice = { brand = 6, castSlow = 30 },
					lightning = { brand = 6, jumps = 1, jumpPct = 50 },
				}),
			}),
		}),
		row(24, 9, "choice", {
			node(A, "arcaneWard", "passive", "🛡", 3, {
				values = { arcaneWard = 20 },
				passive = { hooks = { arcaneWard = "arcaneWard" } },
			}),
			node(A, "invocation", "modify", "☀", 3, {
				values = { invocation = 20 },
				modify = { skill = "evocation", bp = { empower = { pct = ref("invocation"), uses = 3 } } },
			}),
		}),
		row(30, 0, "normal", {
			bridge(A, "shard", D, "✴", {
				values = { shardMin = 3, shardRadius = 4, shardPct = 50 },
				passive = { hooks = { shardMin = "shardMin", shardRadius = "shardRadius", shardPct = "shardPct" } },
				-- QUESTION (owner): a Destroyer has no Arcane Discharge, so its charges only raise spell cost / damage
				-- (ARCANE_CHARGES) and the burst never fires; the mechanic works (Skills/Tree/Arcanist)
			}),
			bridge(A, "breakRune", R, "⊙", {
				-- an enemy casting in your rune is interrupted, once per breakRune s per enemy (Skills/Tree/Arcanist)
				values = { breakRune = 15 },
				passive = { hooks = { breakRune = "breakRune" } },
			}),
		}),
	},
	branches = {
		{
			id = "duelist",
			nameKey = "path.arcanist.branch.duelist.name",
			descKey = "path.arcanist.branch.duelist.desc",
			glyph = "⚔",
			rows = branchRows(
				node(A, "mirror", "passive", "◇", 2, {
					-- PvP: the first spell within mirror s of your Mana Shield goes back to its caster (monster abilities
					-- are no spells: they never come through Skills/Context)
					values = { mirror = 1 },
					passive = { hooks = { mirror = "mirror" } },
				}),
				{
					node(A, "shadowStep", "passive", "»", 2, {
						values = { shadowStep = 2 },
						passive = { hooks = { shadowStep = "shadowStep" } },
					}),
					node(A, "blinkTrail", "passive", "≈", 2, {
						values = { blinkTrail = 40 },
						passive = { hooks = { blinkTrail = "blinkTrail" } },
					}),
				},
				node(A, "powerWindow", "passive", "◐", 2, {
					values = { powerWindow = 2 },
					passive = { hooks = { powerWindow = "powerWindow" } },
				}),
				skill(A, "counterspell", 2, "⊙"),
				{
					node(A, "mageHunter", "passive", "◎", 3, {
						values = { mageHunter = 25 },
						passive = { hooks = { mageHunter = "mageHunter" } },
					}),
					node(A, "escapist", "passive", "↗", 3, {
						values = { escapistHp = 35, escapistCd = 30 },
						passive = { hooks = { escapistHp = "escapistHp", escapistCd = "escapistCd" } },
					}),
				},
				node(A, "counterMaster", "passive", "❖", 3, {
					values = { counterCharges = 2, counterBlink = 3 },
					passive = { hooks = { counterCharges = "counterCharges", counterBlink = "counterBlink" } },
				}),
				node(A, "duelOath", "keystone", "⚔", 4, {
					values = {
						oathTime = 8,
						oathDmg = 30,
						oathGuard = 20,
						oathPvpDmg = 15,
						oathPvpGuard = 10,
						oathRange = 30,
						oathMana = 30,
					},
					-- Arcane Discharge challenges its target for oathTime s (Skills/Tree/Arcanist)
					passive = {
						hooks = {
							oathTime = "oathTime",
							oathDmg = "oathDmg",
							oathGuard = "oathGuard",
							oathPvpDmg = "oathPvpDmg",
							oathPvpGuard = "oathPvpGuard",
							oathRange = "oathRange",
							oathMana = "oathMana",
						},
					},
					drawbackKey = "path.arcanist.duelOath.drawback",
				}),
				node(A, "duelEnd", "passive", "👑", 6, {
					-- the challenged dies: the challenge goes to the nearest monster within oathRange, duelEndMana % back
					values = { duelEnd = 1, duelEndMana = 20 },
					passive = { hooks = { duelEnd = "duelEnd", duelEndMana = "duelEndMana" } },
				}),
				{
					node(A, "noEscape", "passive", "⛓", 8, {
						values = { noEscape = 2 },
						passive = { hooks = { noEscape = "noEscape" } },
					}),
					node(A, "readMoves", "passive", "👁", 8, {
						-- a cue when the challenged starts a cast (Skills/Tree/Arcanist); the client's early icon over its
						-- head (readMoves s) comes with the HUD work
						values = { readMoves = 0.5 },
						passive = { hooks = { readMoves = "readMoves" } },
					}),
				}
			),
		},
		{
			id = "executor",
			nameKey = "path.arcanist.branch.executor.name",
			descKey = "path.arcanist.branch.executor.desc",
			glyph = "✴",
			rows = branchRows(
				node(A, "manaWell", "modify", "∞", 2, {
					values = { manaWell = 8, manaWellGuard = 1 },
					modify = { skill = "evocation", bp = { grantCharges = 4, values = { mana = ref("manaWell") } } },
					passive = { hooks = { manaWellGuard = "manaWellGuard" } }, -- one blow does not break Evocation
				}),
				{
					node(A, "stacking", "passive", "↑", 2, {
						values = { stacking = 3, stackingMax = 30 },
						passive = { hooks = { stacking = "stacking", stackingMax = "stackingMax" } },
					}),
					node(A, "execution", "modify", "☠", 2, {
						values = { executionHp = 30, executionMul = 1.5 },
						modify = {
							skill = "arcaneDischarge",
							bp = { finisher = { hp = ref("executionHp"), mul = ref("executionMul") } },
						},
					}),
				},
				node(A, "pierce", "passive", "⇒", 2, {
					-- a Discharge of 4+ charges: the target takes pierce % more from everyone for pierceTime s
					-- (vulnerability; Damage has no magic-resistance break)
					values = { pierce = 10, pierceTime = 6 },
					passive = { hooks = { pierce = "pierce", pierceTime = "pierceTime" } },
				}),
				skill(A, "arcaneTorrent", 2),
				{
					node(A, "unbroken", "modify", "■", 3, {
						values = { unbroken = 50 },
						modify = { skill = "arcaneTorrent", bp = { steadfast = true, channelMove = ref("unbroken") } },
					}),
					node(A, "split", "passive", "⇄", 3, {
						values = { split = 50 },
						passive = { hooks = { split = "split" } },
					}),
				},
				node(A, "fuel", "passive", "♨", 3, {
					values = { fuel = 40, fuelWindow = 3 },
					passive = { hooks = { fuel = "fuel", fuelWindow = "fuelWindow" } },
				}),
				node(A, "lastDrop", "keystone", "≈", 4, {
					-- the Torrent runs up to lastDropMax s, until the mana ends (its ticks keep growing); drawback: no
					-- mana regeneration in combat (ResourceService.SetManaRegenBlock)
					values = { lastDrop = 1, lastDropMax = 60 },
					passive = { hooks = { lastDrop = "lastDrop", lastDropMax = "lastDropMax" } },
					drawbackKey = "path.arcanist.lastDrop.drawback",
				}),
				node(A, "torrentEcho", "passive", "↗", 6, {
					values = { torrentEcho = 4 },
					passive = { hooks = { torrentEcho = "torrentEcho" } },
				}),
				{
					node(A, "decay", "passive", "✴", 8, {
						values = { decay = 10, decayShare = 50 },
						passive = { hooks = { decay = "decay", decayShare = "decayShare" } },
					}),
					node(A, "torrentGift", "passive", "♥", 8, {
						values = { torrentGift = 10 },
						passive = { hooks = { torrentGift = "torrentGift" } },
					}),
				}
			),
		},
	},
}

-- Runist ------------------------------------------------------------------------------------------------------------
local runist = {
	id = R,
	class = "Mage",
	order = 3,
	role = "support",
	nameKey = "path.runist.name",
	descKey = "path.runist.tree",
	titleId = "path_runist",
	weapon = { main = { "staff" }, offhand = { "tome" } },
	statPlan = { int = 3, vit = 2 },
	itemWeights = {
		stats = {
			maxMana = 1.3,
			manaRegen = 1.3,
			costReduce = 1.2,
			maxHp = 1.15,
			armor = 1.1,
			mres = 1.1,
			skillDmg = 0.9,
			basicDmg = 0.6,
		},
		traits = {
			runicSeal = 1.3,
			learnedFormulae = 1.1,
			elementalSpark = 0.8,
			powerLens = 0.8,
			elementalMight = 0.6,
		},
	},
	trunk = {
		-- ELEMENT through the skill (adaptive: the weapon's element is the status)
		row(10, 0, "skill", { skill(R, "weaveRune", 2, "◈") }),
		row(13, 2, "normal", {
			-- ELEMENT: the O1 of each pool (Ember Shield / Ice Barrier / Storm Armor) shares itself
			node(R, "sharedShield", "modify", "🛡", 2, {
				variants = elements(R, "sharedShield", {
					fire = { share = 50, sharedSolo = 50 },
					ice = { share = 50, sharedSolo = 50 },
					lightning = { share = 5, sharedSolo = 50 },
				}, {
					fire = { modify = { skill = "emberShield", bp = { secondTarget = ref("share") } } },
					ice = { modify = { skill = "iceBarrier", bp = { secondTarget = ref("share") } } },
					lightning = {
						modify = { skill = "stormArmor", bp = { allyShield = { hpPct = ref("share"), duration = 8 } } },
					},
				}),
				-- alone (no ally within AURA.radius): +sharedSolo % of the shield on you (Skills/Tree/Runist.afterCast)
				values = { share = 50, sharedSolo = 50 },
				passive = { hooks = { sharedSolo = "sharedSolo" } },
			}),
		}),
		row(16, 4, "choice", {
			node(R, "focusAura", "aura", "◎", 2, {
				values = { focusAura = 20 },
				aura = {
					category = "allyFocus",
					stats = { manaRegen = "focusAura", energyRegen = "focusAura" },
					radius = 30,
				},
			}),
			node(R, "loneWarden", "passive", "○", 2, {
				values = { loneRunes = 40, loneSelf = 10, loneRadius = 30 },
				passive = { hooks = { loneRunes = "loneRunes", loneSelf = "loneSelf", loneRadius = "loneRadius" } },
			}),
		}),
		row(20, 6, "normal", {
			node(R, "runeBurst", "passive", "✳", 3, {
				values = { runeBurst = 30 },
				passive = { hooks = { runeBurst = "runeBurst" } },
			}),
		}),
		row(24, 9, "choice", {
			node(R, "cleanse", "passive", "☘", 3, {
				values = { cleanse = 8 },
				passive = { hooks = { cleanse = "cleanse" } },
			}),
			node(R, "anchor", "passive", "⛓", 3, {
				values = { anchor = 30 },
				passive = { hooks = { anchor = "anchor" } },
			}),
		}),
		row(30, 0, "normal", {
			bridge(R, "spillRune", D, "≈", {
				values = { spillRune = 3 },
				-- an enemy dying with your status (Spill's moment) leaves the slowing rune (Skills/Tree/Runist)
				passive = { hooks = { spillRune = "spillRune" } },
			}),
			bridge(R, "focusRune", A, "∞", {
				values = { focusRune = 1 },
				passive = { hooks = { focusRune = "focusRune" } },
			}),
		}),
	},
	branches = {
		{
			id = "bastion",
			nameKey = "path.runist.branch.bastion.name",
			descKey = "path.runist.branch.bastion.desc",
			glyph = "🛡",
			rows = branchRows(
				node(R, "transfer", "passive", "⇄", 2, {
					-- Mana Shield with an ally selected: RUNE.transferPct % of your mana becomes its shield
					values = { transfer = 1 },
					passive = { hooks = { transfer = "transfer" } },
				}),
				{
					node(R, "retort", "passive", "✴", 2, {
						values = { retort = 1 },
						passive = { hooks = { retort = "retort" } },
					}),
					node(R, "manaGift", "passive", "∞", 2, {
						values = { manaGift = 5 },
						passive = { hooks = { manaGift = "manaGift" } },
					}),
				},
				node(R, "battleBreath", "aura", "⚔", 2, {
					values = { battleBreath = 8 },
					aura = {
						category = "allyAttack",
						stats = { physAtk = "battleBreath", magAtk = "battleBreath" },
						radius = 20,
					},
				}),
				skill(R, "wovenShields", 2, "🛡"),
				{
					node(R, "wall", "aura", "■", 3, {
						values = { wall = 15 },
						aura = { category = "allyGuard", stats = { value = "wall" }, radius = 15, shape = "behind" },
					}),
					node(R, "wardField", "passive", "◯", 3, {
						values = { wardField = 5 },
						passive = { hooks = { wardField = "wardField" } },
					}),
				},
				node(R, "lastBreath", "passive", "♥", 3, {
					values = { lastBreathHp = 30, lastBreathCd = 40 },
					passive = { hooks = { lastBreathHp = "lastBreathHp", lastBreathCd = "lastBreathCd" } },
				}),
				node(R, "warden", "keystone", "🛡", 4, {
					values = { warden = 2, wardenRadius = 30, wardenDmg = -35 },
					drawbackKey = "path.runist.warden.drawback",
					passive = { hooks = { warden = "warden", wardenRadius = "wardenRadius", wardenDmg = "wardenDmg" } },
				}),
				node(R, "unbrokenCircle", "passive", "❤", 6, {
					values = { unbrokenCircle = 90 },
					passive = { hooks = { unbrokenCircle = "unbrokenCircle" } },
				}),
				{
					node(R, "counterShield", "passive", "◇", 8, {
						values = { counterShield = 1 },
						passive = { hooks = { counterShield = "counterShield" } },
					}),
					node(R, "greatShield", "passive", "👑", 8, {
						values = { greatShield = 60 },
						-- a RUNE.greatPct % max HP shield more on every target (one boss blow)
						passive = { hooks = { greatShield = "greatShield" } },
					}),
				}
			),
		},
		{
			id = "bonds",
			nameKey = "path.runist.branch.bonds.name",
			descKey = "path.runist.branch.bonds.desc",
			glyph = "⛓",
			rows = branchRows(
				-- ELEMENT
				node(R, "runeCircle", "passive", "◎", 2, {
					values = { runeCircle = 50, runeCircleWait = 3, runeCircleCc = 2 },
					variants = elements(R, "runeCircle", {
						fire = { runeCircle = 50, runeCircleWait = 3, runeCircleCc = 2 },
						ice = { runeCircle = 50, runeCircleWait = 3, runeCircleCc = 2 },
						lightning = { runeCircle = 50, runeCircleWait = 3 },
					}),
					passive = {
						hooks = {
							runeCircle = "runeCircle",
							runeCircleWait = "runeCircleWait",
							runeCircleCc = "runeCircleCc",
						},
					},
				}),
				{
					node(R, "repel", "modify", "»", 2, {
						values = { repel = 8 },
						modify = { skill = "weaveRune", bp = { knockback = ref("repel") } },
					}),
					node(R, "pull", "modify", "◉", 2, {
						modify = { skill = "weaveRune", bp = { pull = true } },
					}),
				},
				node(R, "bonds", "passive", "⛓", 2, {
					values = { bonds = 15 },
					passive = { hooks = { bonds = "bonds" } },
				}),
				skill(R, "sealCage", 2, "⛓"),
				{
					node(R, "bondChain", "passive", "↗", 3, {
						values = { bondChain = 1 },
						passive = { hooks = { bondChain = "bondChain" } },
					}),
					node(R, "silence", "passive", "○", 3, {
						values = { silence = 2 },
						passive = { hooks = { silence = "silence" } },
					}),
				},
				node(R, "runeWeb", "passive", "≡", 3, {
					values = { runeWeb = 1 },
					passive = { hooks = { runeWeb = "runeWeb" } },
				}),
				node(R, "fieldLord", "keystone", "⛓", 4, {
					values = { fieldRunes = 6, fieldCc = 50, fieldDmg = -30 },
					drawbackKey = "path.runist.fieldLord.drawback",
					passive = { hooks = { fieldRunes = "fieldRunes", fieldCc = "fieldCc", fieldDmg = "fieldDmg" } },
				}),
				node(R, "stillness", "passive", "■", 6, {
					values = { stillnessMin = 3, stillness = 2, stillnessCd = 30 },
					passive = {
						hooks = { stillnessMin = "stillnessMin", stillness = "stillness", stillnessCd = "stillnessCd" },
					},
				}),
				{
					node(R, "cell", "passive", "▣", 8, {
						values = { cell = 30 },
						-- healCut on locked players (monsters do not heal in a fight)
						passive = { hooks = { cell = "cell" } },
					}),
					node(R, "pen", "passive", "◯", 8, {
						values = { pen = 2 },
						-- a cage on a boss slows it and locks its adds in (RuneService.closeCage)
						passive = { hooks = { pen = "pen" } },
					}),
				}
			),
		},
	},
}

-- QUESTIONS for the engine (WDROZENIE.md): bridgeMax (one bridge per character) and the polish row's choice.
return table.freeze({
	version = 1,
	layout = {
		chooseLevel = 10,
		directionPick = "firstPoint",
		branchPick = "firstPoint",
		side = { max = 1, maxRows = 3 },
		touch = nil,
		keystoneMax = 1,
		bridgeMax = 1,
	},
	directions = { destroyer, arcanist, runist },
})
