--!strict
-- Looks of gathering nodes (owner 2026-12-07: the ore veins and herbs were plain boxes and balls). Logic/GatherLayout
-- turns an entry into parts: an ore is a cluster of rocks with the ore's veins or crystals growing out of the main rock,
-- a herb is a plant with a leaf rosette, stems and a radial flower. Sizes are studs, angles radians; materials are
-- Enum.Material names. Fishing spots keep their sign post (GatherService).

export type Light = { color: string, brightness: number, range: number }

export type OreLook = {
	rock: {
		color: string,
		material: string,
		size: { number }, -- main rock (x, y, z)
		sink: number, -- how deep the main rock sits in the ground
		sides: number, -- smaller rocks around it
		spread: { number }, -- their distance from the centre (min, max)
		capMaterial: string?, -- the wedge on top of the main rock (defaults to `material`)
	},
	vein: {
		style: "nugget" | "shard",
		color: string,
		material: string,
		count: number,
		size: { number }, -- nugget: diameter (min, max); shard: width (min, max)
		length: { number }?, -- shard: length (min, max)
		transparency: number?,
	},
	streak: { color: string, material: string, count: number }?, -- flat bands on the main rock's faces
	glint: { color: string, count: number, size: number }?, -- small neon sparks on vein tips (rare ores)
	light: Light?,
}

export type HerbLook = {
	height: number, -- main stem
	stems: number, -- 1 main + side stems with a bud
	stemColor: string,
	stemWidth: number,
	leaf: {
		color: string,
		material: string,
		count: number, -- rosette at the ground
		onStem: number, -- pairs on the main stem (0..2 leaves)
		length: number,
		width: number,
		lean: number, -- angle from vertical
	},
	flower: {
		style: "round" | "long",
		petals: number,
		color: string,
		material: string,
		size: number, -- round: diameter; long: length
		width: number?, -- long petals
		open: number, -- petal angle from vertical (pi/2 = flat, small = cup)
		centre: string,
		centreMaterial: string,
		centreSize: number,
		bud: string, -- side stems' buds
		transparency: number?,
	},
	light: Light?,
}

export type Look = { kind: "ore", ore: OreLook } | { kind: "herb", herb: HerbLook }

local looks: { [string]: Look } = {
	-- Copper: warm brown stone with chunky orange metal nuggets and green verdigris bands.
	vein_copper = {
		kind = "ore",
		ore = {
			rock = {
				color = "#6E6259",
				material = "Slate",
				size = { 4.6, 3.4, 4 },
				sink = 0.6,
				sides = 3,
				spread = { 2.4, 3 },
			},
			vein = { style = "nugget", color = "#B8692E", material = "Metal", count = 6, size = { 0.7, 1.15 } },
			streak = { color = "#4E9C84", material = "Slate", count = 2 },
		},
	},
	-- Iron: dark basalt with blunt dark-steel chunks and rust running down the faces.
	vein_iron = {
		kind = "ore",
		ore = {
			rock = {
				color = "#4A4846",
				material = "Basalt",
				size = { 5, 3.6, 4.2 },
				sink = 0.6,
				sides = 3,
				spread = { 2.5, 3.1 },
				capMaterial = "Slate",
			},
			vein = {
				style = "shard",
				color = "#5E6166",
				material = "Metal",
				count = 5,
				size = { 0.55, 0.8 },
				length = { 0.9, 1.4 },
			},
			streak = { color = "#8A4B2A", material = "CorrodedMetal", count = 3 },
		},
	},
	-- Silver: pale granite with bright silver crystals, white quartz bands and a faint shine.
	vein_silver = {
		kind = "ore",
		ore = {
			rock = {
				color = "#8C8A86",
				material = "Rock",
				size = { 4.8, 3.4, 4.2 },
				sink = 0.55,
				sides = 3,
				spread = { 2.4, 3 },
			},
			vein = {
				style = "shard",
				color = "#D9DCE4",
				material = "Foil",
				count = 6,
				size = { 0.4, 0.6 },
				length = { 1, 1.7 },
			},
			streak = { color = "#E6E4DC", material = "Marble", count = 2 },
			glint = { color = "#F4F6FF", count = 1, size = 0.28 },
		},
	},
	-- Mithril: blue-grey stone with tall pale-blue glassy crystals glowing faintly from inside.
	vein_mithril = {
		kind = "ore",
		ore = {
			rock = {
				color = "#5C6470",
				material = "Slate",
				size = { 4.8, 3.6, 4.2 },
				sink = 0.6,
				sides = 3,
				spread = { 2.5, 3.1 },
			},
			vein = {
				style = "shard",
				color = "#8FDCEE",
				material = "Glass",
				count = 6,
				size = { 0.45, 0.75 },
				length = { 1.4, 2.4 },
				transparency = 0.15,
			},
			glint = { color = "#C8F4FF", count = 2, size = 0.3 },
			light = { color = "#8FDCEE", brightness = 0.8, range = 9 },
		},
	},
	-- Adamantite: near-black basalt split by big deep-violet crystals with a violet glow.
	vein_adamantite = {
		kind = "ore",
		ore = {
			rock = {
				color = "#2F2C33",
				material = "Basalt",
				size = { 5.2, 3.8, 4.4 },
				sink = 0.65,
				sides = 3,
				spread = { 2.6, 3.2 },
				capMaterial = "Slate",
			},
			vein = {
				style = "shard",
				color = "#6A44A0",
				material = "Glass",
				count = 5,
				size = { 0.7, 1 },
				length = { 1.6, 2.6 },
				transparency = 0.1,
			},
			streak = { color = "#47306A", material = "Basalt", count = 1 },
			glint = { color = "#C79BFF", count = 2, size = 0.32 },
			light = { color = "#9B6BE0", brightness = 0.9, range = 10 },
		},
	},

	-- Meadowsweet: a tall leafy herb with a small cream flower and cream buds on side stems.
	bush_meadowsweet = {
		kind = "herb",
		herb = {
			height = 2.4,
			stems = 3,
			stemColor = "#5E7F3A",
			stemWidth = 0.14,
			leaf = {
				color = "#4F7A34",
				material = "Grass",
				count = 4,
				onStem = 2,
				length = 1.3,
				width = 0.45,
				lean = 1.15,
			},
			flower = {
				style = "round",
				petals = 5,
				color = "#F1ECC8",
				material = "SmoothPlastic",
				size = 0.5,
				open = 1.3,
				centre = "#E7C75A",
				centreMaterial = "SmoothPlastic",
				centreSize = 0.26,
				bud = "#E9E2B4",
			},
		},
	},
	-- Nightshade: dark leaves and a five-pointed purple star bent back around a yellow cone.
	bush_nightshade = {
		kind = "herb",
		herb = {
			height = 1.9,
			stems = 2,
			stemColor = "#3F4A2C",
			stemWidth = 0.13,
			leaf = {
				color = "#2F4A2A",
				material = "Grass",
				count = 5,
				onStem = 2,
				length = 1.2,
				width = 0.55,
				lean = 1.2,
			},
			flower = {
				style = "long",
				petals = 5,
				color = "#5B3A8E",
				material = "SmoothPlastic",
				size = 0.62,
				width = 0.24,
				open = 1.75,
				centre = "#E8C33A",
				centreMaterial = "SmoothPlastic",
				centreSize = 0.24,
				bud = "#3E2A63",
			},
		},
	},
	-- Moonpetal: a single wide silver-white flower of eight round petals with a soft pale glow.
	bush_moonpetal = {
		kind = "herb",
		herb = {
			height = 1.7,
			stems = 1,
			stemColor = "#6E8A6A",
			stemWidth = 0.13,
			leaf = {
				color = "#7E9E8A",
				material = "Grass",
				count = 5,
				onStem = 2,
				length = 1.1,
				width = 0.5,
				lean = 1.25,
			},
			flower = {
				style = "round",
				petals = 8,
				color = "#ECEEFF",
				material = "SmoothPlastic",
				size = 0.62,
				open = 1.2,
				centre = "#B9C8FF",
				centreMaterial = "Neon",
				centreSize = 0.26,
				bud = "#DADFF5",
			},
			light = { color = "#C8D2FF", brightness = 0.5, range = 6 },
		},
	},
	-- Firebloom: a tulip-like cup of six orange-red petals around a glowing ember heart.
	bush_firebloom = {
		kind = "herb",
		herb = {
			height = 2,
			stems = 2,
			stemColor = "#4E6A2E",
			stemWidth = 0.15,
			leaf = {
				color = "#466B2C",
				material = "Grass",
				count = 4,
				onStem = 2,
				length = 1.4,
				width = 0.4,
				lean = 0.75,
			},
			flower = {
				style = "long",
				petals = 6,
				color = "#E0521C",
				material = "SmoothPlastic",
				size = 0.85,
				width = 0.42,
				open = 0.42,
				centre = "#FFB040",
				centreMaterial = "Neon",
				centreSize = 0.24,
				bud = "#C8441A",
			},
			light = { color = "#FF9A40", brightness = 0.6, range = 6 },
		},
	},
	-- Frostleaf: long icy blade leaves and a pale-blue glassy star flower with a cold glow.
	bush_frostleaf = {
		kind = "herb",
		herb = {
			height = 1.6,
			stems = 2,
			stemColor = "#7FA6B0",
			stemWidth = 0.12,
			leaf = {
				color = "#A9DDEE",
				material = "Ice",
				count = 6,
				onStem = 0,
				length = 1.7,
				width = 0.26,
				lean = 0.55,
			},
			flower = {
				style = "long",
				petals = 6,
				color = "#BFEBFF",
				material = "Glass",
				size = 0.7,
				width = 0.26,
				open = 1.05,
				centre = "#E8FAFF",
				centreMaterial = "Neon",
				centreSize = 0.22,
				bud = "#9FD8F0",
				transparency = 0.15,
			},
			light = { color = "#9FE0FF", brightness = 0.6, range = 7 },
		},
	},
}

-- Blender meshes of the nodes (owner 2026-12-07, Logic/GatherMesh): shading of the roles derived from the look, the
-- seeded per-piece variation and the node's seeded uniform scale.
local mesh = table.freeze({
	sideShade = 0.86, -- smaller rocks: the rock colour a touch darker
	streakShade = 0.72, -- a look without a streak: the rock colour shaded
	groundShade = 0.62, -- a herb's moss / grass tuft: the leaf colour darker
	pieceShade = table.freeze({ 0.94, 1.06 }), -- seeded per piece
	scale = table.freeze({ 0.9, 1.1 }), -- seeded per node
})

-- Owner 2026-12-15 (audit R01 zbieranie P1, P2): what this player sees of the nodes (Controllers/GatherController).
-- A node this player gathered stays standing but looks spent until its respawn (Logic/GatherSpot.spentLook): the
-- vein mined out to rock colour, the rocks darker, the cut plant's stem and flower gone, its leaves withered; a timer
-- hangs over it within `timerDistance` studs.
local spent = table.freeze({
	rockShade = 0.62, -- rocks of a spent vein
	oreShade = 0.55, -- the mined-out vein: the rock colour this dark
	wiltColor = "#6E6440", -- withered leaves
	timerDistance = 40, -- studs from the camera the "Back in 0:42" label shows
	timerHeight = 3.2, -- studs over the node's main part
})
-- Every ore and herb glints now and then in its accent colour (Data/GatherNodes look.accent), so dull ones (Copper,
-- Iron, Meadowsweet, Nightshade) are found at dusk too; the nearest node in reach gets a warm outline.
local glint = table.freeze({
	rate = 0.45, -- sparks a second per node
	life = table.freeze({ 0.5, 0.9 }), -- seconds
	size = 0.75, -- studs at the peak (from the main part's surface)
	lift = 0.6, -- studs up over a spark's life
})
local near = table.freeze({
	color = "#FFD27A", -- the warm outline
	fill = 0.9, -- fill transparency
	outline = 0.1, -- outline transparency
	reach = 4, -- studs past Data/GatherNodes.RANGE
})

return table.freeze({
	looks = looks,
	mesh = mesh,
	spent = spent,
	glint = glint,
	near = near,
	get = function(id: string): Look?
		return looks[id]
	end,
})
