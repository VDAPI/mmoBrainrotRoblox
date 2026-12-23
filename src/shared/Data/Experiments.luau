--!strict
-- alchemia: kociol (2026-12-15, docs/zespol/alchemia/WDROZENIE.md "Pakiet 2"): the Cauldron of Experiments. A player
-- drops 2-3 ingredients (herbs, monster parts, fish, ores, essences; one of each) and GOLD_PER_LEVEL x their level of
-- gold into the cauldron in front of the apothecary; it bubbles BREW_SECONDS for everyone around. A set that matches one
-- of the 30 hidden recipes (order does not matter) is a discovery: the Strange Potion, a page of the Book of Alchemy on
-- the character and, the first time on the server, a banner for everyone. A miss gives the Murky Brew: grey fumes round
-- the brewer for MURKY_SECONDS, no other penalty. A known recipe brews again from the book ("Uwarz").
-- Strange Potions do nothing in a fight: `useful` ones (gathering, fishing, tracking, walking out of combat) are bound,
-- the looks trade freely. Size changes never apply in the arena or in PvP and never touch the hitbox (the client draws
-- them, Controllers/StrangeFxController). Never sold for Dragon Shards or Robux. Rules: Logic/Experiment; server:
-- Services/ExperimentService; names and hints: Localization (item.strange_<id>.*, cauldron.*).
-- A look: `style` (Data/CosmeticStyles layers on the character, built by the server through Util/CosmeticLook, so
-- everyone sees it), `scale` (drawn size), `ghost` (transparency of the body), `eyes` (glowing eyes at night),
-- `breath` (fire from the mouth while the character plays an emote), `tint` (a coloured sheen over the body).

local CosmeticStyles = require("./CosmeticStyles")

export type Look = {
	style: CosmeticStyles.Style?,
	scale: number?,
	ghost: number?,
	eyes: string?,
	breath: string?,
	tint: string?,
}

export type Recipe = {
	id: string,
	itemId: string, -- strange_<id> (Data/Items/Strange)
	level: number, -- the level its ingredients can be gathered at (the book's order and its "Lv")
	ingredients: { string }, -- item ids, 2 or 3, no duplicates; the set is the key
	useful: boolean, -- a helper outside combat (bound) rather than a look (tradable)
	minutes: number, -- how long one potion lasts (real time)
	color: string, -- the potion, the flash of the discovery and the page
	color2: string,
	group: string?, -- effects of one group replace each other (the two sizes)
	look: Look,
}

local Experiments = {}

-- layers of different shapes in one list: typed loosely here, checked by CosmeticStyles.style
function Experiments.style(t: { layers: { { [string]: any } }, [string]: any }): CosmeticStyles.Style
	return CosmeticStyles.style(t)
end

Experiments.GOLD_PER_LEVEL = 20
Experiments.BREW_SECONDS = 8
Experiments.MIN_INGREDIENTS = 2
Experiments.MAX_INGREDIENTS = 3
-- material types that may go into the cauldron (Data/Items/Materials `type`); rare crafting materials never
Experiments.INGREDIENT_TYPES = table.freeze({ herb = true, part = true, fish = true, ore = true, essence = true })
Experiments.MURKY_SECONDS = 120
-- The cauldron (temporary: in front of the apothecary until the city thread puts it inside; a Part or Model named
-- AlchemyCauldron in the Workspace wins over this spot). miasto R22: `facing` turns the model's steps to the open side,
-- between the apothecary's stairs and the street, its low wall to the terrace behind.
-- R06 (plan B): before the House of Alchemists on the west bank (Data/Town/models "apteka", its door at -252, 200)
Experiments.CAULDRON = table.freeze({ map = "city", x = -240, z = 207.4, facing = 330, range = 12 })
-- The Book of Alchemy: every page shows its first hint; each UTC day since the character's first brew one more page
-- (the lowest undiscovered ones first) shows its second hint, starting with HINTS_AT_START on the first day.
Experiments.HINTS_AT_START = 1
-- Useful potions
Experiments.GATHER_EVERY = 3 -- Gatherer's Draught: every 3rd gathering gives +GATHER_BONUS of the first drop
Experiments.GATHER_BONUS = 1
Experiments.ANGLER = table.freeze({ zoneMul = 1.35, speedMul = 0.8 }) -- Angler's Brew: wider zone, slower marker
Experiments.TRACK_RANGE = 260 -- Tracker's Extract: herb bushes and ore veins up for gathering this close, on the minimap
Experiments.TRACK_MAX = 16
Experiments.LIGHTFOOT = 1.1 -- Lightfoot Tonic: walk speed out of combat, on foot
-- the murky brew of a miss (no item: the fumes wrap the brewer at once)
Experiments.MURKY_COLOR = "#6E6A4E"
Experiments.MURKY_LOOK = table.freeze({
	style = Experiments.style({
		layers = {
			{
				at = "feet",
				ring = 1.4,
				texture = "smoke",
				rate = 10,
				life = { 2.5, 3.5 },
				speed = 0.6,
				dir = "up",
				spread = 25,
				size = { 2.2, 4.5 },
				alpha = { 0.35, 1 },
				light = 0,
				rise = 0.5,
				color = 3,
			},
			{
				at = "shell",
				ring = 1.2,
				span = { -1.5, 1.8 },
				texture = "poisonBubble",
				rate = 4,
				life = { 1.2, 1.8 },
				speed = 0.3,
				size = { 0.35, 0.1 },
				alpha = { 0.2, 1 },
				light = 0.2,
				rise = 1,
				color = 1,
			},
		},
	}),
}) :: Look
Experiments.MURKY_COLOR2 = "#3E4436"

local list: { Recipe } = {}

local function add(
	id: string,
	level: number,
	ingredients: { string },
	minutes: number,
	color: string,
	color2: string,
	look: Look,
	opts: { useful: boolean?, group: string? }?
)
	local o: { useful: boolean?, group: string? } = opts or {}
	table.insert(list, {
		id = id,
		itemId = `strange_{id}`,
		level = level,
		ingredients = table.freeze(ingredients),
		useful = o.useful == true,
		minutes = minutes,
		color = color,
		color2 = color2,
		group = o.group,
		look = table.freeze(look),
	})
end

local style = Experiments.style

-- Useful outside combat (bound) ------------------------------------------------------------------------------------
add("gatherer", 5, { "herb_meadowsweet", "ore_copper", "thick_hide" }, 30, "#9BB24A", "#D9C98A", {
	style = style({
		layers = {
			{
				at = "feet",
				ring = 0.9,
				texture = "leafOne",
				rate = 2,
				life = { 1.5, 2 },
				speed = 0.3,
				dir = "up",
				spread = 30,
				size = { 0.35, 0.2 },
				light = 0,
				rise = 0.4,
				spin = 50,
				color = 3,
			},
		},
	}),
}, { useful = true })
add("angler", 10, { "fish_carp", "fish_pike", "toad_venom" }, 30, "#4A8FB0", "#BFE3EF", {}, { useful = true })
add("lightfoot", 14, { "crow_feather", "spider_silk", "herb_meadowsweet" }, 20, "#C9D6E0", "#FFFFFF", {
	style = style({
		run = true,
		layers = {
			{
				at = "heels",
				texture = "feather",
				rate = 4,
				life = { 0.8, 1.2 },
				speed = 0.4,
				dir = "back",
				spread = 40,
				size = { 0.35, 0.2 },
				light = 0.2,
				rise = 0.6,
				spin = 90,
				color = 3,
			},
		},
	}),
}, { useful = true })
add("tracker", 20, { "wolf_pelt", "herb_nightshade", "crow_feather" }, 20, "#B07A3A", "#E8C25A", {}, { useful = true })

-- Looks (tradable) -------------------------------------------------------------------------------------------------
add("petals", 5, { "herb_meadowsweet", "essence_dust" }, 15, "#F2A7C3", "#FFF1F5", {
	style = style({
		layers = {
			{
				at = "above",
				ring = 1.8,
				texture = "petal",
				rate = 7,
				life = { 2.6, 3.4 },
				speed = 0.3,
				dir = "down",
				spread = 30,
				size = { 0.35, 0.3 },
				alpha = { 0, 0.6 },
				light = 0.1,
				rise = -0.9,
				spin = 80,
				color = 3,
			},
		},
	}),
})
add("fireflies", 10, { "toad_venom", "fish_pike" }, 15, "#D8F25A", "#8FD14A", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 2.2,
				span = { -1.8, 2.2 },
				texture = "glow",
				rate = 6,
				life = { 2.5, 3.5 },
				speed = 0.6,
				size = { 0.35, 0.1 },
				alpha = { 0, 1 },
				light = 1,
				rise = 0.15,
				color = 3,
			},
		},
		light = { brightness = 0.6, range = 8, color = 1 },
	}),
})
add("shrink", 14, { "spider_silk", "toad_venom", "goblin_ear" }, 15, "#7FB04A", "#D8D2E8", {
	scale = 0.7,
	style = style({
		layers = {
			{
				at = "feet",
				ring = 0.8,
				edge = true,
				texture = "spark",
				rate = 3,
				life = { 0.8, 1.2 },
				speed = 0.6,
				dir = "up",
				spread = 15,
				size = { 0.2, 0 },
				light = 1,
				color = 3,
			},
		},
	}),
}, { group = "size" })
add("bubbles", 20, { "fish_eel", "toad_venom" }, 15, "#3E9A8A", "#BFEFE4", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.3,
				span = { -2.6, 1.2 },
				texture = "poisonBubble",
				rate = 8,
				life = { 1.5, 2.2 },
				speed = 0.3,
				dir = "up",
				spread = 20,
				size = { 0.35, 0.15 },
				alpha = { 0.1, 1 },
				light = 0.3,
				rise = 1.4,
				color = 3,
			},
		},
	}),
})
add("giant", 28, { "troll_tusk", "ore_iron", "bear_claw" }, 15, "#A8865A", "#E8DCC8", {
	scale = 1.3,
	style = style({
		layers = {
			{
				at = "feet",
				ring = 1.4,
				edge = true,
				texture = "dust",
				rate = 3,
				life = { 1.2, 1.8 },
				speed = 0.8,
				dir = "up",
				spread = 60,
				size = { 0.8, 1.6 },
				alpha = { 0.5, 1 },
				light = 0,
				rise = 0.2,
				color = 2,
			},
		},
	}),
}, { group = "size" })
add("owleyes", 30, { "crow_feather", "herb_moonpetal" }, 20, "#FFC24A", "#FFF0B0", { eyes = "#FFC24A" })
add("autumn", 30, { "ent_bark", "herb_meadowsweet" }, 15, "#D2782E", "#8A5A2A", {
	style = style({
		layers = {
			{
				at = "above",
				ring = 2,
				texture = "leafOne",
				rate = 5,
				life = { 2.8, 3.6 },
				speed = 0.5,
				dir = "down",
				spread = 40,
				size = { 0.45, 0.4 },
				alpha = { 0, 0.5 },
				light = 0,
				rise = -0.8,
				spin = 90,
				drag = 0.5,
				color = 3,
			},
		},
	}),
})
add("forest", 30, { "ent_bark", "herb_nightshade", "shaman_totem" }, 15, "#4F8A3A", "#B8E07A", {
	tint = "#4F8A3A",
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.5,
				span = { -2.6, 1.8 },
				texture = "leaf",
				rate = 5,
				life = { 2, 2.8 },
				speed = 0.3,
				dir = "up",
				spread = 30,
				size = { 0.5, 0.3 },
				alpha = { 0, 1 },
				light = 0,
				rise = 0.5,
				spin = 40,
				color = 3,
			},
		},
	}),
})
add("golden", 30, { "fish_goldfin", "essence_shard" }, 15, "#E8C25A", "#FFF3C4", {
	tint = "#E8C25A",
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.1,
				span = { -2.6, 2 },
				texture = "spark",
				rate = 10,
				life = { 0.6, 1 },
				speed = 0.2,
				size = { 0.25, 0 },
				light = 1,
				color = 3,
			},
		},
		light = { brightness = 0.8, range = 8, color = 1 },
	}),
})
add("smoke", 32, { "grave_dust", "ent_bark" }, 15, "#7A746A", "#2E2A26", {
	style = style({
		layers = {
			{
				at = "feet",
				ring = 1.2,
				texture = "smoke",
				rate = 8,
				life = { 2.2, 3 },
				speed = 0.5,
				dir = "up",
				spread = 25,
				size = { 1.6, 3.6 },
				alpha = { 0.4, 1 },
				light = 0,
				rise = 0.6,
				color = 3,
			},
			{
				at = "feet",
				ring = 1,
				texture = "spark",
				rate = 3,
				life = { 1, 1.6 },
				speed = 0.8,
				dir = "up",
				spread = 30,
				size = { 0.15, 0 },
				light = 1,
				rise = 1,
				color = 1,
			},
		},
	}),
})
add("wraith", 35, { "ectoplasm", "cursed_bone" }, 15, "#9FE0E8", "#4A6F86", {
	tint = "#9FE0E8",
	ghost = 0.3,
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.3,
				span = { -2.8, 1.4 },
				texture = "dust",
				rate = 8,
				life = { 1.8, 2.6 },
				speed = 0.2,
				size = { 1, 2 },
				alpha = { 0.6, 1 },
				light = 0.6,
				rise = 0.5,
				color = 3,
			},
		},
	}),
})
add("shadow", 35, { "ectoplasm", "herb_nightshade", "grave_dust" }, 15, "#3A2E52", "#0E0A16", {
	ghost = 0.55,
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.2,
				span = { -2.6, 1.8 },
				texture = "darkSpark",
				rate = 7,
				life = { 1, 1.6 },
				speed = 0.3,
				size = { 0.4, 0 },
				alpha = { 0.1, 1 },
				light = 0,
				rise = 0.6,
				color = 3,
			},
			{
				at = "feet",
				ring = 1.2,
				texture = "smoke",
				rate = 5,
				life = { 1.8, 2.4 },
				speed = 0.3,
				dir = "up",
				spread = 30,
				size = { 1.5, 3 },
				alpha = { 0.4, 1 },
				light = 0,
				rise = 0.3,
				color = 2,
			},
		},
	}),
})
add("witchlight", 34, { "witch_charm", "herb_nightshade" }, 15, "#B07CFF", "#E8D8FF", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 2,
				span = { -0.5, 2.2 },
				texture = "glow",
				rate = 3,
				life = { 2.2, 3 },
				speed = 0.4,
				size = { 0.8, 0.2 },
				alpha = { 0, 1 },
				light = 1,
				rise = 0.1,
				color = 3,
			},
			{
				at = "shell",
				ring = 2,
				span = { -0.5, 2.2 },
				texture = "swirl",
				rate = 2,
				life = { 1.4, 2 },
				speed = 0.2,
				size = { 0.6, 1.2 },
				alpha = { 0.3, 1 },
				light = 1,
				spin = 120,
				color = 1,
			},
		},
		light = { brightness = 1, range = 10, color = 1 },
	}),
})
add("pilgrim", 45, { "ore_silver", "herb_meadowsweet" }, 20, "#FFE9A8", "#FFFFFF", {
	style = style({
		layers = {
			{
				at = "head",
				ring = 0.85,
				edge = true,
				texture = "glow",
				rate = 22,
				life = { 0.8, 1 },
				speed = 0,
				size = { 0.3, 0.2 },
				alpha = { 0, 1 },
				light = 1,
				locked = true,
				color = 3,
			},
		},
		light = { brightness = 0.8, range = 9, color = 1 },
	}),
})
add("aurora", 45, { "herb_moonpetal", "ore_silver", "essence_shard" }, 20, "#5AE0A8", "#9A6BFF", {
	style = style({
		run = true,
		layers = {
			{
				at = "heels",
				texture = "glow",
				rate = 28,
				life = { 1.2, 1.8 },
				speed = 0.2,
				dir = "up",
				spread = 30,
				size = { 0.9, 0.2 },
				alpha = { 0.1, 1 },
				light = 1,
				rise = 0.8,
				color = 3,
			},
			{
				at = "heels",
				texture = "star",
				rate = 6,
				life = { 1, 1.4 },
				speed = 0.4,
				dir = "up",
				spread = 40,
				size = { 0.3, 0 },
				light = 1,
				rise = 0.6,
				color = 2,
			},
		},
	}),
})
add("ruby", 45, { "herb_firebloom", "essence_crystal" }, 15, "#E0245E", "#FF9AB8", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.2,
				span = { -2.4, 2 },
				texture = "star",
				rate = 6,
				life = { 0.8, 1.2 },
				speed = 0.2,
				size = { 0.35, 0 },
				light = 1,
				color = 3,
			},
		},
		light = { brightness = 1.2, range = 10, color = 1 },
	}),
})
add("starlight", 45, { "essence_crystal", "herb_moonpetal", "fish_goldfin" }, 20, "#CFE3FF", "#F2D27A", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.6,
				span = { -2.4, 2.4 },
				texture = "star",
				rate = 9,
				life = { 1.4, 2 },
				speed = 0.3,
				size = { 0.4, 0 },
				alpha = { 0, 1 },
				light = 1,
				rise = 0.2,
				spin = 60,
				color = 3,
			},
			{
				at = "above",
				ring = 1.4,
				texture = "glow",
				rate = 6,
				life = { 2, 2.6 },
				speed = 0.2,
				dir = "down",
				size = { 0.25, 0 },
				light = 1,
				rise = -0.6,
				color = 1,
			},
		},
	}),
})
add("dragonbreath", 50, { "salamander_scale", "herb_firebloom", "imp_horn" }, 20, "#FF6A2A", "#FFC35C", {
	breath = "#FF6A2A",
	style = style({
		layers = {
			{
				at = "head",
				texture = "smoke",
				rate = 1.5,
				life = { 1.4, 2 },
				speed = 0.4,
				dir = "up",
				spread = 20,
				size = { 0.4, 1.2 },
				alpha = { 0.5, 1 },
				light = 0,
				rise = 0.6,
				color = 2,
			},
		},
	}),
})
add("embers", 60, { "magma_shard", "herb_firebloom" }, 15, "#FF8A2A", "#FF3A1A", {
	style = style({
		layers = {
			{
				at = "feet",
				ring = 1.3,
				texture = "spark",
				rate = 12,
				life = { 1.2, 1.8 },
				speed = 1.2,
				dir = "up",
				spread = 25,
				size = { 0.2, 0 },
				light = 1,
				rise = 2,
				color = 3,
			},
			{
				at = "feet",
				ring = 1.1,
				texture = "flame",
				rate = 3,
				life = { 0.6, 0.9 },
				speed = 0.6,
				dir = "up",
				spread = 10,
				size = { 0.6, 0 },
				alpha = { 0.2, 1 },
				light = 1,
				rise = 1,
				color = 3,
			},
		},
		light = { brightness = 1, range = 10, color = 1 },
	}),
})
add("stoneskin", 60, { "golem_core", "ore_iron" }, 15, "#8E8A84", "#C8C2B8", {
	tint = "#8E8A84",
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1,
				span = { -2.6, 1 },
				texture = "debris",
				rate = 3,
				life = { 0.8, 1.2 },
				speed = 0.4,
				dir = "down",
				spread = 40,
				size = { 0.3, 0.2 },
				light = 0,
				rise = -6,
				color = 2,
			},
		},
	}),
})
add("wyvern", 62, { "wyvern_hide", "basilisk_fang", "toad_venom" }, 15, "#8FCB3A", "#3E5A1E", {
	style = style({
		layers = {
			{
				at = "feet",
				ring = 1.5,
				texture = "smoke",
				rate = 7,
				life = { 2, 2.8 },
				speed = 0.4,
				dir = "up",
				spread = 30,
				size = { 1.4, 3.2 },
				alpha = { 0.45, 1 },
				light = 0.2,
				rise = 0.4,
				color = 3,
			},
			{
				at = "shell",
				ring = 1.2,
				span = { -2.4, 0.8 },
				texture = "poisonBubble",
				rate = 4,
				life = { 1, 1.5 },
				speed = 0.3,
				size = { 0.3, 0.1 },
				light = 0.4,
				rise = 1,
				color = 1,
			},
		},
	}),
})
add("storm", 70, { "ore_mithril", "essence_crystal" }, 15, "#8FC8FF", "#FFFFFF", {
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.1,
				span = { -2.6, 2.2 },
				texture = "spark",
				rate = 14,
				life = { 0.15, 0.3 },
				speed = 2,
				size = { 0.5, 0 },
				light = 1,
				squash = -1.5,
				color = 3,
			},
		},
		light = { brightness = 1.4, range = 10, color = 1 },
	}),
})
add("frostbreath", 70, { "herb_frostleaf", "yeti_fur" }, 20, "#CFEFFF", "#FFFFFF", {
	style = style({
		layers = {
			{
				at = "above",
				ring = 1.8,
				texture = "snowflake",
				rate = 6,
				life = { 2.6, 3.2 },
				speed = 0.2,
				dir = "down",
				size = { 0.3, 0.25 },
				alpha = { 0, 0.6 },
				light = 0.5,
				rise = -0.7,
				spin = 40,
				color = 3,
			},
			{
				at = "head",
				texture = "dust",
				rate = 2,
				life = { 1, 1.4 },
				speed = 0.6,
				dir = "up",
				spread = 30,
				size = { 0.5, 1.4 },
				alpha = { 0.6, 1 },
				light = 0.4,
				rise = 0.3,
				color = 2,
			},
		},
	}),
})
add("feathers", 78, { "harpy_plume", "crow_feather" }, 20, "#B8C8E0", "#5A6A86", {
	style = style({
		layers = {
			{
				at = "above",
				ring = 2,
				texture = "feather",
				rate = 4,
				life = { 3, 3.8 },
				speed = 0.3,
				dir = "down",
				size = { 0.6, 0.5 },
				alpha = { 0, 0.6 },
				light = 0.1,
				rise = -0.6,
				spin = 70,
				drag = 0.6,
				color = 3,
			},
		},
	}),
})
add("rime", 80, { "rime_crystal", "fish_icefin" }, 20, "#8FE6FF", "#E8FBFF", {
	tint = "#8FE6FF",
	style = style({
		layers = {
			{
				at = "shell",
				ring = 1.7,
				span = { -1.6, 1.8 },
				texture = "iceShard",
				rate = 5,
				life = { 1.4, 2 },
				speed = 0.3,
				size = { 0.45, 0.2 },
				light = 0.8,
				spin = 60,
				color = 3,
			},
		},
		light = { brightness = 0.8, range = 9, color = 1 },
	}),
})
add("runes", 85, { "giant_rune", "essence_crystal" }, 20, "#6FA8FF", "#D8E8FF", {
	style = style({
		layers = {
			{
				at = "feet",
				texture = "runeMage",
				rate = 0.8,
				life = { 2.4, 2.4 },
				speed = 0,
				size = { 5, 5.5 },
				alpha = { 0.3, 1 },
				light = 1,
				flat = true,
				locked = true,
				spin = 30,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.4,
				span = { -2.6, 1 },
				texture = "glow",
				rate = 6,
				life = { 1.4, 2 },
				speed = 0.3,
				dir = "up",
				size = { 0.25, 0 },
				light = 1,
				rise = 1,
				color = 2,
			},
		},
		light = { brightness = 1, range = 10, color = 1 },
	}),
})

local byId: { [string]: Recipe } = {}
local byItem: { [string]: Recipe } = {}
for _, recipe in list do
	assert(byId[recipe.id] == nil, `Experiments: duplicate id {recipe.id}`)
	byId[recipe.id] = recipe
	byItem[recipe.itemId] = recipe
end

Experiments.list = table.freeze(list)
Experiments.byId = table.freeze(byId)

function Experiments.get(id: string): Recipe?
	return byId[id]
end

-- The recipe of a Strange Potion item id.
function Experiments.ofItem(itemId: string): Recipe?
	return byItem[itemId]
end

return table.freeze(Experiments)
