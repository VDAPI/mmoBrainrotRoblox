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
				variants = elements(D, "spill", {
					fire = { jumps = 2 },
					ice = { jumps = 2, slow = 30 },
					lightning = { jumps = 3 },
				}),
				todo = "on the death of an enemy with the Mage's status: burn to 2 nearest / chill + 30% slow / arc 3 jumps",
			}),
		}),
		row(16, 4, "choice", {
			node(D, "hordes", "passive", "◎", 2, {
				values = { hordes = -20, hordesMin = 4 },
				-- today: every area spell costs less; the 4+ targets condition is the todo
				passive = { hooks = { areaCost = "hordes" } },
				todo = "areaCost only when the previous area cast hit hordesMin+ enemies",
			}),
			node(D, "focusRing", "passive", "◉", 2, {
				values = { focusRing = 25 },
				todo = "an area spell that hits exactly one enemy: +focusRing% (and a smaller circle on the client)",
			}),
		}),
		row(20, 6, "normal", {
			-- ELEMENT: the Elemental Trail ground (areaLingering, the element's zone) plus the element's extra
			node(D, "trace", "passive", "♨", 3, {
				values = { trace = 2 },
				passive = { hooks = { areaLingering = "trace" } },
				variants = elements(D, "trace", {
					fire = { trace = 2 },
					ice = { trace = 2, freezeAfter = 3 },
					lightning = { trace = 2, boltEvery = 1 },
				}),
				todo = "ice: freezeAfter s in the zone freezes; lightning: a bolt from the zone every boltEvery s",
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
				todo = "an Arcane Discharge kill splashes shards% of its damage on enemies within shardsRadius",
			}),
			bridge(D, "blastRunes", R, "☄", {
				values = { blastRunes = 2 },
				todo = "Rune Burst x blastRunes radius and it spreads the rune's status",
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
					values = { burden = 30, burdenCast = 0.4, heavyCd = 20 },
					todo = "spells with cooldown >= heavyCd: +burden% damage, +burdenCast s cast; with Calm the larger counts",
				}),
				{
					node(D, "gravity", "passive", "◉", 2, {
						values = { gravity = 2 },
						todo = "a heavy spell pulls the enemies it hits gravity studs to its centre",
					}),
					node(D, "rift", "passive", "⛰", 2, {
						values = { rift = 6 },
						todo = "a heavy spell leaves a status crater for rift s that blocks the way",
					}),
				},
				node(D, "calm", "passive", "○", 2, {
					values = { calm = 40, calmWait = 3, calmRadius = 20 },
					todo = "calmWait s without a cast: the next area spell +calm% and calmRadius% wider (not with Burden)",
				}),
				skill(D, "cataclysm", 2),
				{
					-- ELEMENT
					node(D, "detonation", "passive", "✴", 3, {
						variants = elements(D, "detonation", {
							fire = { blast = 60 },
							ice = { shatter = 80 },
							lightning = { jumps = 4 },
						}),
						todo = "the end of Cataclysm detonates: burns explode / frozen shatter / shocked chain",
					}),
					node(D, "bedrock", "passive", "■", 3, {
						todo = "heavy spells (cooldown >= heavyCd) cannot be interrupted",
					}),
				},
				node(D, "doomEcho", "passive", "↗", 3, {
					values = { doomEcho = 2 },
					todo = "after Cataclysm the next heavy spell recovers doomEcho x faster",
				}),
				node(D, "apocalypse", "keystone", "☄", 4, {
					values = { apocalypse = 1.5, apocalypseCap = 2.1, missiles = -50, lockout = 1.5 },
					drawbackKey = "path.destroyer.apocalypse.drawback",
					todo = "heavy spells x apocalypse (with Burden / Calm at most apocalypseCap); drawback: projectiles "
						.. "missiles%, lockout s without casts after a heavy spell",
				}),
				node(D, "skyfire", "modify", "🔥", 6, {
					values = { skyfire = 4 },
					todo = "Cataclysm leaves a field for skyfire s that pulls a second time (bp lingering + pull)",
				}),
				{
					node(D, "starCrater", "passive", "★", 8, {
						todo = "every Cataclysm wave leaves an Elemental Trail zone",
					}),
					node(D, "doomStar", "passive", "☆", 8, {
						todo = "one enemy in Cataclysm's circle: every wave strikes only it",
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
					values = { chainCd = 8 },
					variants = elements(D, "chain", {
						fire = { chainCd = 8 },
						ice = { chainCd = 8, slow = 20 },
						lightning = { chainCd = 8, jumps = 2 },
					}),
					todo = "an area spell with cooldown <= chainCd jumps to 1 more enemy: burns / slows / jumps twice",
				}),
				{
					node(D, "tailwind", "passive", "»", 2, {
						todo = "every spell is cast while running at full speed (castMove 100 on all)",
					}),
					node(D, "converge", "passive", "◎", 2, {
						todo = "chain jumps return to the enemy with the most health",
					}),
				},
				node(D, "wrath", "modify", "⚡", 2, {
					values = { wrath = 0.5 },
					modify = { skill = "elementalVortex", bp = { cdrPerTarget = { sec = ref("wrath"), max = 5 } } },
					todo = "the design counts the hits of every spell, not only the Vortex's own (extension)",
				}),
				skill(D, "elementalBurst", 2, "✳"),
				{
					node(D, "leap", "passive", "»", 3, {
						todo = "Blink through an enemy leaves a status blast",
					}),
					node(D, "deluge", "modify", "✳", 3, {
						values = { deluge = 5 },
						todo = "Elemental Burst has deluge charges instead of 3 (modify, once the skill exists)",
					}),
				},
				node(D, "cycloneEye", "passive", "◉", 3, {
					todo = "a chain jump through your Vortex gives back 1 Elemental Burst charge",
				}),
				node(D, "endlessStorm", "keystone", "⚡", 4, {
					values = { stormBurn = 2, stormGap = 2 },
					drawbackKey = "path.destroyer.endlessStorm.drawback",
					disables = { nodes = { "destroyer_cascade", "destroyer_tailwind" } },
					todo = "the Vortex lasts while it hits an enemy every stormGap s; it burns stormBurn% mana a second",
				}),
				node(D, "stormHeart", "passive", "❖", 6, {
					values = { stormHeart = 10 },
					todo = "every stormHeart-th chain jump makes a small vortex that pulls",
				}),
				{
					node(D, "livingBolt", "passive", "⚡", 8, {
						values = { livingBolt = 6 },
						todo = "livingBolt+ enemies in the Vortex: chains have no distance limit",
					}),
					node(D, "anchoredVortex", "passive", "◎", 8, {
						todo = "the Vortex sticks to an elite or a boss and follows it",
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
				values = { breakRune = 15 },
				todo = "an enemy starting a cast in your rune is interrupted (once per breakRune s per enemy)",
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
						values = { readMoves = 0.5 },
						todo = "you see the challenged's cast (bosses too) readMoves s early",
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
					fire = { share = 50 },
					ice = { share = 50 },
					lightning = { share = 5 },
				}, {
					fire = { modify = { skill = "emberShield", bp = { secondTarget = ref("share") } } },
					ice = { modify = { skill = "iceBarrier", bp = { secondTarget = ref("share") } } },
					lightning = {
						modify = { skill = "stormArmor", bp = { allyShield = { hpPct = ref("share"), duration = 8 } } },
					},
				}),
				todo = "alone (no ally near): the shield is stronger on you instead",
			}),
		}),
		row(16, 4, "choice", {
			-- kind "aura" (with `aura`) once BuffCategories has a regeneration ally category
			node(R, "focusAura", "passive", "◎", 2, {
				values = { focusAura = 20 },
				todo = "a party aura (PartyAuraService, radius 30): +focusAura% mana and energy regeneration; needs "
					.. "an ally category for regeneration (BuffCategories)",
			}),
			node(R, "loneWarden", "passive", "○", 2, {
				values = { loneRunes = 40, loneSelf = 10, loneRadius = 30 },
				todo = "no ally within loneRadius: runes +loneRunes%, you +loneSelf%",
			}),
		}),
		row(20, 6, "normal", {
			node(R, "runeBurst", "passive", "✳", 3, {
				values = { runeBurst = 30 },
				todo = "a rune that fades explodes: its status and a runeBurst% slow around",
			}),
		}),
		row(24, 9, "choice", {
			node(R, "cleanse", "passive", "☘", 3, {
				values = { cleanse = 8 },
				todo = "an ally stepping into a rune loses 1 harmful effect (once per cleanse s per ally)",
			}),
			node(R, "anchor", "passive", "⛓", 3, {
				values = { anchor = 30 },
				todo = "enemies in a rune are slowed anchor% and cannot dash",
			}),
		}),
		row(30, 0, "normal", {
			bridge(R, "spillRune", D, "≈", {
				values = { spillRune = 3 },
				todo = "a status that jumps by Spill leaves a small slowing rune under the enemy for spillRune s",
			}),
			bridge(R, "focusRune", A, "∞", {
				todo = "Evocation places a rune: allies in it regain mana",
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
					todo = "Mana Shield can be cast on an ally: your mana absorbs its damage",
				}),
				{
					node(R, "retort", "passive", "✴", 2, {
						todo = "a breaking shield of yours bursts its status into the attacker",
					}),
					node(R, "manaGift", "passive", "∞", 2, {
						values = { manaGift = 5 },
						todo = "a shield of yours that lasts to its end gives the ally manaGift% mana",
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
						todo = "every wardField s your runes give a small shield to allies in them",
					}),
				},
				node(R, "lastBreath", "passive", "♥", 3, {
					values = { lastBreathHp = 30, lastBreathCd = 40 },
					todo = "an ally in the aura below lastBreathHp% gets a shield at once (once per lastBreathCd s)",
				}),
				node(R, "warden", "keystone", "🛡", 4, {
					values = { warden = 2, wardenRadius = 30, wardenDmg = -35 },
					drawbackKey = "path.runist.warden.drawback",
					todo = "your shields x warden and on the whole party within wardenRadius; drawback: wardenDmg% "
						.. "damage, your shields never cover you",
				}),
				node(R, "unbrokenCircle", "passive", "❤", 6, {
					values = { unbrokenCircle = 90 },
					todo = "once per unbrokenCircle s an ally in the aura survives a lethal blow with 1 HP "
						.. "(the guardianAngel effect from an aura)",
				}),
				{
					node(R, "counterShield", "passive", "◇", 8, {
						todo = "your shield removes control effects when it lands",
					}),
					node(R, "greatShield", "passive", "👑", 8, {
						values = { greatShield = 60 },
						todo = "once per greatShield s Woven Shields absorb one whole boss blow",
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
					todo = "runes +runeCircle% larger; runeCircleWait s in a rune: fear / freeze / an interrupted "
						.. "cast (not bosses)",
				}),
				{
					node(R, "repel", "modify", "»", 2, {
						values = { repel = 8 },
						todo = "Weave Rune knocks enemies back repel studs when placed (bp knockback, once the skill exists)",
					}),
					node(R, "pull", "modify", "◉", 2, {
						todo = "Weave Rune pulls enemies to its centre when placed (bp pull, once the skill exists)",
					}),
				},
				node(R, "bonds", "passive", "⛓", 2, {
					values = { bonds = 15 },
					todo = "an enemy under your control takes +bonds% damage from everyone",
				}),
				skill(R, "sealCage", 2, "⛓"),
				{
					node(R, "bondChain", "passive", "↗", 3, {
						todo = "your control effect, when it ends, jumps to an enemy next to it",
					}),
					node(R, "silence", "passive", "○", 3, {
						values = { silence = 2 },
						todo = "enemies locked in the Seal Cage cannot cast for silence s",
					}),
				},
				node(R, "runeWeb", "passive", "≡", 3, {
					todo = "your runes link with lines: crossing one gives the status and a slow",
				}),
				node(R, "fieldLord", "keystone", "⛓", 4, {
					values = { fieldRunes = 6, fieldCc = 50, fieldDmg = -30 },
					drawbackKey = "path.runist.fieldLord.drawback",
					todo = "up to fieldRunes runes, your control lasts +fieldCc%; drawback: fieldDmg% to enemies not under "
						.. "your control (bosses too)",
				}),
				node(R, "stillness", "passive", "■", 6, {
					values = { stillnessMin = 3, stillness = 2, stillnessCd = 30 },
					todo = "a Seal Cage with stillnessMin+ enemies stops them for stillness s (once per stillnessCd s)",
				}),
				{
					node(R, "cell", "passive", "▣", 8, {
						values = { cell = 30 },
						todo = "enemies in the Seal Cage heal cell% less",
					}),
					node(R, "pen", "passive", "◯", 8, {
						values = { pen = 2 },
						todo = "the Seal Cage is pen x larger; on a boss it keeps its adds in",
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
