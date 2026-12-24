--!strict
-- Effect textures (S112, DESIGN-16 §4): white-on-transparent PNGs drawn by tools/vfx/make_textures.py into art/vfx/
-- (manifest art/vfx/manifest.json) and uploaded as images. `id` is filled in by hand after the upload
-- (docs/ANIMACJE.md, "Tekstury efektów"); an empty id keeps the old look (neon parts, the default particle), so the
-- game works before and after the upload. The client tints every texture with the effect's colour (client/Vfx/Textures
-- turns these names into Enum values; nothing here touches the Roblox API).
--   kind: particle (ParticleEmitter), beam (glowing layers: rays and cutting arcs as a Beam, round circles on the
--     ground as an unlit image on a flat part, Vfx/Library), trail (Trail), decal (Decal: dark marks on the ground,
--     they do not glow)
--   grid / frames / mode: a flipbook (particles only): 2x2 = 4, 4x4 = 16, 8x8 = 64 frames; oneShot plays the whole
--     sequence over a particle's life, loop at 16-24 frames per second
--   emission: default LightEmission (0 = lit by the scene like smoke and dust, 1 = glows)
--   wrap: the texture tiles along U (beams / trails, TextureMode Wrap); otherwise Stretch

export type Kind = "particle" | "beam" | "trail" | "decal"
export type Grid = "2x2" | "4x4" | "8x8"
export type Mode = "loop" | "oneShot" | "pingPong" | "random"

export type Texture = {
	id: string, -- "rbxassetid://<digits>" or "" (not uploaded yet)
	file: string, -- file name in art/vfx/
	w: number,
	h: number,
	kind: Kind,
	grid: Grid?, -- flipbook layout (particles only)
	frames: number?, -- frames of the flipbook (4 for 2x2, 16 for 4x4, 64 for 8x8)
	mode: Mode?, -- flipbook playback
	emission: number?, -- default LightEmission (0..1)
	wrap: boolean?, -- beams / trails: the texture tiles along U
	-- 2026-12-09: while `id` is empty, the uploaded texture of this key is drawn in its place (a redrawn texture
	-- waiting for its upload; the same kind, never a stand-in itself)
	stand: string?,
	-- 2026-12-23: painted in its own colours, tinted only by the colour of its flash (CosmeticStyles `turns`)
	painted: boolean?,
}

local function t(def: Texture): Texture
	return table.freeze(def)
end

-- Uploaded 2026-10-14 through the Studio MCP (upload_image, the game owner's account VDaPii).
local list: { [string]: Texture } = {
	glow = t({
		id = "rbxassetid://126255806367956",
		file = "glow.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 1,
	}),
	spark = t({
		id = "rbxassetid://106535697977855",
		file = "spark.png",
		w = 128,
		h = 128,
		kind = "particle",
		emission = 1,
	}),
	star = t({
		id = "rbxassetid://100872117511575",
		file = "star.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 1,
	}),
	smoke = t({
		id = "rbxassetid://104846842992360",
		file = "smoke.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "4x4",
		frames = 16,
		mode = "oneShot",
		emission = 0,
	}),
	fire = t({
		id = "rbxassetid://90857957796097",
		file = "fire.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "4x4",
		frames = 16,
		mode = "loop",
		emission = 1,
	}),
	dust = t({
		id = "rbxassetid://111438083809910",
		file = "dust.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
	}),
	slashWide = t({
		id = "rbxassetid://122783745384680",
		file = "slash_wide.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	slashNarrow = t({
		id = "rbxassetid://98048537515516",
		file = "slash_narrow.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	ring = t({ id = "rbxassetid://74139774436754", file = "ring.png", w = 512, h = 512, kind = "beam", emission = 1 }),
	cracks = t({ id = "rbxassetid://112662325811211", file = "cracks.png", w = 512, h = 512, kind = "decal" }),
	-- 2026-12-09 (Studio round 13: Titan's Wrath's crossed swords turning on the ground read as "a four-armed cross
	-- with flared ends"; owner's rule the same night: no real religious symbols, so the Cleric's flared cross and the
	-- Mage's hexagram went too) the three runes are redrawn (a shield with three swords, a sun, a triangle with its
	-- circle), uploaded by the owner the same day.
	runeWarrior = t({
		id = "rbxassetid://120390824594851",
		file = "rune_warrior.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	runeHunter = t({
		id = "rbxassetid://106684683280596",
		file = "rune_hunter.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	runeMage = t({
		id = "rbxassetid://125556441972460",
		file = "rune_mage.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	runeCleric = t({
		id = "rbxassetid://110889815536437",
		file = "rune_cleric.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	magicCircle = t({
		id = "rbxassetid://73817466629269",
		file = "magic_circle.png",
		w = 1024,
		h = 1024,
		kind = "beam",
		emission = 1,
	}),
	beamLightning = t({
		id = "rbxassetid://110361403160932",
		file = "beam_lightning.png",
		w = 256,
		h = 128,
		kind = "beam",
		emission = 1,
		wrap = true,
	}),
	beamHoly = t({
		id = "rbxassetid://83590719396089",
		file = "beam_holy.png",
		w = 256,
		h = 128,
		kind = "beam",
		emission = 1,
		wrap = true,
	}),
	beamArcane = t({
		id = "rbxassetid://127916963244423",
		file = "beam_arcane.png",
		w = 256,
		h = 128,
		kind = "beam",
		emission = 1,
		wrap = true,
	}),
	beamPoison = t({
		id = "rbxassetid://107022488674502",
		file = "beam_poison.png",
		w = 256,
		h = 128,
		kind = "beam",
		emission = 1,
		wrap = true,
	}),
	trailSoft = t({
		id = "rbxassetid://114686207787488",
		file = "trail_soft.png",
		w = 256,
		h = 64,
		kind = "trail",
		emission = 1,
	}),
	trailStreak = t({
		id = "rbxassetid://72057240840617",
		file = "trail_streak.png",
		w = 256,
		h = 64,
		kind = "trail",
		emission = 1,
	}),
	iceShard = t({
		id = "rbxassetid://98123194284901",
		file = "ice_shard.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0.6,
	}),
	poisonBubble = t({
		id = "rbxassetid://99590955740039",
		file = "poison_bubble.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "4x4",
		frames = 16,
		mode = "oneShot",
		emission = 0.5,
	}),
	feather = t({
		id = "rbxassetid://116416891490358",
		file = "feather.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
	}),
	darkSpark = t({
		id = "rbxassetid://123356645047331",
		file = "dark_spark.png",
		w = 128,
		h = 128,
		kind = "particle",
		emission = 0,
	}),
	-- W05-W07 (class pass), uploaded 2026-10-20 through the Studio MCP
	slashBold = t({
		id = "rbxassetid://82973712784370",
		file = "slash_bold.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	slashBoldNarrow = t({
		id = "rbxassetid://140000604187212",
		file = "slash_bold_narrow.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	debris = t({
		id = "rbxassetid://131234273132557",
		file = "debris.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "4x4",
		frames = 16,
		mode = "random",
		emission = 0,
	}),
	dustRing = t({
		id = "rbxassetid://126691594484092",
		file = "dust_ring.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
	}),
	hitStar = t({
		id = "rbxassetid://74601522337603",
		file = "hit_star.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 1,
	}),
	rays = t({
		id = "rbxassetid://80487195939560",
		file = "rays.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 1,
	}),
	swirl = t({
		id = "rbxassetid://139318164153393",
		file = "swirl.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 1,
	}),
	leaf = t({
		id = "rbxassetid://93728815922981",
		file = "leaf.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "2x2",
		frames = 4,
		mode = "random",
		emission = 0,
	}),
	-- 2026-12-12 (owner: every cosmetic effect distinctive, Data/CosmeticStyles): single images, uploaded by the owner
	-- 2026-12-12 15:12
	snowflake = t({
		id = "rbxassetid://95299668923867",
		file = "snowflake.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 1,
	}),
	petal = t({
		id = "rbxassetid://137942979932704",
		file = "petal.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
	}),
	leafOne = t({
		id = "rbxassetid://126794756242595",
		file = "leaf_one.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "leaf",
	}),
	flame = t({
		id = "rbxassetid://117556947385890",
		file = "flame.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 1,
	}),
	laurel = t({
		id = "rbxassetid://125045884758304",
		file = "laurel.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "leaf",
	}),
	-- 2026-12-23 the shadow ribbons (Util/RibbonLook): half a ribbon, whole at U = 0 and torn to strands towards U = 1;
	-- its dark smoke, and its broken outer rim with the paler wisps. Wait for their upload, the soft band in their place
	shadowBody = t({
		id = "rbxassetid://134508664052102",
		file = "shadow_body.png",
		w = 512,
		h = 128,
		kind = "trail",
		emission = 0,
		stand = "trailSoft",
	}),
	shadowRim = t({
		id = "rbxassetid://93862415050419",
		file = "shadow_rim.png",
		w = 512,
		h = 128,
		kind = "trail",
		emission = 0,
		stand = "trailSoft",
	}),
	-- 2026-12-23 the Golden Aura's torn foil: gold, folds and glints in the picture itself; four half-turns, one a scrap,
	-- played once over a particle's life. Waiting for the upload (docs/ANIMACJE.md §8)
	foil = t({
		id = "rbxassetid://93723772008488",
		file = "foil.png",
		w = 1024,
		h = 1024,
		kind = "particle",
		grid = "8x8",
		frames = 64,
		mode = "oneShot",
		emission = 0,
		stand = "iceShard",
		painted = true,
	}),
	foilOne = t({
		id = "rbxassetid://97464349983853",
		file = "foil_one.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "iceShard",
		painted = true,
	}),
	-- 2026-12-23 the level-up scenes (Logic/LevelUpScene), drawn by tools/vfx/levelup_textures.py. Waiting for the upload
	-- (docs/ANIMACJE.md §8); an even ribbon and a curtain of light, one tile along U
	bandSoft = t({
		id = "",
		file = "band_soft.png",
		w = 128,
		h = 64,
		kind = "beam",
		emission = 0.4,
		wrap = true,
		stand = "beamHoly",
	}),
	aurora = t({
		id = "",
		file = "aurora.png",
		w = 512,
		h = 256,
		kind = "beam",
		emission = 0.5,
		wrap = true,
		stand = "beamHoly",
	}),
	runeSign = t({
		id = "",
		file = "rune_sign.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "star",
	}),
	frostStar = t({
		id = "",
		file = "frost_star.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "snowflake",
	}),
	moonCrescent = t({
		id = "",
		file = "moon_crescent.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "glow",
		painted = true,
	}),
	moonHalf = t({
		id = "",
		file = "moon_half.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "glow",
		painted = true,
	}),
	moonFull = t({
		id = "",
		file = "moon_full.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "glow",
		painted = true,
	}),
	wolfHowl = t({
		id = "",
		file = "wolf_howl.png",
		w = 512,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "glow",
		painted = true,
	}),
	fireTongue = t({
		id = "",
		file = "fire_tongue.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "flame",
	}),
	corona = t({
		id = "",
		file = "corona.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "swirl",
	}),
	flowerPetal = t({
		id = "",
		file = "flower_petal.png",
		w = 256,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "petal",
		painted = true,
	}),
	-- v3: two more signs, one arm of a snowflake, hoarfrost and a wreath on the ground, a shaft of light, a voice
	runeSignB = t({
		id = "",
		file = "rune_sign_b.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "star",
	}),
	runeSignC = t({
		id = "",
		file = "rune_sign_c.png",
		w = 256,
		h = 256,
		kind = "particle",
		emission = 0,
		stand = "star",
	}),
	frostArm = t({
		id = "",
		file = "frost_arm.png",
		w = 256,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "snowflake",
	}),
	rime = t({
		id = "",
		file = "rime.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "dustRing",
	}),
	lightShaft = t({
		id = "",
		file = "light_shaft.png",
		w = 256,
		h = 512,
		kind = "particle",
		emission = 0,
		stand = "glow",
	}),
	voiceArc = t({
		id = "",
		file = "voice_arc.png",
		w = 256,
		h = 256,
		kind = "beam",
		emission = 0,
		stand = "slashNarrow",
	}),
	wreath = t({
		id = "",
		file = "wreath.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "dustRing",
		painted = true,
	}),
	-- v4: a ring burnt into the ground with embers in it, the northern lights mirrored in the ground
	scorch = t({
		id = "",
		file = "scorch.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "dustRing",
		painted = true,
	}),
	auroraGround = t({
		id = "",
		file = "aurora_ground.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "dustRing",
		painted = true,
	}),
	-- v5: the scale and the twelve blades of light round the raised sword; until its upload the Warrior's ring of swords
	oathRing = t({
		id = "",
		file = "oath_ring.png",
		w = 512,
		h = 512,
		kind = "beam",
		emission = 0,
		stand = "runeWarrior",
	}),
}

-- Keys in the generator's order (tests compare them with the manifest).
local ORDER = {
	"glow",
	"spark",
	"star",
	"smoke",
	"fire",
	"dust",
	"slashWide",
	"slashNarrow",
	"ring",
	"cracks",
	"runeWarrior",
	"runeHunter",
	"runeMage",
	"runeCleric",
	"magicCircle",
	"beamLightning",
	"beamHoly",
	"beamArcane",
	"beamPoison",
	"trailSoft",
	"trailStreak",
	"iceShard",
	"poisonBubble",
	"feather",
	"darkSpark",
	"slashBold",
	"slashBoldNarrow",
	"debris",
	"dustRing",
	"hitStar",
	"rays",
	"swirl",
	"leaf",
	"snowflake",
	"petal",
	"leafOne",
	"flame",
	"laurel",
	"shadowBody",
	"shadowRim",
	"foil",
	"foilOne",
	"bandSoft",
	"aurora",
	"runeSign",
	"frostStar",
	"moonCrescent",
	"moonHalf",
	"moonFull",
	"wolfHowl",
	"fireTongue",
	"corona",
	"flowerPetal",
	"runeSignB",
	"runeSignC",
	"frostArm",
	"rime",
	"lightShaft",
	"voiceArc",
	"wreath",
	"scorch",
	"auroraGround",
	"oathRing",
}

-- Rune circle of a class (Classes ids), magicCircle for anything else.
local RUNE_OF_CLASS: { [string]: string } = {
	Warrior = "runeWarrior",
	Hunter = "runeHunter",
	Mage = "runeMage",
	Cleric = "runeCleric",
}

-- The uploaded id of `key` in `from` (default: the list), nil while empty or unknown (callers keep the old look); an
-- empty id with a stand-in gives the stand-in's id.
local function idOf(key: string, from: { [string]: Texture }?): string?
	local entry = (from or list)[key]
	if not entry then
		return nil
	elseif entry.id ~= "" then
		return entry.id
	end
	local stand = entry.stand and (from or list)[entry.stand]
	return if stand and stand.id ~= "" then stand.id else nil
end

return table.freeze({
	list = table.freeze(list),
	ORDER = table.freeze(ORDER),
	RUNE_OF_CLASS = table.freeze(RUNE_OF_CLASS),
	get = function(key: string): Texture?
		return list[key]
	end,
	idOf = idOf,
	-- The rune circle key of a class, magicCircle when it has none.
	runeOf = function(class: string?): string
		return if class and RUNE_OF_CLASS[class] then RUNE_OF_CLASS[class] else "magicCircle"
	end,
})
