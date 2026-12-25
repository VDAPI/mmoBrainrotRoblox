--!strict
-- Sound effects (S111, DESIGN-16 §3, docs/ANIMACJE.md §7): key -> a few variants, volume, pitch range, roll-off
-- distance. SfxController (client) plays them through the "Effects" sound group (settings.volume); the choice of a key
-- (attack motion, skill, hit material, mix rules) is in Logic/SfxRules. Data only.
--
-- Sound ids come only from the Creator Store with the creator "Roblox", found through the Studio MCP `search_asset`
-- and checked in Play (IsLoaded, TimeLength); every id has a row in docs/ASSETS.md ("Dźwięki (S111)"). Ids are never
-- guessed: a key without ids is silent and the fallback chain picks another key (skill.<id> -> skill.default.<kind>,
-- Logic/SfxRules.skillKey), or the old placeholder plays (interface keys, UI/Sounds router). `hint` is what to look
-- for in the Creator Store and stays after the ids are filled.
--
-- Keys: swing.<light|heavy|blunt|thrust>, bow.draw, bow.release, crossbow.release, wand.cast,
-- hit.<material> and hit.crit (played together with the material), block, miss (also a dodge),
-- skill.default.<strike|cast|blast|heal|buff|dash|trap|call>, skill.<skillId> (SkillVfx.sound names a key),
-- skill.<skillId>.cast (S114: at the cast event, a long wind-up), skill.guardianAngel.save (S114: the angel's save),
-- skill.<skillId>.trigger / .wave and skill.falcon.strike (S115: a trap springing, a later wave or a storm's strike,
-- the falcon's strike), skill.<skillId>.voice and skill.impact.<style> (owner 2026-11-10, skill juice: the cast voice of
-- every active skill and the blow of a projectile spell, Data/SkillJuice),
-- mob.<family>.<attack|hurt|death|aggro>, boss.<bossId>.<roar|attack|death|phase>, telegraph.warn,
-- boss.mechanic.<mark|split|channel> (S134),
-- ui.<loot|loot.rare|loot.legendary|levelup|quest|coin|click|error|lowHp>, S149b ui.worldboss.<spawn|victory>,
-- S151 ui.achievement.
-- Audit R01 (2026-12-15): ui.<buy|craft|craft.tick|potion|invite|boss.announce|fish.bite|fish.catch|gathered|open|
-- close|death> (one sound per kind of done action, EVENTS), fish.<cast|splash|reel>, gather.<mine|herb>,
-- mount.<summon|hoof.grass|hoof.stone>; a new key borrows an existing file (FALLBACK) until its own upload.
-- Owner 2026-12-08 ("jeden dźwięk na wszystko"): weapon.<group>.<start|swing|release|hit> per weapon type
-- (WEAPON_GROUP, Logic/SfxRules.attackKeys / weaponHitKey), swing.unarmed (fists), ui.quest.accept (taking a quest),
-- ui.success (every other "done" click: a purchase, a craft, a mount; the level-up fanfare only for a level). The
-- owner's own CC0 uploads (Data/AudioIds, names in UPLOADS / WEAPON_UPLOADS) replace a key's Creator Store ids once
-- uploaded; until then every key keeps what it had (docs/DZWIEKI.md).
-- S112-S117 call sounds by these keys.
-- 2026-12-23 (docs/zespol/animacje/E00 P5): skill.<id>.crossbow and skill.<id>.cast.crossbow (a shot and its draw with a
-- crossbow in hand; the plain key is the bow's), skill.tail.<style> (the quiet tail after our own heavy blows). A
-- Warrior's blow and a Hunter's shot also play the weapon in hand (weapon.<group>.<swing|start|release|hit>, SKILL_GROUP).

local AudioIds = require("./AudioIds")
local Bosses = require("./Bosses")
local Families = require("./Families")
local SkillJuice = require("./SkillJuice")
local Skills = require("./Skills")

export type Def = {
	ids: { string }, -- "rbxassetid://<digits>" variants; empty = silent (the fallback chain picks another key)
	volume: number, -- 0..1 before the group and priority scaling
	pitch: { number }, -- { min, max } PlaybackSpeed, e.g. { 0.94, 1.06 }
	roll: number, -- RollOffMaxDistance in studs (ignored by 2D keys)
	cooldown: number?, -- seconds before the same key may play again from the same source (hurt, aggro, roar)
	hint: string, -- what to look for in the Creator Store (search words), kept after the ids are filled
	ui: boolean?, -- 2D (no position): interface sounds
	duck: boolean?, -- audit R01 P7: the music dips under it for a moment (Config.Sfx.duck, SettingsController.Duck)
	turns: { number }?, -- 2026-12-23: pitches played in turn instead of a random one of `pitch` (later waves)
	low: boolean?, -- 2026-12-23: the lowest priority: any other sound takes its voice (a blow's tail)
}

-- ids: the variants found and checked in S111 (docs/ASSETS.md); pitch / cooldown / ui as in Def.
type Extra = {
	ids: { string }?,
	pitch: { number }?,
	cooldown: number?,
	ui: boolean?,
	duck: boolean?,
	turns: { number }?,
	low: boolean?,
}

local Sfx = {}

local function d(hint: string, volume: number, roll: number, extra: Extra?): Def
	local e: Extra = extra or {}
	return {
		ids = e.ids or {},
		volume = volume,
		pitch = e.pitch or { 0.94, 1.06 },
		roll = roll,
		cooldown = e.cooldown,
		hint = hint,
		ui = e.ui,
		duck = e.duck,
		turns = e.turns,
		low = e.low,
	}
end

-- Pitch ranges (looks only): swings vary more, bosses less, clicks not at all.
local SWING_PITCH = { 0.92, 1.08 }
local HEAVY_PITCH = { 0.86, 0.94 } -- a lower, heavier take of a shared sound (two-handed, hammers, crossbows)
local BOSS_PITCH = { 0.96, 1.04 }
local FLAT = { 1, 1 }

Sfx.MATERIALS = { "flesh", "armor", "wood", "stone", "bone", "slime" }
-- Hit material of a monster family; MonsterLooks.hitSound overrides it per look (Logic/SfxRules.material).
Sfx.FAMILY_MATERIAL = {
	animal = "flesh",
	humanoid = "armor",
	undead = "bone",
	beast = "flesh",
	elemental = "stone",
	dragon = "armor",
} :: { [string]: string }
-- Owner 2026-12-08: the sound group of every weapon type (Data/AttackMotions.byWeapon). A basic attack plays
-- weapon.<group>.<start|swing|release> instead of the motion's key and its hit adds weapon.<group>.hit over the
-- target's material; a group key without ids falls back to the motion's key (Logic/SfxRules). Clerics' holy weapons
-- swing like maces and ring on the hit.
Sfx.WEAPON_GROUP = table.freeze({
	sword1h = "blade",
	saber1h = "blade",
	sword2h = "blade2h",
	axe1h = "axe",
	axe2h = "axe",
	mace1h = "blunt",
	flail1h = "blunt",
	hammer2h = "blunt",
	scepter = "holy",
	holystaff = "holy",
	spear2h = "spear",
	shortbow = "bow",
	bow = "bow",
	longbow = "bow",
	crossbow = "crossbow",
	heavycrossbow = "crossbow",
	wand = "wand",
	staff = "staff",
	runestaff = "staff",
} :: { [string]: string })
Sfx.WEAPON_SLOTS = table.freeze({ "start", "swing", "release", "hit" })
-- 2026-12-23 (P5): the Warrior's blows that do not land with the weapon in hand: a shield, a shoulder, a foot.
Sfx.SKILL_GROUP = table.freeze({
	shieldBash = "blunt",
	shieldSweep = "blunt",
	charge = "blunt",
	warStomp = "blunt",
} :: { [string]: string })

-- Skills that have their own key (the S110 review sample); the rest use skill.default.<kind> until S114 / S115.
Sfx.SKILL_SAMPLE = {
	"mightyStrike",
	"bladeWhirl",
	"earthquake",
	"cleave",
	"aimedShot",
	"arrowRain",
	"volley",
	"frostTrap",
	"firebolt",
	"fireball",
	"chainLightning",
	"frostNova",
	"holyStrike",
	"radiance",
	"circleOfLight",
	"hammerOfHeaven",
}

local defs: { [string]: Def } = {
	-- Basic attacks: the swing at the start of the blow, the release of a shot or a spell.
	["swing.light"] = d(
		"sword swing whoosh light",
		0.45,
		60,
		{ pitch = SWING_PITCH, ids = { "rbxassetid://12222216", "rbxassetid://15675024286" } }
	),
	["swing.heavy"] = d(
		"heavy weapon swing whoosh",
		0.45,
		60,
		{ pitch = HEAVY_PITCH, ids = { "rbxassetid://12222216" } }
	),
	["swing.blunt"] = d(
		"hammer swing heavy whoosh",
		0.45,
		60,
		{ pitch = HEAVY_PITCH, ids = { "rbxassetid://12222200" } }
	),
	["swing.thrust"] = d(
		"spear thrust quick whoosh",
		0.45,
		60,
		{ pitch = SWING_PITCH, ids = { "rbxassetid://12222208" } }
	),
	-- Owner 2026-12-08: a fist's swing (it took the sword's swing.light before)
	["swing.unarmed"] = d(
		"punch whoosh short cloth",
		0.4,
		60,
		{ pitch = SWING_PITCH, ids = { "rbxassetid://15675024286" } }
	),
	["bow.draw"] = d("bow string draw creak", 0.5, 70),
	["bow.release"] = d("arrow bow release twang", 0.5, 70, { ids = { "rbxassetid://12222140" } }),
	["crossbow.release"] = d(
		"crossbow bolt shot release",
		0.5,
		70,
		{ pitch = HEAVY_PITCH, ids = { "rbxassetid://12222140" } }
	),
	["wand.cast"] = d("magic spell cast short", 0.5, 70, { ids = { "rbxassetid://15675046931" } }),
	-- Hits: the material of the target; a critical hit adds hit.crit on top.
	["hit.flesh"] = d("punch hit flesh impact", 0.6, 70, { ids = { "rbxassetid://12221984" } }),
	["hit.armor"] = d("sword hit metal armor clang", 0.6, 70),
	["hit.wood"] = d("wood hit impact knock", 0.6, 70),
	["hit.stone"] = d("rock stone hit impact", 0.6, 70),
	["hit.bone"] = d("bones hit crack rattle", 0.6, 70, { ids = { "rbxassetid://12222140" } }),
	["hit.slime"] = d("slime squish splat impact", 0.6, 70, { ids = { "rbxassetid://12222152" } }),
	["hit.crit"] = d("critical hit heavy impact boom", 0.7, 70, { ids = { "rbxassetid://12221944" } }),
	-- Defence: a blocked blow, a miss or a dodge (also an absorbed / immune hit, quieter).
	["block"] = d("shield block metal clang", 0.55, 60, { ids = { "rbxassetid://12222225" } }),
	["miss"] = d("whoosh miss air short", 0.4, 60, { ids = { "rbxassetid://15674975792" } }),
	-- 2026-12-15 (audit R01 zbieranie P3): a pickaxe blow on rock and a plant pulled up (GatherLookController)
	["gather.ore"] = d("pickaxe hit rock stone mining chip", 0.55, 60),
	["gather.herb"] = d("plant pull leaves rustle grass", 0.5, 50, { ids = { "rbxassetid://15675037413" } }),
	-- Skills: the default of each kind (Logic/SfxRules.KIND_DEFAULT) and the own keys of the sample.
	["skill.default.strike"] = d(
		"heavy sword slash impact",
		0.6,
		90,
		{ ids = { "rbxassetid://12222216", "rbxassetid://12222208" } }
	),
	["skill.default.cast"] = d("magic spell cast whoosh", 0.6, 90, { ids = { "rbxassetid://15675012262" } }),
	["skill.default.blast"] = d("magic explosion blast impact", 0.6, 90, { ids = { "rbxassetid://12221944" } }),
	["skill.default.heal"] = d("healing magic chime shimmer", 0.6, 90, { ids = { "rbxassetid://15675081158" } }),
	["skill.default.buff"] = d("power up magic buff", 0.6, 90, { ids = { "rbxassetid://10066931761" } }),
	["skill.default.dash"] = d("dash whoosh fast movement", 0.6, 90, { ids = { "rbxassetid://15675028888" } }),
	["skill.default.trap"] = d("trap set metal click", 0.6, 90, { ids = { "rbxassetid://12222170" } }),
	["skill.default.call"] = d("hawk screech bird call", 0.6, 90, { ids = { "rbxassetid://15675062723" } }),
	["telegraph.warn"] = d("warning alarm magic hum short", 0.55, 120, { ids = { "rbxassetid://12221990" } }),
	-- walka-telegrafy (2026-12-15): leaving a red circle before the blow (to that player, 2D) and a cast broken by a stun
	-- (the slip borrows a spear thrust's whoosh, Sfx.FALLBACK: the dash file is a skill's, tests/sfx.spec)
	["ui.slip"] = d("whoosh dodge air fast", 0.6, 0, { ui = true }),
	["combat.interrupt"] = d("glass shatter spell break", 0.65, 120, { ids = { "rbxassetid://12222140" } }),
	-- S134: the party mechanics of bosses 2.0. Audit lochy R01 (P7): each its own sound (they were silent): stand-ins
	-- from the pack and the Creator Store until the owner uploads the signal files (UPLOADS, docs/DZWIEKI.md)
	["boss.mechanic.mark"] = d(
		"dark curse brand ominous whisper",
		0.7,
		150,
		{ pitch = { 0.88, 0.9 }, ids = { AudioIds.vs_mob_undead_aggro_1 or "rbxassetid://12221990" } }
	),
	["boss.mechanic.split"] = d(
		"heavy rumble incoming impact gather",
		0.7,
		150,
		{ pitch = FLAT, ids = { AudioIds.vs_ui_worldboss_spawn_1 or "rbxassetid://12221944" } }
	),
	["boss.mechanic.channel"] = d(
		"magic channel spell chant rising",
		0.7,
		200,
		{ pitch = { 0.86, 0.9 }, ids = { "rbxassetid://15675012262" } }
	),
	-- Interface (2D).
	-- Audit R01 P4: without the paper swipe (Camouflage and the Hunter's voices play it)
	["ui.loot"] = d("item pickup bag rustle", 0.5, 0, { ui = true, ids = { "rbxassetid://10128766965" } }),
	-- Audit R01 P4: rewards never share a file with a skill (the Creator Store ids they had were Holy Strike's and
	-- Radiance's); until the owner's own files (UPLOADS) they borrow another reward's (FALLBACK)
	["ui.loot.rare"] = d("rare item reward chime sparkle", 0.6, 0, { ui = true }),
	["ui.loot.legendary"] = d("legendary item reveal fanfare shimmer", 0.7, 0, { ui = true, duck = true }),
	-- audit lochy-R01 (P5): a Mythic's own reveal (no ids yet: the owner picks one; LootController falls back to
	-- ui.loot.legendary meanwhile)
	["ui.loot.mythic"] = d(
		"deep bell toll with choir swell epic reveal",
		0.8,
		0,
		{ ui = true, pitch = FLAT, duck = true }
	),
	["ui.levelup"] = d("level up fanfare short", 0.7, 0, { ui = true, duck = true, ids = { "rbxassetid://12222253" } }),
	["ui.quest"] = d("quest complete success jingle", 0.65, 0, { ui = true, ids = { "rbxassetid://10128760939" } }),
	-- Owner 2026-12-08: taking a quest (an open book and a short string flourish; the fanfare played here before)
	["ui.quest.accept"] = d(
		"quest accepted scroll open short flourish",
		0.6,
		0,
		{ ui = true, ids = { "rbxassetid://10066968815" } }
	),
	-- Owner 2026-12-08: a done action that is not a level (UI/Sounds "success": a look, a guild, a letter);
	-- audit R01: purchases, crafts, potions, invites... have their own keys (EVENTS)
	["ui.success"] = d("success short pleasant chime", 0.55, 0, { ui = true, ids = { "rbxassetid://12222253" } }),
	-- Owner 2026-12-25: collecting a reward (login, season pass, mail, weekly ranking, guild goal, welcome gift)
	["ui.reward"] = d("reward claimed coins pouch warm harp", 0.55, 0, { ui = true, pitch = { 0.98, 1.02 } }),
	["ui.coin"] = d("coins pickup jingle", 0.45, 0, { ui = true, ids = { "rbxassetid://10066947742" } }),
	["ui.click"] = d("ui button click soft", 0.4, 0, { ui = true, pitch = FLAT, ids = { "rbxassetid://15675032796" } }),
	["ui.error"] = d("ui error buzz short", 0.5, 0, { ui = true, pitch = FLAT, ids = { "rbxassetid://15675075163" } }),
	-- S134f: the low health heartbeat (Hud/LowHpVignette). Audit R01 P2: the heartbeat the boss doors already play
	-- (Data/BossGates.HEARTBEAT). Cooldown shorter than Config.LowHp.beatFast.
	["ui.lowHp"] = d(
		"heartbeat low health thump",
		0.6,
		0,
		{ ui = true, pitch = FLAT, cooldown = 0.5, ids = { "rbxassetid://9043365842" } }
	),
	-- S149b: the world boss wakes / falls (Hud/WorldBossPanel, 2D for everyone who sees the panel); silent until the
	-- owner picks ids (docs/ASSETS.md)
	["ui.worldboss.spawn"] = d("deep war horn blast distant giant awakening", 0.7, 0, { ui = true, pitch = FLAT }),
	["ui.worldboss.victory"] = d("epic victory fanfare choir short", 0.7, 0, { ui = true, pitch = FLAT }),
	-- S151: an achievement done (Hud/AchievementToast); silent until the owner picks an id (docs/ASSETS.md)
	-- S160: the warning banner of a boss's big attack; audit lochy R01 (P7): not the sound of the plain warning, its
	-- own "get out" signal once uploaded (UPLOADS). Audit R01 P4: not the telegraph's id either (it is Lightning Bolt's
	-- too): until the upload it borrows a boss file (FALLBACK)
	["ui.boss.danger"] = d(
		"boss big attack warning alarm deep",
		0.8,
		0,
		{ ui = true, pitch = FLAT, cooldown = 1, duck = true }
	),
	["ui.achievement"] = d("achievement unlocked bright chime short", 0.6, 0, { ui = true, pitch = FLAT }),
	-- Audit R01 P1 (2026-12-15): one family of sounds per kind of done action instead of one ui.success for all
	-- (UI/Sounds names, EVENTS); each borrows an existing file (FALLBACK) until the owner uploads its own (UPLOADS).
	["ui.buy"] = d("coins purchase shop jingle", 0.5, 0, { ui = true }),
	["ui.craft"] = d("anvil hammer strike metal ring", 0.55, 0, { ui = true }),
	["ui.craft.tick"] = d("small metal tick anvil tap", 0.35, 0, { ui = true }),
	["ui.potion"] = d("potion drink gulp bubble", 0.5, 0, { ui = true }),
	["ui.invite"] = d("short horn call invite", 0.45, 0, { ui = true, cooldown = 1 }),
	["ui.boss.announce"] = d("distant war horn long", 0.55, 0, { ui = true, cooldown = 2 }),
	-- owner 2026-12-17 (PLAN §14 "Straż pól"): a field watchtower's horn when a monster comes near the fields
	-- (FieldWatchController, at the tower); borrows the world boss's horn a little higher until its own upload
	["watch.horn"] = d("short hunting horn call from a watchtower", 0.55, 220, { cooldown = 4 }),
	["ui.fish.bite"] = d("water splash with small bell ding", 0.7, 0, { ui = true }),
	["ui.fish.catch"] = d("fish out of water splash flop", 0.6, 0, { ui = true }),
	["ui.gathered"] = d("item gathered pickup pouch short", 0.45, 0, { ui = true }),
	-- Audit R01 P2: the gaps (window open and close, the player's death)
	["ui.open"] = d("wooden panel open soft", 0.24, 0, { ui = true, pitch = FLAT }),
	["ui.close"] = d("wooden panel close soft", 0.2, 0, { ui = true, pitch = FLAT }),
	["ui.death"] = d("muffled low bell toll death", 0.6, 0, { ui = true, pitch = FLAT, cooldown = 2 }),
	-- Audit R01 P2: positional sounds of fishing, gathering and the mount (own character, SfxController / UI/Sounds)
	["fish.cast"] = d("fishing line cast whoosh", 0.45, 50),
	["fish.splash"] = d("small bobber splash water plop", 0.45, 60),
	["fish.reel"] = d("fishing reel click wind", 0.45, 50, { cooldown = 0.25 }),
	["gather.mine"] = d("pickaxe hit rock stone", 0.4, 50),
	["mount.summon"] = d("whistle horse snort", 0.55, 70, { cooldown = 1 }),
	["mount.hoof.grass"] = d("horse hoof step soft grass", 0.22, 50),
	["mount.hoof.stone"] = d("horse hoof step stone clop", 0.22, 50),
}

-- Own skill keys of the sample (hints by what the skill does).
local SKILL_HINTS: { [string]: string } = {
	mightyStrike = "heavy sword strike impact",
	bladeWhirl = "sword spin whirlwind whoosh",
	earthquake = "earthquake ground slam rumble",
	cleave = "wide sword slash cleave",
	aimedShot = "powerful arrow shot release",
	arrowRain = "arrows volley rain impact",
	volley = "multiple arrows shot release",
	frostTrap = "ice freeze crack trap",
	firebolt = "fire bolt whoosh small",
	fireball = "fireball explosion impact",
	chainLightning = "electric lightning zap chain",
	frostNova = "ice nova freeze burst",
	holyStrike = "holy light strike chime",
	radiance = "holy light burst shimmer",
	circleOfLight = "holy healing circle chime",
	hammerOfHeaven = "divine hammer thunder impact",
}
for _, id in Sfx.SKILL_SAMPLE do
	defs["skill." .. id] = d(SKILL_HINTS[id] or "magic skill impact", 0.65, 90)
end

-- S114: every active skill of the Warrior and the Cleric has its own key (DESIGN-16 §6). Ids only from the S111 list
-- (Creator Store, creator Roblox, checked in Play, docs/ASSETS.md "Dźwięki (S111)"), taken again for another skill at
-- its own pitch; keys without a fitting Roblox sound stay empty (the kind's default plays) and wait for the owner's
-- choice (docs/PROGRESS.md). roll: melee 70, areas 110.
local SWORDSLASH = "rbxassetid://12222216"
local SWORDLUNGE = "rbxassetid://12222208"
local SWOOSH = "rbxassetid://12222200"
local WHOOSH_01 = "rbxassetid://15675024286"
local WHOOSH_02 = "rbxassetid://15675028888"
local WHOOSH_04 = "rbxassetid://15675012262"
local COLLIDE = "rbxassetid://12221984"
local BASS = "rbxassetid://12221944"
local UNSHEATH = "rbxassetid://12222225"
local SNAP = "rbxassetid://12222140"
local CUTE_GOODBYE = "rbxassetid://15675081158"
local TONAL_STINGER = "rbxassetid://15675043410"
local SELECT_01 = "rbxassetid://10128760939"
local SELECT_02 = "rbxassetid://10066968815"
-- S115: more files of the S111 list (docs/ASSETS.md "Dźwięki (S111)")
local WHOOSH_03 = "rbxassetid://15674975792"
local SPLAT = "rbxassetid://12222152"
local SWITCH = "rbxassetid://12222170"
local SWEEP = "rbxassetid://15675046931"
local WHISTLE_LOW = "rbxassetid://15675062723"
local PING = "rbxassetid://12221990"
local PAPER_SWIPE = "rbxassetid://15675037413"
local LOW = { 0.85, 0.9 }
local HEAVY = { 0.86, 0.94 }
local MID = { 0.92, 1.0 }

-- 2026-12-23 (P5): files of the owner's pack (Data/AudioIds) by name, `fallback` when none has an id.
local function pack(names: { string }, fallback: string): { string }
	local out = {}
	for _, name in names do
		local id = AudioIds[name]
		if id then
			table.insert(out, id)
		end
	end
	return if #out > 0 then out else { fallback }
end
local BLADE_SWING = pack({ "vs_w_blade2h_swing_1", "vs_w_blade2h_swing_2" }, SWOOSH)
local ARROW_HIT = pack({ "vs_hit_arrow_1", "vs_hit_arrow_2" }, SNAP)
local BOW_SHOT = pack({ "vs_w_bow_release_1", "vs_w_bow_release_2" }, SNAP)
local CROSSBOW_SHOT = pack({ "vs_w_crossbow_release_1", "vs_w_crossbow_release_2" }, SNAP)
local BOW_DRAW = pack({ "vs_w_bow_draw_1" }, SWITCH)
local CROSSBOW_DRAW = pack({ "vs_w_crossbow_reload_1" }, SWITCH)

type Own = {
	hint: string,
	roll: number,
	ids: { string }?,
	pitch: { number }?,
	volume: number?,
	shot: boolean?, -- the Hunter's weapon in hand (OWN its release, CAST its draw): the bow's files and a `.crossbow` key
	turns: { number }?,
}
local OWN: { [string]: Own } = {
	-- Warrior
	mightyStrike = {
		hint = "heavy sword strike impact low",
		roll = 70,
		ids = { SWORDSLASH, SWORDLUNGE },
		pitch = HEAVY,
	},
	charge = { hint = "running footsteps shoulder bash armor thud", roll = 70, ids = { COLLIDE }, pitch = LOW },
	bladeWhirl = { hint = "sword spin whirlwind three whooshes", roll = 80, ids = BLADE_SWING },
	taunt = { hint = "short roar shield bang", roll = 110, ids = { UNSHEATH }, pitch = MID },
	bloodlust = { hint = "low roar heartbeat rage", roll = 70, ids = { BASS }, pitch = { 1.08, 1.15 } },
	earthquake = { hint = "earthquake ground slam rumble rocks", roll = 110, ids = { BASS }, pitch = LOW },
	intercept = { hint = "quick steps shield clang", roll = 80, ids = { WHOOSH_02, UNSHEATH }, pitch = MID },
	lastBastion = { hint = "heavy stomp low metal bell", roll = 70, ids = { UNSHEATH }, pitch = LOW },
	duel = { hint = "blade point ring challenge shout", roll = 90, ids = { UNSHEATH }, pitch = MID }, -- Warrior tree A
	shieldWall = { hint = "shield slam stone short shout chorus", roll = 110, ids = { UNSHEATH, BASS }, pitch = LOW },
	cleave = { hint = "wide sword slash cleave tear", roll = 80, ids = { SWORDSLASH, SWOOSH }, pitch = HEAVY },
	rend = { hint = "heavy cut wet tear", roll = 70, ids = { SWORDSLASH }, pitch = LOW },
	titansWrath = { hint = "three ground thunder slams", roll = 120, ids = { BASS }, pitch = LOW },
	carnage = { hint = "roar metallic reverb rage", roll = 80, ids = { BASS, COLLIDE }, pitch = { 0.85, 0.88 } },
	battleCry = { hint = "war cry shout voice no words", roll = 110, ids = { UNSHEATH, BASS }, pitch = MID },
	warBanner = { hint = "pole planted ground cloth flap", roll = 110, ids = { COLLIDE }, pitch = HEAVY },
	crushingBlow = { hint = "heavy armor crush impact", roll = 70, ids = { BASS, COLLIDE }, pitch = LOW },
	advanceOrder = { hint = "war horn blow ground hit", roll = 120, ids = { BASS, UNSHEATH }, pitch = HEAVY },
	-- S143 (DESIGN-18 §6.2): the Warrior pools' new skills; walka-wk: ids from the S111 list at their own pitch until the
	-- owner picks better ones (docs/ASSETS.md)
	shieldSweep = { hint = "shield edge sweep whoosh thud", roll = 80, ids = { SWOOSH, UNSHEATH }, pitch = MID },
	shieldBash = { hint = "shield bash metal clang", roll = 70, ids = { COLLIDE, UNSHEATH }, pitch = MID },
	vindicate = {
		hint = "heavy righteous sword strike ring",
		roll = 80,
		ids = { SWORDSLASH, UNSHEATH },
		pitch = HEAVY,
	},
	brutalStrike = { hint = "heavy two-handed axe chop", roll = 70, ids = { SWORDLUNGE, COLLIDE }, pitch = LOW },
	sunder = { hint = "armor crack metal break", roll = 70, ids = { SWORDSLASH, COLLIDE }, pitch = LOW },
	warStomp = { hint = "heavy stomp ground thud shockwave", roll = 110, ids = { BASS }, pitch = { 0.9, 0.98 } },
	execute = { hint = "brutal finishing chop heavy", roll = 80, ids = { SWORDLUNGE, BASS }, pitch = LOW },
	-- Cleric
	holyStrike = { hint = "holy bell strike chime", roll = 80, ids = { SELECT_02 }, pitch = MID },
	heal = { hint = "warm healing chord chime", roll = 80, ids = { CUTE_GOODBYE } },
	radiance = { hint = "bright holy chord shimmer", roll = 110, ids = { TONAL_STINGER } },
	circleOfLight = { hint = "short choir healing circle", roll = 110, ids = { SELECT_01 } },
	shieldOfFaith = { hint = "glass bell shield", roll = 80, ids = { SELECT_02 }, pitch = { 1.02, 1.1 } },
	judgement = { hint = "thunder with choir holy", roll = 110, ids = { BASS }, pitch = HEAVY },
	renew = { hint = "soft water flow healing", roll = 80, ids = { CUTE_GOODBYE }, pitch = { 1.05, 1.12 } },
	sanctuary = { hint = "choir warm drone holy ground", roll = 110, ids = { SELECT_01 }, pitch = LOW },
	divineIntervention = { hint = "full choir with bell", roll = 120, ids = { TONAL_STINGER }, pitch = HEAVY },
	guardianAngel = { hint = "harp and choir angel", roll = 120, ids = { TONAL_STINGER }, pitch = { 1.05, 1.12 } },
	resurrection = { hint = "rising choir revive", roll = 110, ids = { TONAL_STINGER }, pitch = MID },
	fortuneDice = { hint = "dice rattle roll", roll = 80, ids = { SNAP }, pitch = { 1.04, 1.12 } },
	prayer = { hint = "quiet choir whisper prayer", roll = 80, ids = { SELECT_01 }, pitch = { 0.88, 0.92 } },
	wheelOfFortune = {
		hint = "spinning wheel rattle gong",
		roll = 120,
		ids = { SNAP, TONAL_STINGER },
		pitch = { 0.9, 0.95 },
	},
	purify = { hint = "hiss clean pure tone", roll = 80, ids = { SWEEP }, pitch = { 1.05, 1.12 } },
	brandOfLight = { hint = "searing hiss small bell", roll = 80, ids = { SELECT_02, SWEEP }, pitch = { 0.9, 0.95 } },
	auraOfEndurance = { hint = "low organ chord", roll = 110, ids = { SELECT_01 }, pitch = { 0.86, 0.9 } },
	hammerOfHeaven = { hint = "rising whoosh thunder impact divine", roll = 120, ids = { BASS }, pitch = LOW },
	-- S145 (DESIGN-18 §6.4): the Cleric pools' new skills; walka-wk: ids from the S111 list at their own pitch until the
	-- owner picks better ones (docs/ASSETS.md)
	lightRay = { hint = "short holy beam zap chime", roll = 80, ids = { SWEEP }, pitch = { 1.1, 1.15 } },
	blindingLight = {
		hint = "bright flash shimmer high chord",
		roll = 90,
		ids = { TONAL_STINGER },
		pitch = { 1.1, 1.15 },
	},
	miracle = { hint = "rising choir long holy swell", roll = 110, ids = { TONAL_STINGER }, pitch = { 0.88, 0.92 } },
	consecrate = {
		hint = "holy ground hum low bell pulses",
		roll = 100,
		ids = { BASS, SELECT_01 },
		pitch = { 0.9, 0.98 },
	},
	holyChains = { hint = "chains rattle with holy chime", roll = 90, ids = { SWITCH, SELECT_02 }, pitch = MID },
	holyNova = { hint = "holy burst whoosh bright chord", roll = 110, ids = { BASS, TONAL_STINGER }, pitch = MID },
	rebuke = { hint = "forceful holy push whoosh thud", roll = 90, ids = { WHOOSH_01, COLLIDE }, pitch = MID },
	-- Hunter (S115): a shot plays at the release (the hit's material comes with its damage), an area at its blow.
	-- roll: shots 80-100, areas 100-120 (S115 B5)
	aimedShot = { hint = "powerful bow release deep twang", roll = 90, shot = true, pitch = { 0.85, 0.87 } },
	doubleShot = { hint = "bow release quick twang", roll = 90, shot = true, pitch = { 1, 1.08 } },
	disengage = { hint = "jump flip whoosh soft landing", roll = 80, ids = { WHOOSH_02 }, pitch = MID },
	arrowRain = { hint = "many arrows whistle rain impact", roll = 110, ids = { WHOOSH_03, SWOOSH }, pitch = MID },
	venomArrow = { hint = "bow release with hiss poison", roll = 90, shot = true, pitch = { 1.04, 1.12 } },
	volley = { hint = "rapid series of bow releases", roll = 100, shot = true, pitch = { 1.06, 1.14 } },
	piercingArrow = { hint = "heavy bow release whoosh through", roll = 100, shot = true, pitch = { 0.85, 0.87 } },
	drawBead = { hint = "quiet click bow string tension", roll = 70, ids = { SWITCH }, pitch = { 0.9, 0.98 } },
	stormArrow = { hint = "thunder crack lightning arrow", roll = 110, ids = { BASS }, pitch = { 0.95, 1.05 } },
	heartseeker = { hint = "mighty bow release deep twang", roll = 100, shot = true, pitch = { 0.85, 0.87 } },
	frostTrap = { hint = "trap click ice crackle", roll = 80, ids = { SWITCH }, pitch = { 0.86, 0.94 } },
	venomSnare = { hint = "thrown net splat on ground", roll = 80, ids = { SPLAT }, pitch = MID },
	camouflage = { hint = "leaves rustle cloak", roll = 60, ids = { PAPER_SWIPE }, pitch = { 0.85, 0.88 } },
	snarefield = { hint = "metal snares rattle clicks", roll = 90, ids = { SWITCH }, pitch = { 1.05, 1.15 } },
	falcon = { hint = "falcon screech bird call", roll = 110, ids = { WHISTLE_LOW }, pitch = { 1, 1.08 } },
	huntersMark = { hint = "short hunter whistle", roll = 90, ids = { WHISTLE_LOW }, pitch = { 1.13, 1.15 } },
	drive = { hint = "hunting horn and arrows whistle", roll = 120, ids = { WHOOSH_01, SWOOSH }, pitch = HEAVY },
	-- Hunter A (seeds of P0): the direction skills
	huntersSnare = { hint = "thrown snare rope snaps tight", roll = 80, ids = { SWITCH }, pitch = { 0.95, 1.02 } },
	falconDive = { hint = "falcon dive screech wing rush", roll = 100, ids = { WHISTLE_LOW }, pitch = { 1.08, 1.14 } },
	-- S144 (DESIGN-18 §6.3): the Hunter pools' new skills; W30: ids from the S111 list at their own pitch (the owner may
	-- swap them, docs/ASSETS.md)
	heavyBolt = { hint = "heavy crossbow thunk bolt release", roll = 90, shot = true, pitch = { 0.85, 0.87 } },
	pinningShot = { hint = "bow release arrow thud into ground", roll = 90, shot = true, pitch = { 0.95, 1 } },
	windstep = { hint = "quick wind gust whoosh light steps", roll = 70, ids = { WHOOSH_02 }, pitch = { 1.05, 1.12 } },
	netShot = { hint = "crossbow thunk net whoosh rope slap", roll = 100, shot = true, pitch = HEAVY },
	deadlyBolt = { hint = "deadly crossbow release hiss impact", roll = 100, shot = true, pitch = { 0.88, 0.92 } },
	-- Mage (S115): the element is heard in the hit (hit.<material>); spells by their shape
	firebolt = { hint = "magic bolt fsst short", roll = 90, ids = { SWEEP }, pitch = { 1.02, 1.1 } },
	fireball = { hint = "fireball explosion impact", roll = 120, ids = { BASS }, pitch = HEAVY },
	elementalBurst = { hint = "small magic burst pop", roll = 100, ids = { BASS }, pitch = { 1.05, 1.12 } }, -- drzewka 2.0
	iceShard = { hint = "glass whoosh ice crack", roll = 90, ids = { SNAP }, pitch = { 1.13, 1.15 } },
	chainLightning = { hint = "electric zap chain crackle", roll = 100, ids = { PING, SNAP }, pitch = { 0.85, 0.9 } },
	blink = { hint = "teleport fump magic", roll = 80, ids = { WHOOSH_04 }, pitch = { 1.1, 1.15 } },
	frostNova = { hint = "ice freeze crackle burst", roll = 110, ids = { SNAP }, pitch = { 0.85, 0.88 } },
	meteor = { hint = "meteor impact huge explosion", roll = 120, ids = { BASS }, pitch = { 0.85, 0.87 } },
	firewall = { hint = "rising thunder rumble storm", roll = 120, ids = { BASS }, pitch = { 0.85, 0.87 } },
	evocation = { hint = "arcane hum rising energy", roll = 80, ids = { SELECT_01 }, pitch = { 0.85, 0.87 } },
	meteorStorm = { hint = "meteor shower impacts", roll = 120, ids = { BASS }, pitch = { 0.85, 0.9 } },
	elementalVortex = {
		hint = "magic wind vortex whoosh",
		roll = 100,
		ids = { SWOOSH, WHOOSH_01 },
		pitch = { 0.9, 0.98 },
	},
	cataclysm = { hint = "massive magic explosion rumble", roll = 120, ids = { BASS }, pitch = { 0.85, 0.87 } },
	manaShield = { hint = "glass hum magic shield", roll = 80, ids = { SELECT_02 }, pitch = { 0.85, 0.9 } },
	-- drzewka 2.0 Mag (Runist): ids from the S111 list at their own pitch
	weaveRune = { hint = "rune circle etched glow hum", roll = 90, ids = { SELECT_01 }, pitch = { 1.1, 1.15 } },
	wovenShields = { hint = "several magic shields forming", roll = 80, ids = { SELECT_02 }, pitch = { 0.95, 1 } },
	sealCage = { hint = "magic cage slam chains", roll = 110, ids = { COLLIDE }, pitch = { 1.05, 1.1 } },
	arcaneDischarge = { hint = "arcane discharge blast", roll = 110, ids = { BASS }, pitch = { 0.94, 1.02 } },
	arcaneTorrent = { hint = "arcane beam start hum", roll = 100, ids = { SWEEP }, pitch = { 0.85, 0.87 } },
	counterspell = { hint = "sharp magic snap dispel", roll = 90, ids = { SNAP }, pitch = { 1.08, 1.14 } }, -- drzewka 2.0
	-- S140 (DESIGN-18 §6.1): the fire pool's new skills; W30: ids from the S111 list at their own pitch
	-- (the owner may swap them, docs/ASSETS.md). Phoenix Heart plays at its save (VfxController).
	flameWave = { hint = "fire whoosh wave roar burst", roll = 100, ids = { WHOOSH_03 }, pitch = LOW },
	emberShield = { hint = "fire crackle shield ignite hum", roll = 80, ids = { WHOOSH_04 }, pitch = { 0.9, 0.98 } },
	pyroblast = { hint = "big fireball launch roar", roll = 120, ids = { BASS }, pitch = { 0.9, 0.95 } },
	combustion = { hint = "fire explosion burst pop", roll = 110, ids = { BASS }, pitch = { 1, 1.08 } },
	immolate = { hint = "intense fire burn sizzle impact", roll = 100, ids = { SWEEP }, pitch = LOW },
	phoenixHeart = { hint = "phoenix cry fire burst rising", roll = 120 },
	-- S141 (DESIGN-18 §6.1): the ice pool's new skills; W30: ids from the S111 list at their own pitch (the owner may
	-- swap them, docs/ASSETS.md)
	hailstorm = { hint = "hail ice pellets falling clatter", roll = 100, ids = { SNAP }, pitch = { 1.05, 1.15 } },
	iceBarrier = { hint = "ice crystal shield forming crackle", roll = 80, ids = { SELECT_02 }, pitch = { 1, 1.08 } },
	glacialSpike = { hint = "ice spear launch crack", roll = 120, ids = { SNAP }, pitch = { 0.9, 0.95 } },
	frozenOrb = { hint = "frost orb whoosh hum", roll = 100, ids = { WHOOSH_04 }, pitch = { 1, 1.08 } },
	deepFreeze = { hint = "deep ice freeze crackle", roll = 110, ids = { SNAP }, pitch = { 0.88, 0.92 } },
	shatter = { hint = "ice shatter glass break", roll = 110, ids = { SNAP, COLLIDE }, pitch = { 1.1, 1.15 } },
	blizzard = { hint = "blizzard howling wind storm", roll = 120, ids = { WHOOSH_03 }, pitch = { 0.85, 0.88 } },
	-- S142 (DESIGN-18 §6.1): the lightning pool's new skills; W30: ids from the S111 list at their own pitch (the owner
	-- may swap them, docs/ASSETS.md)
	lightningBolt = { hint = "electric zap bolt crack short", roll = 100, ids = { PING }, pitch = { 1, 1.08 } },
	staticShock = { hint = "static electric shock buzz", roll = 100, ids = { PING }, pitch = { 1.1, 1.15 } },
	stormArmor = { hint = "electric crackle shield hum", roll = 80, ids = { SELECT_02 }, pitch = { 0.9, 0.95 } },
	thunderStrike = { hint = "thunder strike lightning boom", roll = 120, ids = { BASS }, pitch = { 0.95, 1.02 } },
	ballLightning = { hint = "ball lightning electric hum crackle", roll = 100, ids = { PING }, pitch = { 0.85, 0.88 } },
	lightningLance = { hint = "lightning spear zap crack", roll = 110, ids = { SNAP, PING }, pitch = { 0.9, 0.98 } },
	tempest = { hint = "thunderstorm many lightning strikes", roll = 120, ids = { BASS }, pitch = { 0.88, 0.92 } },
}
-- S114: the wind-up at the cast event (skills with a long wind-up), the Guardian Angel's save.
local CAST: { [string]: Own } = {
	earthquake = { hint = "jump whoosh heavy", roll = 90, ids = { SWOOSH }, pitch = LOW },
	titansWrath = { hint = "jump whoosh heavy", roll = 90, ids = { SWOOSH }, pitch = LOW },
	judgement = { hint = "jump whoosh holy rising", roll = 90, ids = { WHOOSH_04 }, pitch = MID },
	hammerOfHeaven = { hint = "rising whoosh from the sky", roll = 110, ids = { WHOOSH_04 }, pitch = LOW },
	guardianAngel = { hint = "angel rising choir short", roll = 110 },
	-- S115: the draw of a long shot (2026-12-23: the bow's creak or the crossbow's crank) and the call of a big spell
	aimedShot = { hint = "bow string draw creak long", roll = 70, shot = true, pitch = { 0.92, 0.96 } },
	stormArrow = { hint = "distant thunder rumble", roll = 100, ids = { BASS }, pitch = { 0.85, 0.87 } },
	heartseeker = { hint = "bow string draw creak long tense", roll = 70, shot = true, pitch = { 0.86, 0.9 } },
	fireball = { hint = "rising fire hiss", roll = 90, ids = { WHOOSH_04 }, pitch = { 0.85, 0.87 } },
	meteor = { hint = "deep summoning rumble rising", roll = 110, ids = { WHOOSH_04 }, pitch = { 0.85, 0.87 } },
	meteorStorm = { hint = "deep summoning rumble rising", roll = 110, ids = { WHOOSH_04 }, pitch = { 0.85, 0.87 } },
	cataclysm = { hint = "deep earth rumble summoning", roll = 120, ids = { WHOOSH_04 }, pitch = { 0.85, 0.87 } },
	pyroblast = { hint = "rising fire roar focus", roll = 100, ids = { WHOOSH_04 }, pitch = { 0.85, 0.87 } }, -- S140: the focus (castTime)
	glacialSpike = { hint = "rising frost hum focus", roll = 100, ids = { WHOOSH_04 }, pitch = { 1, 1.05 } }, -- S141: the focus (castTime)
}
-- S115: phase sounds: a trap springing (.trigger), a later wave or a storm's strike (.wave), the falcon's strike.
local PHASE: { [string]: Own } = {
	["frostTrap.trigger"] = { hint = "trap snap ice shatter", roll = 90, ids = { SNAP }, pitch = { 1.1, 1.15 } },
	["venomSnare.trigger"] = { hint = "trap snap poison hiss", roll = 90, ids = { SWITCH }, pitch = { 0.85, 0.88 } },
	["snarefield.trigger"] = { hint = "trap snap metal jaws", roll = 90, ids = { SWITCH }, pitch = { 0.86, 0.94 } },
	["falcon.strike"] = { hint = "bird dive whoosh talons", roll = 90, ids = { SWOOSH }, pitch = { 1.1, 1.15 } },
	["firewall.wave"] = {
		hint = "lightning bolt crack",
		roll = 110,
		ids = { SNAP },
		pitch = { 0.85, 0.87 },
		volume = 0.5,
	},
	["meteorStorm.wave"] = {
		hint = "small meteor impact",
		roll = 110,
		ids = { BASS },
		pitch = { 1, 1.1 },
		volume = 0.45,
	},
	["cataclysm.wave"] = {
		hint = "explosion rumble wave",
		roll = 120,
		ids = { BASS },
		pitch = { 0.85, 0.88 },
		volume = 0.5,
	},
	["huntersSnare.trigger"] = { hint = "rope snare snaps tight", roll = 90, ids = { SNAP }, pitch = { 0.9, 0.96 } },
}
-- 2026-12-23 (P5): the later waves that were silent: an existing file, quiet, two pitches in turn.
local WAVES: { [string]: Own } = {
	bladeWhirl = { hint = "sword spin whoosh", roll = 70, ids = BLADE_SWING, turns = { 0.95, 1.05 } },
	titansWrath = { hint = "ground thunder slam", roll = 110, ids = { BASS }, turns = { 0.85, 0.92 } },
	consecrate = { hint = "holy ground pulse", roll = 90, ids = { SELECT_01 }, turns = { 0.86, 0.94 } },
	arrowRain = { hint = "arrows sticking in the ground", roll = 100, ids = ARROW_HIT, turns = { 0.95, 1.05 } },
	elementalVortex = { hint = "wind vortex whoosh", roll = 90, ids = { SWOOSH }, turns = { 0.88, 0.98 } },
	frozenOrb = { hint = "frost orb pulse", roll = 90, ids = { WHOOSH_04 }, turns = { 1.02, 1.12 } },
	hailstorm = { hint = "hail clatter", roll = 90, ids = { SNAP }, turns = { 1.05, 1.15 } },
	blizzard = { hint = "blizzard gust", roll = 110, ids = { WHOOSH_03 }, turns = { 0.85, 0.93 } },
	ballLightning = { hint = "electric crackle", roll = 90, ids = { SNAP }, turns = { 0.92, 1.02 } },
	tempest = { hint = "lightning bolt crack", roll = 110, ids = { SNAP }, turns = { 0.86, 0.94 } },
}
for id, own in WAVES do
	local turns = own.turns or FLAT
	PHASE[id .. ".wave"] = own
	own.volume = 0.35
	own.pitch = { turns[1], turns[2] }
end
for id, own in OWN do
	local volume = own.volume or 0.65
	local ids = if own.shot then BOW_SHOT else own.ids
	defs["skill." .. id] = d(own.hint, volume, own.roll, { ids = ids, pitch = own.pitch })
	if own.shot then
		defs[`skill.{id}.crossbow`] = d(own.hint, volume, own.roll, { ids = CROSSBOW_SHOT, pitch = own.pitch })
	end
end
for id, own in CAST do
	local volume = own.volume or 0.55
	local ids = if own.shot then BOW_DRAW else own.ids
	defs[`skill.{id}.cast`] = d(own.hint, volume, own.roll, { ids = ids, pitch = own.pitch })
	if own.shot then
		defs[`skill.{id}.cast.crossbow`] = d(own.hint, volume, own.roll, { ids = CROSSBOW_DRAW, pitch = own.pitch })
	end
end
defs["skill.guardianAngel.save"] = d("angel save harp choir burst", 0.7, 120)
for key, own in PHASE do
	defs[`skill.{key}`] =
		d(own.hint, own.volume or 0.55, own.roll, { ids = own.ids, pitch = own.pitch, turns = own.turns })
end
-- 2026-12-23 (P5): the tail of our own heavy blows by style (Data/SkillJuice.styleOf; how many: WEIGHTS `tail`): one
-- low, quiet voice after the blow that gives way to every other sound. Not vs_hit_armor for steel: the smith's
-- interface sounds borrow it (tests/sfx.spec: rewards are not heard in combat).
local FROST = pack({ "vs_hit_bone_1" }, SNAP)
local TAILS: { [string]: { string } } = {
	steel = pack({ "vs_block_1", "vs_block_2" }, UNSHEATH),
	holy = { TONAL_STINGER },
	heal = { TONAL_STINGER },
	hunt = { WHOOSH_03 },
	venom = { WHOOSH_03 },
	fire = { BASS },
	lightning = { BASS },
	ice = FROST,
	arcane = pack({ "vs_hit_magic_1" }, BASS),
}
for style, ids in TAILS do
	defs[`skill.tail.{style}`] = d("low quiet tail of a heavy blow", 0.25, 90, {
		ids = ids,
		pitch = { 0.85, 0.87 },
		low = true,
	})
end

-- Owner 2026-11-10 (skill juice, Data/SkillJuice): every active skill of the four classes has a cast voice
-- skill.<id>.voice (played by VfxController when Logic/SkillJuice.voiced says so: no wind-up of its own, the blow not at
-- once) and every spell style a projectile's blow skill.impact.<style>. Only files of the S111 list above: the skills of
-- a style take its ids in turn and move one pitch step (VOICE_STEPS) after each round, so no two skills of a class
-- share a voice.
local VOICE_IDS: { [string]: string } = {
	UNSHEATH = UNSHEATH,
	SWOOSH = SWOOSH,
	WHOOSH_01 = WHOOSH_01,
	WHOOSH_02 = WHOOSH_02,
	WHOOSH_04 = WHOOSH_04,
	SELECT_01 = SELECT_01,
	SELECT_02 = SELECT_02,
	SWEEP = SWEEP,
	CUTE_GOODBYE = CUTE_GOODBYE,
	SWITCH = SWITCH,
	PAPER_SWIPE = PAPER_SWIPE,
	SPLAT = SPLAT,
	SNAP = SNAP,
	PING = PING,
	BASS = BASS,
}
Sfx.VOICE_IDS = VOICE_IDS
local VOICE_STEPS = { 0, 0.05, -0.05, 0.1, -0.1, 0.025, -0.025, 0.075, -0.075 }
local VOICE_BAND = 0.02 -- +- around a skill's own pitch
local function voiceDef(voice: SkillJuice.Voice, n: number, roll: number): Def
	local count = #voice.ids
	local id = VOICE_IDS[voice.ids[(n - 1) % count + 1]]
	local step = VOICE_STEPS[(math.floor((n - 1) / count) % #VOICE_STEPS) + 1]
	local function round(x: number): number
		return math.floor(x * 1000 + 0.5) / 1000
	end
	local mid = voice.pitch + step
	return d(
		voice.hint,
		voice.volume,
		roll,
		{ ids = { id }, pitch = { round(mid - VOICE_BAND), round(mid + VOICE_BAND) } }
	)
end
for _, class in { "Warrior", "Cleric", "Hunter", "Mage" } do
	local seen: { [string]: number } = {}
	for _, skill in Skills.byClass[class] :: { Skills.SkillDef } do
		if skill.type ~= "passive" then
			local style = SkillJuice.styleOf(skill.class, skill.type, skill.element)
			local n = (seen[style] or 0) + 1
			seen[style] = n
			defs[`skill.{skill.id}.voice`] = voiceDef(SkillJuice.VOICES[style], n, 70)
		end
	end
end
for style, voice in SkillJuice.IMPACT_VOICES do
	defs[`skill.impact.{style}`] = voiceDef(voice, 1, 90)
end

-- Monsters: one set per family (DESIGN-16 §3); the attack plays at the attacker, the rest at the monster.
local MOB_HINTS: { [string]: { attack: string, hurt: string, death: string, aggro: string } } = {
	animal = {
		attack = "wolf growl bite attack",
		hurt = "animal yelp hurt short",
		death = "animal death whimper",
		aggro = "wolf growl snarl",
	},
	humanoid = {
		attack = "male grunt attack effort",
		hurt = "male grunt pain short",
		death = "male death groan short",
		aggro = "battle cry shout short",
	},
	undead = {
		attack = "zombie growl attack",
		hurt = "skeleton bones rattle hurt",
		death = "skeleton bones break collapse",
		aggro = "ghost moan undead",
	},
	beast = {
		attack = "monster roar attack short",
		hurt = "creature hurt screech",
		death = "monster death roar",
		aggro = "creature snarl growl",
	},
	elemental = {
		attack = "rock golem stomp attack",
		hurt = "stone crack impact rumble",
		death = "rock crumble collapse",
		aggro = "magic rumble hum low",
	},
	dragon = {
		attack = "dragon roar attack bite",
		hurt = "dragon hurt growl",
		death = "dragon death roar",
		aggro = "dragon growl low",
	},
}
for _, family in Families.ids do
	local hints = MOB_HINTS[family]
	defs[`mob.{family}.attack`] = d(hints.attack, 0.5, 80)
	defs[`mob.{family}.hurt`] = d(hints.hurt, 0.45, 80, { cooldown = 0.35 })
	defs[`mob.{family}.death`] = d(hints.death, 0.6, 80)
	defs[`mob.{family}.aggro`] = d(hints.aggro, 0.5, 80, { cooldown = 4 })
end

-- Bosses: a roar at the first aggro and at every new phase, a gong for the phase, the attack after a telegraph.
local BOSS_HINTS: { [string]: { roar: string, attack: string, death: string, phase: string } } = {
	grimrok = {
		roar = "goblin warchief roar angry",
		attack = "heavy club smash impact",
		death = "goblin death scream",
		phase = "war drum boom impact",
	},
	morvane = {
		roar = "ghost queen scream eerie",
		attack = "dark magic spell cast",
		death = "ghost death wail fading",
		phase = "deep bell toll dark",
	},
	azgor = {
		roar = "fire demon roar huge",
		attack = "fire explosion impact heavy",
		death = "fire monster death roar",
		phase = "fire burst whoosh boom",
	},
	vaelgrath = {
		roar = "dragon roar huge",
		attack = "dragon breath ice blast",
		death = "dragon death roar long",
		phase = "deep gong boom impact",
	},
	-- S149: the world boss
	hrimvald = {
		roar = "giant roar deep huge",
		attack = "heavy stone impact ice crack",
		death = "giant death groan fall",
		phase = "deep war horn boom",
	},
}
for _, boss in Bosses.all do -- S149: the world boss too
	local hints = BOSS_HINTS[boss.id] or BOSS_HINTS.vaelgrath
	defs[`boss.{boss.id}.roar`] = d(hints.roar, 0.8, 200, { cooldown = 3, pitch = BOSS_PITCH })
	defs[`boss.{boss.id}.attack`] = d(hints.attack, 0.8, 200, { pitch = BOSS_PITCH })
	defs[`boss.{boss.id}.death`] = d(hints.death, 0.8, 200, { pitch = BOSS_PITCH })
	defs[`boss.{boss.id}.phase`] = d(hints.phase, 0.8, 200, { pitch = BOSS_PITCH })
end
-- Audit lochy 2026-12-15 (Azgor P5): the boss's meteor and fireballs sound lower and heavier than the Mage's spells of
-- the same name, so the ear tells the boss's blow from an ally's (Data/BossMotions patterns az_meteor, az_fireballs).
local BOSS_TAKES: { { string } } = {
	{ "boss.azgor.meteor", "skill.meteor", "skill.meteor.cast" },
	{ "boss.azgor.fireballs", "skill.pyroblast", "skill.fireball.cast" },
}
for _, take in BOSS_TAKES do
	for i = 2, 3 do
		local base = defs[take[i]]
		if base then
			local copy = table.clone(base)
			copy.ids = table.clone(base.ids)
			copy.pitch = { 0.7, 0.78 }
			defs[if i == 2 then take[1] else `{take[1]}.cast`] = copy
		end
	end
end
-- lochy-R01 (Grimrok P4): his own war cry (the leap, the splitter's windup) and the bombs' burst; the shared boss roar /
-- attack until the owner's uploads (UPLOADS below)
defs["boss.grimrok.cry"] = d("goblin war cry short shout", 0.8, 200, { cooldown = 1, pitch = BOSS_PITCH })
defs["boss.grimrok.bomb"] = d("small bomb fuse hiss and pop", 0.7, 160, { pitch = BOSS_PITCH })

-- Owner 2026-12-08: the weapon groups' keys (WEAPON_GROUP). Ids only from the owner's uploads (WEAPON_UPLOADS);
-- a key without one stays silent and the motion's key plays instead.
type WeaponHints = { start: string?, swing: string?, release: string?, hit: string }
local WEAPON_HINTS: { [string]: WeaponHints } = {
	blade = { swing = "sword swing whoosh blade ring", hit = "sword slice flesh cut" },
	blade2h = { swing = "greatsword heavy swing whoosh", hit = "heavy sword slice cut" },
	axe = { swing = "axe heavy swing whoosh", hit = "axe chop impact" },
	blunt = { swing = "mace heavy swing low whoosh", hit = "mace blunt impact thud" },
	holy = { swing = "mace swing low whoosh", hit = "holy bell chime on impact" },
	spear = { swing = "spear thrust whoosh", hit = "spear pierce stab" },
	bow = {
		start = "bow string draw creak",
		release = "bow string twang arrow release",
		hit = "arrow thunk into target",
	},
	crossbow = {
		start = "crossbow crank click reload",
		release = "crossbow release click thunk bolt",
		hit = "crossbow bolt heavy thunk impact",
	},
	wand = { release = "wand magic zap cast short", hit = "magic bolt impact soft" },
	staff = { release = "staff magic cast deep whoosh", hit = "magic bolt impact soft" },
}
-- volume, pitch of each slot (hits are a layer over the material, a crossbow's crank is quiet)
local WEAPON_MIX: { [string]: { volume: number, roll: number } } = {
	start = { volume = 0.3, roll = 50 },
	swing = { volume = 0.5, roll = 60 },
	release = { volume = 0.55, roll = 70 },
	hit = { volume = 0.45, roll = 70 },
}
local WEAPON_PITCH: { [string]: { number } } = {
	["axe.hit"] = { 0.86, 0.92 },
	["blade2h.hit"] = { 0.9, 0.96 },
	["spear.hit"] = { 1.05, 1.12 },
	["holy.swing"] = { 1.04, 1.1 },
}
for group, hints in WEAPON_HINTS do
	for _, slot in Sfx.WEAPON_SLOTS do
		local hint = (hints :: any)[slot]
		if hint then
			local mix = WEAPON_MIX[slot]
			defs[`weapon.{group}.{slot}`] =
				d(hint, mix.volume, mix.roll, { pitch = WEAPON_PITCH[`{group}.{slot}`] or { 0.95, 1.05 } })
		end
	end
end

-- Owner 2026-12-08: the owner's own uploads (Data/AudioIds; files and licences docs/DZWIEKI.md) of each key. A key
-- whose uploads have ids plays only them (the Creator Store ids above were stand-ins shared by many keys); without
-- any it keeps its ids. Names are the files in Downloads\do_wgrania without the extension.
local function series(base: string, n: number): { string }
	local out = {}
	for i = 1, n do
		table.insert(out, `{base}_{i}`)
	end
	return out
end
local UPLOADS: { [string]: { string } } = {
	["swing.light"] = series("vs_w_blade_swing", 3),
	["swing.heavy"] = series("vs_w_blade2h_swing", 2),
	["swing.blunt"] = series("vs_w_blunt_swing", 2),
	["swing.thrust"] = series("vs_w_spear_thrust", 2),
	["swing.unarmed"] = { "vs_miss_1" },
	["bow.draw"] = { "vs_w_bow_draw_1" },
	["bow.release"] = series("vs_w_bow_release", 2),
	["crossbow.release"] = series("vs_w_crossbow_release", 2),
	["wand.cast"] = series("vs_w_wand_cast", 2),
	["hit.flesh"] = series("vs_hit_flesh", 2),
	["hit.armor"] = series("vs_hit_armor", 2),
	["hit.wood"] = { "vs_hit_wood_1" },
	["hit.stone"] = series("vs_hit_stone", 2),
	["gather.ore"] = series("vs_hit_stone", 2),
	["hit.bone"] = { "vs_hit_bone_1" },
	["hit.slime"] = { "vs_hit_slime_1" },
	["hit.crit"] = { "vs_hit_crit_1" },
	["block"] = series("vs_block", 2),
	["miss"] = { "vs_miss_1" },
	["ui.quest"] = { "vs_ui_quest_done_1" },
	["ui.quest.accept"] = { "vs_ui_quest_accept_1" },
	["ui.success"] = { "vs_ui_success_1" },
	["ui.reward"] = { "vs_ui_reward_1" },
	["ui.levelup"] = { "vs_ui_levelup_1" },
	["ui.worldboss.spawn"] = { "vs_ui_worldboss_spawn_1" },
	["ui.worldboss.victory"] = { "vs_ui_worldboss_victory_1" },
	["ui.achievement"] = { "vs_ui_achievement_1" },
	-- audit lochy R01 (P7): the boss signals (to upload: docs/DZWIEKI.md "Sygnały bossów")
	["ui.boss.danger"] = { "vs_boss_signal_run_1" },
	["boss.mechanic.split"] = { "vs_boss_signal_together_1" },
	["boss.mechanic.mark"] = { "vs_boss_signal_mark_1" },
	["boss.mechanic.channel"] = { "vs_boss_signal_channel_1" },
	-- Audit R01 (2026-12-15), wave 1: files the owner uploads next (docs/DZWIEKI.md "Fala 1"); until then FALLBACK
	["ui.loot.rare"] = { "vs_ui_loot_rare_1" },
	["ui.loot.legendary"] = { "vs_ui_loot_legendary_1" },
	["ui.craft"] = { "vs_ui_craft_1" },
	["ui.craft.tick"] = { "vs_ui_craft_tick_1" },
	["ui.potion"] = { "vs_ui_potion_1" },
	["ui.invite"] = { "vs_ui_invite_1" },
	["ui.boss.announce"] = { "vs_ui_boss_announce_1" },
	["ui.fish.bite"] = { "vs_ui_fish_bite_1" },
	["ui.fish.catch"] = { "vs_ui_fish_catch_1" },
	["ui.gathered"] = { "vs_ui_gathered_1" },
	["ui.open"] = { "vs_ui_open_1" },
	["ui.close"] = { "vs_ui_close_1" },
	["ui.death"] = { "vs_ui_death_1" },
	["fish.cast"] = { "vs_fish_cast_1" },
	["fish.splash"] = { "vs_fish_splash_1" },
	["fish.reel"] = { "vs_fish_reel_1" },
	["gather.mine"] = series("vs_gather_mine", 2),
	["gather.herb"] = { "vs_gather_herb_1" },
	["mount.summon"] = { "vs_mount_summon_1" },
	["mount.hoof.grass"] = { "vs_mount_hoof_grass_1" },
	["mount.hoof.stone"] = { "vs_mount_hoof_stone_1" },
}
Sfx.WEAPON_UPLOADS = table.freeze({
	["weapon.blade.swing"] = series("vs_w_blade_swing", 3),
	["weapon.blade.hit"] = series("vs_hit_blade", 2),
	["weapon.blade2h.swing"] = series("vs_w_blade2h_swing", 2),
	["weapon.blade2h.hit"] = series("vs_hit_blade", 2),
	["weapon.axe.swing"] = series("vs_w_axe_swing", 2),
	["weapon.axe.hit"] = series("vs_hit_blade", 2),
	["weapon.blunt.swing"] = series("vs_w_blunt_swing", 2),
	["weapon.blunt.hit"] = series("vs_hit_blunt", 2),
	["weapon.holy.swing"] = series("vs_w_blunt_swing", 2),
	["weapon.holy.hit"] = { "vs_w_holy_cast_1" },
	["weapon.spear.swing"] = series("vs_w_spear_thrust", 2),
	["weapon.spear.hit"] = series("vs_hit_blade", 2),
	["weapon.bow.start"] = { "vs_w_bow_draw_1" },
	["weapon.bow.release"] = series("vs_w_bow_release", 2),
	["weapon.bow.hit"] = series("vs_hit_arrow", 2),
	["weapon.crossbow.start"] = { "vs_w_crossbow_reload_1" },
	["weapon.crossbow.release"] = series("vs_w_crossbow_release", 2),
	["weapon.crossbow.hit"] = { "vs_hit_bolt_1" },
	["weapon.wand.release"] = series("vs_w_wand_cast", 2),
	["weapon.wand.hit"] = { "vs_hit_magic_1" },
	["weapon.staff.release"] = series("vs_w_staff_cast", 2),
	["weapon.staff.hit"] = { "vs_hit_magic_1" },
} :: { [string]: { string } })
for key, names in Sfx.WEAPON_UPLOADS do
	UPLOADS[key] = names
end
for _, family in Families.ids do
	for _, slot in { "attack", "hurt", "death", "aggro" } do
		UPLOADS[`mob.{family}.{slot}`] = { `vs_mob_{family}_{slot}_1` }
	end
end
-- Audit lochy 2026-12-15: a boss's own sounds (docs/DZWIEKI.md "Do wgrania"); a slot whose own file has no id yet plays
-- the shared set (Sfx.UPLOAD_FALLBACK).
Sfx.BOSS_OWN = table.freeze({
	azgor = table.freeze({
		roar = { "vs_boss_azgor_roar_1" },
		attack = { "vs_boss_azgor_attack_1" },
		death = { "vs_boss_azgor_death_1" },
		phase = { "vs_boss_azgor_phase_1" },
	}),
	vaelgrath = table.freeze({
		roar = { "vs_boss_vaelgrath_roar_1" },
		attack = { "vs_boss_vaelgrath_breath_1" },
		death = { "vs_boss_vaelgrath_fall_1" },
		phase = { "vs_boss_vaelgrath_phase_1" },
	}),
	-- lochy-R01 (Grimrok P4, Morvane P6)
	grimrok = table.freeze({
		roar = series("vs_boss_grimrok_roar", 2),
		attack = { "vs_boss_grimrok_attack_1" },
		death = { "vs_boss_grimrok_death_1" },
		phase = { "vs_boss_grimrok_phase_1" },
	}),
	morvane = table.freeze({
		roar = series("vs_boss_morvane_roar", 2),
		attack = { "vs_boss_morvane_attack_1" },
		death = { "vs_boss_morvane_death_1" },
		phase = { "vs_boss_morvane_phase_1" },
	}),
} :: { [string]: { [string]: { string } } })
local FALLBACK: { [string]: { string } } = {}
for _, boss in Bosses.all do -- one shared set for every boss without its own
	local shared: { [string]: { string } } = {
		roar = series("vs_boss_roar", 2),
		attack = { "vs_boss_attack_1" },
		death = { "vs_boss_death_1" },
		phase = { "vs_boss_phase_1" },
	}
	local own = Sfx.BOSS_OWN[boss.id]
	for slot, names in shared do
		local key = `boss.{boss.id}.{slot}`
		if own and own[slot] then
			UPLOADS[key] = own[slot]
			FALLBACK[key] = names
		else
			UPLOADS[key] = names
		end
	end
end
-- lochy-R01 (Grimrok P4): his war cry and bombs, the shared roar / attack until uploaded
UPLOADS["boss.grimrok.cry"] = series("vs_boss_grimrok_cry", 2)
FALLBACK["boss.grimrok.cry"] = series("vs_boss_roar", 2)
UPLOADS["boss.grimrok.bomb"] = series("vs_boss_grimrok_bomb", 2)
FALLBACK["boss.grimrok.bomb"] = { "vs_boss_attack_1" }
Sfx.UPLOADS = UPLOADS
Sfx.UPLOAD_FALLBACK = FALLBACK

-- The ids of `names` that are in `ids` (Data/AudioIds), in order.
function Sfx.uploadedIds(names: { string }, ids: { [string]: string }): { string }
	local out = {}
	for _, name in names do
		local id = ids[name]
		if id then
			table.insert(out, id)
		end
	end
	return out
end

-- Applies the uploads of `ids` to `table_` (keys with at least one uploaded id: those ids, and a world sound's pitch
-- back to a narrow band round 1, since the files are made at their pitch; interface keys keep theirs).
function Sfx.applyUploads(table_: { [string]: Def }, ids: { [string]: string })
	for key, names in UPLOADS do
		local def = table_[key]
		local found = Sfx.uploadedIds(names, ids)
		if #found == 0 and FALLBACK[key] then
			found = Sfx.uploadedIds(FALLBACK[key], ids) -- audit lochy 2026-12-15: a boss's own file not uploaded yet
		end
		if def and #found > 0 then
			def.ids = found
			if not def.ui then
				local short = string.gsub(key, "^weapon%.", "")
				def.pitch = WEAPON_PITCH[short] or { 0.95, 1.05 }
			end
		end
	end
end
Sfx.applyUploads(defs, AudioIds)

-- Audit R01 (2026-12-15): what a new key plays while it has no file of its own, so nothing goes quiet: `from` is
-- another key (its ids after the uploads) or an upload name ("vs_..."), `pitch` replaces the key's pitch while it
-- borrows (a borrowed file sounds a little different from its owner's). Never a skill's file for an interface key
-- (tests/sfx.spec: rewards and alarms are not heard in combat).
export type Fallback = { from: string, pitch: { number }? }
Sfx.FALLBACK = table.freeze({
	-- 2026-12-23 (sound check): skills that were silent at a moment the player waits for: the angel's call and save,
	-- the phoenix's return
	["skill.guardianAngel.cast"] = { from = "skill.guardianAngel", pitch = { 0.86, 0.9 } },
	["skill.guardianAngel.save"] = { from = "skill.guardianAngel", pitch = { 1.1, 1.15 } },
	["skill.phoenixHeart"] = { from = "skill.combustion", pitch = { 0.9, 0.95 } },
	["watch.horn"] = { from = "vs_ui_worldboss_spawn_1", pitch = { 1.08, 1.12 } },
	["ui.loot.rare"] = { from = "vs_ui_achievement_1", pitch = { 1.08, 1.08 } },
	["ui.loot.legendary"] = { from = "vs_ui_worldboss_victory_1" },
	["ui.boss.danger"] = { from = "vs_boss_phase_1", pitch = { 0.86, 0.86 } },
	["ui.buy"] = { from = "ui.coin" },
	["ui.reward"] = { from = "ui.coin", pitch = { 0.95, 1 } },
	["ui.craft"] = { from = "vs_hit_armor_1", pitch = { 1.1, 1.14 } },
	["ui.craft.tick"] = { from = "vs_hit_armor_2", pitch = { 1.15, 1.15 } },
	["ui.potion"] = { from = "vs_hit_slime_1", pitch = { 1.1, 1.15 } },
	["ui.invite"] = { from = "vs_ui_worldboss_spawn_1", pitch = { 1.15, 1.15 } },
	["ui.boss.announce"] = { from = "vs_ui_worldboss_spawn_1", pitch = { 0.92, 0.92 } },
	["ui.fish.bite"] = { from = "vs_w_holy_cast_1", pitch = { 1.1, 1.1 } },
	["ui.fish.catch"] = { from = "vs_hit_slime_1", pitch = { 0.9, 0.95 } },
	["ui.gathered"] = { from = "ui.loot" },
	["ui.open"] = { from = "ui.click" },
	["ui.close"] = { from = "ui.click", pitch = { 0.88, 0.88 } },
	["ui.death"] = { from = "vs_w_holy_cast_1", pitch = { 0.85, 0.85 } },
	["fish.cast"] = { from = "swing.light", pitch = { 1.05, 1.12 } },
	["fish.splash"] = { from = "vs_hit_slime_1", pitch = { 1.1, 1.15 } },
	["fish.reel"] = { from = "vs_w_crossbow_reload_1", pitch = { 1.05, 1.12 } },
	["gather.mine"] = { from = "hit.stone", pitch = { 1, 1.1 } },
	["gather.herb"] = { from = "ui.loot", pitch = { 1.05, 1.15 } },
	["mount.summon"] = { from = "skill.default.dash", pitch = { 0.9, 0.95 } },
	["mount.hoof.grass"] = { from = "hit.flesh", pitch = { 1.1, 1.15 } },
	["mount.hoof.stone"] = { from = "hit.wood", pitch = { 1.1, 1.15 } },
	["ui.slip"] = { from = "vs_w_spear_thrust_1", pitch = { 1.1, 1.15 } }, -- walka/scalenie: not the dash's (a skill's) file
} :: { [string]: Fallback })

-- Fills every key of `fallbacks` that has no ids in `table_` from its `from` (a key, followed up to 4 steps, or an
-- upload name in `ids`). Keys that have ids (their own upload or a Creator Store id) are left alone.
function Sfx.applyFallbacks(table_: { [string]: Def }, ids: { [string]: string }, fallbacks: { [string]: Fallback })
	local function source(from: string, depth: number): { string }
		if string.sub(from, 1, 3) == "vs_" then
			local id = ids[from]
			return if id then { id } else {}
		end
		local def = table_[from]
		if not def then
			return {}
		end
		if #def.ids > 0 or depth >= 4 then
			return def.ids
		end
		local next = fallbacks[from]
		return if next then source(next.from, depth + 1) else {}
	end
	for key, fallback in fallbacks do
		local def = table_[key]
		if def and #def.ids == 0 then
			local found = source(fallback.from, 0)
			if #found > 0 then
				def.ids = table.clone(found)
				if fallback.pitch then
					def.pitch = fallback.pitch
				end
			end
		end
	end
end
Sfx.applyFallbacks(defs, AudioIds, Sfx.FALLBACK)

-- Audit R01 P1: the UI/Sounds names (Sounds.play) and the key each plays (SfxController routes them; a name without
-- a sound plays UI/Sounds' placeholder). One name per kind of done action, so the ear tells what happened.
Sfx.EVENTS = table.freeze({
	click = "ui.click",
	error = "ui.error",
	open = "ui.open",
	close = "ui.close",
	success = "ui.success", -- any other done action (a look, a guild, a letter, a sign-up)
	reward = "ui.reward", -- collecting a reward that waited (login, season pass, mail, ranking, guild goal)
	coin = "ui.coin", -- S120: a purchase for Dragon Currency
	buy = "ui.buy", -- a purchase or a sale for gold or tokens (shops, the auction house, passes)
	craft = "ui.craft", -- the smith: crafting, upgrading, rerolling, dismantling, unbinding
	craftTick = "ui.craft.tick", -- the smith's tension ticks (UI/Sounds.playPitched)
	potion = "ui.potion", -- an elixir, the alchemist's potions
	invite = "ui.invite", -- an invitation (party, duel, trade, guild, friends), joining a party
	bossAnnounce = "ui.boss.announce", -- a dungeon boss defeated / awakened across the server (BossAnnounce)
	fishBite = "ui.fish.bite",
	fishCatch = "ui.fish.catch",
	gathered = "ui.gathered",
	mine = "gather.mine",
	herb = "gather.herb",
	legendary = "ui.loot.legendary", -- a mythic reveal
	fanfare = "ui.levelup", -- previewing the level-up effect (wardrobe)
	death = "ui.death",
} :: { [string]: string })

-- Audit R01 P2: server toasts (Net "Toast" key) that also play a UI/Sounds name (NotificationController).
Sfx.TOAST_EVENTS = table.freeze({
	["gather.got"] = "gathered",
} :: { [string]: string })

Sfx.defs = defs

function Sfx.get(key: string): Def?
	return defs[key]
end

-- Defined (even with empty ids).
function Sfx.has(key: string): boolean
	return defs[key] ~= nil
end

-- Defined and at least one id.
function Sfx.playable(key: string): boolean
	local def = defs[key]
	return def ~= nil and #def.ids > 0
end

-- Every key, sorted (AnimLab `sfx list`, docs).
function Sfx.keys(prefix: string?): { string }
	local out = {}
	for key in defs do
		if prefix == nil or string.sub(key, 1, #prefix) == prefix then
			table.insert(out, key)
		end
	end
	table.sort(out)
	return out
end

return Sfx
