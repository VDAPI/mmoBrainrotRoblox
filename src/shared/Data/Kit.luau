--!strict
-- W02: the asset kit (docs/WYGLAD.md §5, docs/wyglad/ZASOBY.md): which models stand in for the generators' props.
-- A generator marks every prop it draws (a tree, a rock, a bush...) as a kit slot (Logic/TownGen/Blueprint beginKit);
-- when a slot's key has variants here for the map's biome (Data/Maps `biome`, else `default`) and the model exists in
-- ReplicatedStorage.Assets.Kit (Util/KitAssets), the model replaces the slot's pieces and only their collision stays
-- (invisible). A key without variants, or a missing model, keeps the generator's pieces as before.
--
-- Entry of a slot key:
--   fit / size: the model is scaled so that its height ("height") or its widest horizontal side ("width") equals
--               `size` x the generator's slot scale (the measured size of the generator's own prop, W02 inventory);
--   <biome> / default: the variants, each { model, weight, scale = { min, max }, yaw, sink? }:
--     model:  name in Assets.Kit.<folder>, where the folder is the name's first part (`grass_tree_01` in Kit.grass,
--             `common_rock_03` in Kit.common); convention `<biome>_<prefab>_<nr>`,
--     weight: relative chance among the list,
--     scale:  extra scale range on top of the fit (picked from the slot's position, Logic/KitPick),
--     yaw:    turned at random around the vertical axis,
--     sink:   fraction of the model's height below the slot's foot (rocks sit in the ground),
--     tint:   colour of the leaves (SurfaceAppearance.Color of the model's "Canopy" / "Leaves" parts; the packs' leaf
--             textures are colourless), so one model serves several regions.
-- Looks only, no gameplay: the collision of a replaced prop is its old shell pieces inside the model's box, a whole
-- building's is its model (Kit.KEEP_PIECES, Logic/KitCollision).

export type Variant = {
	model: string,
	weight: number,
	scale: { number },
	yaw: boolean,
	sink: number?,
	tint: string?,
	turn: number?, -- with yaw = false: a fixed turn (degrees) instead of none
	-- W17: a painted look instead of the model's texture (models without a SurfaceAppearance, e.g. the rocks): the
	-- texture is dropped and the mesh takes `color` and the terrain `material`
	paint: { color: string, material: string }?,
	-- 2026-10-31: a house's door: its middle off the front's middle (either way) and its half width, as fractions of
	-- the front's width (Logic/LotPads levels the ground before it)
	door: { number }?,
	-- 2026-12-11: a whole house's plan in kit units (tools/kit/build_houses.py): front width, depth, storeys and the
	-- door module's middle off the front's middle; Util/KitAssets.closeHouse closes its doorway and fills its inside
	plan: { w: number, d: number, floors: number, door: number }?,
	-- 2026-12-16 (miasto R03): the model's point (studs before the fit's scale, x and z off its bottom-centre pivot,
	-- before the turn) that stands on the slot's foot: a lantern whose box centre is not its post
	anchor: { number }?,
	-- 2026-12-16 (wall gaps): the share of the model's box along its X that is its unbroken body (a wall piece's stone,
	-- without the rocks and lips past its ends): a slot with a length stretches the body, not the box, to it
	span: number?,
	-- 2026-12-18 (miasto R10): a whole Blender house (art miasto.kamienice, domy-rzemieslnikow, dom-patrycjusza v3):
	-- its footprint in studs { front width, depth, box height } (the box's height measures the template's unit);
	-- Logic/KitSeat.houseFit scales it into the slot's front x depth whole, stretches the front at most `stretch`
	-- (default KitSeat.STRETCH_MAX) and puts its front on the slot's front. `fit` / `size` of the entry are not used.
	foot: { number }?,
	stretch: number?,
	-- the widest slot front (studs) the variant is picked for (Logic/KitPick: a narrow house on a narrow lot only)
	maxFront: number?,
	-- a whole house with its own closed doors and solid walls: Util/KitAssets.closeHouse adds nothing (no `plan`)
	closed: boolean?,
	-- the variant in its place while its model is not in Assets.Kit (the R10 houses: the Quaternius house before)
	fallback: Variant?,
	-- 2026-12-23 (miasto R21): how far the crown reaches from the foot (studs at slot scale 1, times the extra scale) and
	-- the least studs to the nearest building the variant is picked for (Logic/KitPick, the slot's `room`)
	reach: number?,
	minRoom: number?,
	-- 2026-12-23 (miasto R24): the colours of the meshes named `<...>_<word>__<Material>` by their word, over Data/KitColors
	colors: { [string]: string }?,
	-- 2026-12-25 (miasto R45): several such sets, one per slot by its place (Logic/KitPick): a street of one model whose
	-- houses differ in plaster, roof and shutters
	paints: { { [string]: string } }?,
}

export type Entry = {
	fit: "height" | "width",
	size: number,
	[string]: any, -- biome (or "town": the slots inside the city's walls, KitPick) -> { Variant }
}

local KitColors = require("./KitColors")

local Kit = {}

local function v(model: string, weight: number, lo: number, hi: number, sink: number?, tint: string?): Variant
	return { model = model, weight = weight, scale = { lo, hi }, yaw = true, sink = sink, tint = tint }
end

-- Leaf colours of the Meadows (docs/WYGLAD.md §4.2: bright green, gold; W02 screenshots under the 17:00 light).
-- W12: a model with a fixed turn (landmarks: their front matters).
local function fixed(model: string, turn: number): Variant
	return { model = model, weight = 1, scale = { 1, 1 }, yaw = false, turn = turn }
end

-- 2026-10-20: a whole house, front to local -Z. 2026-10-31: no sink (it buried the plinth and the door sill): the slot
-- stands just under the lot's level pad and a stone skirt meets a slope (Logic/LotPads, Logic/TownGen/Houses). `w`
-- the front's wall modules in kit units and `door` the door module's middle off the front's middle
-- (tools/kit/build_houses.py: the module `w // 4` of 2 units from the left).
-- 2026-12-09: the plan's depth of each house model in kit units (tools/kit/build_houses.py `d`): the front wall's outer
-- face is at -depth / 2. The Quaternius door leaf is seen through from outside (one-sided, facing in), so the doorway
-- was a black hole onto the empty inside.
-- 2026-12-11 (owner: "NADAL są drzwi pootwierane, widać pustkę w środku"): the 12-09 leaf stood in kit units (metres)
-- in the template's frame, but the template in Assets.Kit is whatever size the FBX importer made it, so the leaf landed
-- off the doorway (or far too small). Now each house carries its plan (`plan`: front width and depth in kit units,
-- storeys, the door module's middle off the front's middle) and Util/KitAssets.closeHouse measures the kit unit on
-- the template itself (its width over the plan's width with the roof's overhang), then sets a deep closed door block
-- in the doorway and a dark plank core that fills the inside behind every door and window.
local HOUSE_PLAN: { [string]: { d: number, floors: number } } = {
	city_house_01 = { d = 8, floors = 3 },
	city_house_02 = { d = 8, floors = 2 },
	city_house_03 = { d = 8, floors = 2 },
	city_house_04 = { d = 10, floors = 3 },
	city_cottage_01 = { d = 6, floors = 1 },
	city_workshop_01 = { d = 8, floors = 1 },
}

local function house(model: string, w: number, door: number): Variant
	local plan = HOUSE_PLAN[model]
	return {
		model = model,
		weight = 1,
		scale = { 1, 1 },
		yaw = false,
		turn = 0,
		door = { door / w, 1 / w },
		plan = if plan then { w = w, d = plan.d, floors = plan.floors, door = door } else nil,
	}
end

-- 2026-12-18 (miasto R10, owner 100/100): the Blender houses of art miasto.kamienice, domy-rzemieslnikow and
-- dom-patrycjusza (v3; tools/kit/town_models.py exports them for Import 3D). Front = Blender -Y = the template's +Z, so
-- a half turn puts it on the slot's -Z (the corner house on a lot whose cross street is on its left: a quarter turn,
-- its front to that street, its entrance corner still on the crossing). `foot` { front, depth, box height } in studs
-- (KitSeat.houseFit), `door` its middle off the front's middle and its half width in studs, `anchor` the footprint's
-- middle off the template's box middle (Roblox axes, before the turn). Own closed doors and solid walls (`closed`:
-- no plank core); the slot's foot is the plinth's foot like the Quaternius houses' (no sink, Logic/LotPads), so the
-- sill stands the plinth's depth over the pad. `fallback`: the Quaternius house while the model is not imported.
-- 2026-12-23 (miasto-lzejsze-domy, art/zespol/miasto/lzejsze/domy.py): `model` is the same house in 8-11 meshes and a
-- sixth fewer triangles, `before` the R10 one (14 meshes) that stands until it is imported.
type BlenderHouse = {
	model: string,
	foot: { number },
	door: number,
	half: number,
	anchor: { number },
	weight: number?,
	turn: number?,
	stretch: number?,
	maxFront: number?,
	before: string,
	fallback: Variant,
}
-- 2026-12-25 (miasto R45, the critic: "three identical houses in a row"): the city houses' paints, by the last word of
-- the mesh's name: plaster and its dirty foot, roof tiles (thatch stays), shutters.
-- Thatch and its ridge weather differently too; the moss on it is a shade darker than its thatch, a fresh green read as a cut-out.
local function housePaint(
	plaster: string,
	dirt: string,
	roof: string,
	ridge: string,
	shutters: string,
	thatch: string,
	thatchRidge: string,
	moss: string
)
	return table.freeze({
		tynk = plaster,
		brud = dirt,
		dachowka = roof,
		dach = roof,
		listwy = ridge,
		l = ridge,
		okiennice = shutters,
		strzecha = thatch,
		kalenica = thatchRidge,
		rosliny = moss,
	}) :: { [string]: string }
end
local HOUSE_PAINTS: { { [string]: string } } = {
	-- honey ochre, the model's own roof and shutters
	table.freeze({
		tynk = "#C6B088",
		brud = "#A08E6E",
		strzecha = "#7D6546",
		kalenica = "#4F4030",
		rosliny = "#6E5A40",
	}) :: { [string]: string },
	housePaint("#C4A08A", "#9F826E", "#3F4650", "#2B3038", "#5A6E45", "#77736A", "#4C4943", "#6A6A5C"), -- faded rose, slate, moss
	housePaint("#A9AD93", "#888C75", "#5C3E36", "#432D27", "#3F5A73", "#96855F", "#61543D", "#85764F"), -- sage, red-brown, blue
	housePaint("#DDD5C2", "#B4AD9C", "#4B3A35", "#362A26", "#6A423C", "#5E4F3C", "#3C3226", "#544A37"), -- lime white, umber, wine
	housePaint("#A3ABB0", "#82898E", "#54433B", "#3C302A", "#74533A", "#6E675C", "#45403A", "#625D50"), -- cool grey, clay, walnut
}

local function blenderHouse(spec: BlenderHouse): Variant
	local out: Variant = {
		model = spec.before,
		weight = spec.weight or 1,
		scale = { 1, 1 },
		yaw = false,
		turn = spec.turn or 180,
		door = { spec.door / spec.foot[1], spec.half / spec.foot[1] },
		anchor = spec.anchor,
		foot = spec.foot,
		stretch = spec.stretch,
		maxFront = spec.maxFront,
		closed = true,
		fallback = spec.fallback,
		paints = HOUSE_PAINTS,
	}
	local lighter = table.clone(out)
	lighter.model = spec.model
	lighter.fallback = out
	return lighter
end

-- 2026-12-11: how a house is closed (Util/KitAssets.closeHouse). 2026-12-12 (owner's screenshot: "budynki posiadają
-- czarną ścianę"): the first try measured a kit unit off the model's width with a guessed 0.3 roof overhang, but the
-- round-tile roofs reach far past the walls, so the core grew out through the fronts and hid the facades. Now nothing
-- depends on the overhang: the core is a fraction of the model's box (`width` / `depth` of its sides, centred), so it
-- stays inside the walls whatever the roof's reach, and its height is the storeys' share of the box with a steep
-- roof guessed (`roof` x the plan's width), times `height`, so it never meets the sloped roof. No door leaf (it could
-- stand in front of the wall): the doorway and the windows look onto the core's dark planks half a metre inside.
Kit.houseCore = { width = 0.5, depth = 0.6, roof = 0.6, height = 0.85, color = "#24180F", material = "WoodPlanks" }

-- 2026-10-31: the stone block under a house model without a plinth part on a slope (Util/KitAssets)
Kit.skirt = { color = "#8A8378", material = "Cobblestone" }

local OAK = "#3A5A22"
local PINE = "#22381C"
local BIRCH = "#5E7A2A"

-- Yasu's Stylized Tree Pack (docs/ASSETS.md "Zestaw (W02)"): broadleaf 01-07, 13, 15, 19; conifers 08, 10, 11, 12;
-- the slim 16 and the small 14 stand in for birches and saplings.
-- 2026-12-25: the Meadows' oaks about a fifth darker than OAK, each model its own green (one bright green made the Old
-- Forest's crowns flat blobs in the evening sun)
local BROADLEAF = {
	v("grass_tree_01", 3, 0.95, 1.1, nil, "#2E481E"),
	v("grass_tree_02", 3, 0.95, 1.1, nil, "#374A20"),
	v("grass_tree_04", 3, 0.95, 1.1, nil, "#294424"),
	v("grass_tree_05", 3, 0.95, 1.1, nil, "#324E22"),
	v("grass_tree_13", 2, 0.95, 1.1, nil, "#3C4C1F"),
	v("grass_tree_15", 2, 0.95, 1.1, nil, "#2C4A28"),
}
-- 2026-12-16 (miasto R03, art/zespol/miasto/sosny v1): the owner's Blender spruces instead of the Yasu conifers, coloured by their mesh names
-- (Data/KitColors), no leaf tint; the foot of the trunk at the origin, 1.5 studs of it under the ground
local SPRUCE = {
	{ model = "common_spruce_01", weight = 4, scale = { 1, 1.15 }, yaw = true, sink = 0.04 },
	{ model = "common_spruce_02", weight = 2, scale = { 0.9, 1.05 }, yaw = true, sink = 0.04 },
	{ model = "common_spruceclump_01", weight = 2, scale = { 1, 1.15 }, yaw = true, sink = 0.04 },
	{ model = "common_deadpine_01", weight = 0.3, scale = { 0.9, 1 }, yaw = true, sink = 0.05 },
} :: { Variant }
-- W15: the Duskwood (bor.md A8): the same Yasu trees under dark leaves
local DARK = "#1E2E1A"
local MOSS = "#2C3A22"
local FOREST_BROADLEAF = {
	v("grass_tree_01", 3, 0.95, 1.1, nil, DARK),
	v("grass_tree_02", 3, 0.95, 1.1, nil, MOSS),
	v("grass_tree_04", 3, 0.95, 1.1, nil, DARK),
	v("grass_tree_19", 2, 0.9, 1.05, nil, MOSS),
}
local FOREST_CONIFER = {
	v("grass_tree_08", 3, 0.95, 1.15, nil, DARK),
	v("grass_tree_10", 3, 0.95, 1.15, nil, DARK),
	v("grass_tree_11", 2, 0.95, 1.1, nil, MOSS),
	v("grass_tree_12", 2, 0.9, 1.05, nil, DARK),
}
-- W12: the city's broadleaf trees (gardens, squares): the Meadows' oaks a size smaller
local CITY_BROADLEAF = {
	v("grass_tree_01", 1, 0.7, 0.8, nil, OAK),
	v("grass_tree_02", 1, 0.7, 0.8, nil, OAK),
	v("grass_tree_05", 1, 0.7, 0.8, nil, OAK),
	v("grass_tree_13", 1, 0.7, 0.8, nil, OAK),
}
-- 2026-12-23 (miasto R21, art/zespol/miasto/drzewa-miejskie v3): the trees and bushes inside the city's walls (the
-- `town` lists: the gardens' slots, which carry their `room`); the farmland and the forest outside keep the `city`
-- lists. The foot of the trunk stands on the slot (`anchor`, `sink`). The wide oak (_01) only 6 studs off a building, the
-- narrow one (_02) elsewhere. The model before stands there until the new one is imported.
local function townTree(
	model: string,
	weight: number,
	scale: { number },
	sink: number,
	anchor: { number },
	reach: number,
	before: Variant,
	minRoom: number?
): Variant
	return {
		model = model,
		weight = weight,
		scale = scale,
		yaw = true,
		sink = sink,
		anchor = anchor,
		reach = reach,
		minRoom = minRoom,
		fallback = before,
	}
end
-- W17: the same rocks in rust and basalt for the Ashen Wastes (pustkowia.md 1.8)
local function painted(variant: Variant, color: string, material: string): Variant
	local out = table.clone(variant)
	out.paint = { color = color, material = material }
	return out
end
local ROCKS = {
	v("common_rock_01", 2, 0.9, 1.15, 0.15),
	v("common_rock_02", 2, 0.9, 1.15, 0.15),
	v("common_rock_03", 2, 0.9, 1.15, 0.15),
	v("common_rock_04", 2, 0.9, 1.15, 0.15),
	v("common_rock_05", 1, 0.9, 1.15, 0.15),
	v("common_rock_06", 1, 0.9, 1.15, 0.15),
}

local COTTAGE = blenderHouse({
	model = "city_cottage_lt_01",
	before = "city_cottage_02",
	foot = { 8, 12, 12.98 },
	door = 0.45,
	half = 1.3,
	anchor = { 0.02, 0.03 },
	stretch = 1.2,
	fallback = house("city_cottage_01", 4, 1),
})
local WORKSHOP = blenderHouse({
	model = "city_workshop_lt_01",
	before = "city_workshop_02",
	foot = { 16, 16, 14.99 },
	door = 3.7,
	half = 3.2,
	anchor = { 0, 0.01 },
	stretch = 1.2,
	fallback = house("city_workshop_01", 8, 1),
})
-- miasto R29 (2026-12-24, art miasto.chaty-warianty v3): three more houses for the village streets, so a street is not one
-- cottage repeated. Until a model is imported the house of its kind above stands. `foot` is as wide as the eaves.
local function another(
	house_: Variant,
	model: string,
	foot: { number },
	door: number,
	half: number,
	anchor: { number }
): Variant
	local out = table.clone(house_)
	out.model = model
	out.foot = foot
	out.door = { door / foot[1], half / foot[1] }
	out.anchor = anchor
	out.stretch = 1.15
	out.fallback = house_
	return out
end
local COTTAGES = {
	COTTAGE,
	another(COTTAGE, "city_cottage_03", { 11.2, 11.1, 16.12 }, -3.2, 1.34, { 0.33, -0.64 }),
	another(COTTAGE, "city_cottage_04", { 14, 11.1, 13.12 }, 1.48, 1.34, { 0.27, -0.21 }),
}
local WORKSHOPS = {
	WORKSHOP,
	another(WORKSHOP, "city_workshop_03", { 15.4, 12.4, 15.12 }, -2.9, 2.85, { 0, 0.21 }),
}
local PATRICIAN = blenderHouse({
	model = "city_patrician_lt_01",
	before = "city_patrician_01",
	-- 2026-12-22 (R15 audit): 17.5, not the ground floor's 16: the jettied storeys and the eaves (17.84 wide) went into the next
	-- patrician house's in the closed rows
	foot = { 17.5, 20, 38.45 },
	door = 0,
	half = 2.7,
	anchor = { 0, -0.59 },
	stretch = 1.3,
	fallback = house("city_house_04", 8, 1),
})
-- the entrance at the foot of the round tower on the model's front-right corner (Blender (5.2, -5.2))
local function corner(turn: number): Variant
	return blenderHouse({
		model = "city_corner_lt_01",
		before = "city_corner_01",
		foot = { 14, 14, 31.9 },
		door = 5.2,
		half = 2.1,
		anchor = { -0.98, -0.79 },
		turn = turn,
		stretch = 1.1,
		fallback = house("city_house_02", 6, 0),
	})
end

-- Slot keys of the generators (W02 inventory: docs/wyglad/SESJE-W.md "W02"). Sizes are the generators' own props at
-- slot scale 1; the trees about a third taller, so their slimmer crowns are as wide as the old ball crowns (W02
-- screenshots).
-- 2026-12-08: a bridge model's deck top over its foot (the piles / the abutments under it), as built
-- (tools/kit/build_props.py)
-- 2026-12-09: a server-placed kit model collides by itself, its hidden shell pieces not built (Logic/KitCollision): a
-- whole house's model differs from the generator's house (one model for every floor count), the Blender post mill
-- stands on a stone mound where the generator's mill was an open trestle (walked through). These slot key prefixes
-- keep the generator's hidden pieces instead (inside the model's box): a tree's crown must not hold a player, a town
-- wall's and a bridge's walkway is the generator's.
-- Walk-through landmarks (a gate, a ribcage, a frozen fall) keep theirs too, so their openings stay open.
Kit.KEEP_PIECES = table.freeze({
	"tree:",
	"under:",
	"wall:",
	"retain:", -- miasto R18: a terrace's retaining wall and its corner post (the generator's plain box)
	"cliff:", -- miasto R22: the castle rock's modules (their run's own plain boxes collide)
	"ramp:", -- miasto R19: a ramp's paving, posts and balustrades, a stairs' steps and cheeks (the generator's boxes)
	"prop:woodBridge",
	"prop:stoneBridge",
	"prop:stall", -- miasto R05: only the counter and the posts collide (the generator's), not the goods and awnings
	"prop:fill", -- miasto R10: the fillers' solid bodies (a well, a cart, a coop) are the generator's simple boxes
	"prop:floor", -- miasto R37: the Rynek's stone inlays, 0.15 over the cobbles: nothing to trip on
	"prop:flag", -- miasto R29: a street flag's plinth and mast (the generator's), not its cloth
	"prop:quay", -- miasto R11: a pier's deck, a stairs' ramp, a barge's hull, a crane's post (the generator's boxes)
	"prop:green", -- miasto R11: a hedge's body, a tree's trunk, a compost bin (the generator's boxes)
	"prop:grave", -- miasto R20: the graveyard's wall, gate piers, buildings, headstones, fences (the generator's boxes)
	"prop:fameHall", -- miasto R21: the pavilion's floor, posts, wall and plinths (the generator's boxes)
	"prop:plazaPlanter", -- miasto R21: a planter's bench, bowl and trunk (the generator's)
	"prop:street", -- miasto R13: a well's curb, a signpost's post, a trough, a cart's box (the generator's boxes)
	"prop:door", -- miasto R31: the sets by the houses' doors (TownGen/Doors: a box each)
	"outside:barn", -- miasto R22: a barn's walls and roof (the generator's), not its ladder and hay
	"prop:forgeWheel", -- miasto R22: the wheel's stone pier alone (the generator's box)
	"prop:boulder", -- miasto R23: tilted boxes on the stones (Logic/TownGen/Props BOULDER_BOXES)
	"outside:drawbridge", -- miasto R21: a gate's drawbridge (the generator's deck, ramps, low walls and posts)
	"landmark:meadowsGate",
	"landmark:ribcage",
	"landmark:frozenFalls",
}) :: { string }

-- 2026-12-23 (miasto-plynnosc): the city's kit slots small enough (3 studs over the ground or less, or a thin post) for
-- the client to build only within Config.TownNearRadius instead of Config.TownDetailRadius (TownGen.all gives them
-- the "near" level; other maps' slots of the same key keep the detail level).
Kit.NEAR = table.freeze({
	["under:wildflowers"] = true,
	["prop:fencePost"] = true,
	["prop:fenceRail"] = true,
	["prop:fenceRailB"] = true,
	["prop:fencePicket"] = true,
	["prop:fencePicketB"] = true,
	["prop:fenceWattle"] = true,
	["prop:fenceWattleB"] = true,
	["prop:graveA"] = true,
	["prop:graveB"] = true,
	["prop:graveC"] = true,
	["prop:graveD"] = true,
	["prop:graveE"] = true,
	["prop:graveFence"] = true,
	["prop:greenBeds"] = true,
	["prop:greenFlowerbed"] = true,
	["prop:greenHerbbed"] = true,
	["prop:greenCompost"] = true,
	["prop:edgeTuftA"] = true,
	["prop:doorBench"] = true,
	["prop:doorWood"] = true,
	["prop:doorPots"] = true,
	["prop:doorBarrel"] = true,
	["prop:doorCrates"] = true,
	["prop:waresCloth"] = true,
	["prop:waresVeg"] = true,
	["prop:waresPottery"] = true,
	["prop:waresSpices"] = true,
	["prop:edgeTuftB"] = true,
	["prop:edgeTuftC"] = true,
	["prop:barrel"] = true,
	["prop:crate"] = true,
	["prop:woodpile"] = true,
	["prop:bench"] = true,
	["prop:streetBench"] = true,
	["prop:streetTrough"] = true,
	["prop:anvil"] = true,
	["prop:grindstone"] = true,
	["prop:quenchTub"] = true,
	["prop:quiver"] = true,
	["prop:reeds"] = true,
	["prop:lilies"] = true,
}) :: { [string]: boolean }

-- 2026-12-23 (miasto R22): the meshes of a slot's model the client turns round the Build's "wheelAxle" piece
-- (Util/BlueprintBuild, TownFxController), by the start of their names; and the see-through meshes of the kit models
-- (Util/KitAssets)
Kit.SPIN = table.freeze({ ["prop:forgeWheel"] = "gos_kolo_" }) :: { [string]: string }
Kit.TRANSPARENT = table.freeze({ gos_podpora_woda = 0.35, gos_kociol_szklo = 0.3 }) :: { [string]: number }

Kit.BRIDGE_DECK = table.freeze({ ["prop:woodBridge"] = 7.5, ["prop:stoneBridge"] = 6 }) :: { [string]: number }

-- 2027-01-01 (lagi): the variant with its meshes of one material joined (tools/kit/merge_meshes.py: city_wall_lt_03 of
-- city_wall_03), a third of the draw calls; the variant itself stands until that model is imported.
local function joined(variant: Variant): Variant
	local out = table.clone(variant)
	out.model = string.gsub(variant.model, "_(%d+)$", "_lt_%1")
	out.fallback = variant
	return out
end

-- 2026-12-16 (miasto R05): the market stalls of the Blender set (art/zespol/miasto/stragany v03_b, all 10 x 5 at the
-- base, 16.13 high with the posts' feet 1.5 under the ground; anchor: the middle of the base off the box centre).
local function stall(model: string): Entry
	return {
		fit = "height",
		size = 16.13,
		city = {
			joined({
				model = model,
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 0.093,
				anchor = { 1.19, -1.86 },
			}),
		},
	}
end

local function market(model: string, height: number, anchor: { number }, sink: number?): Entry
	return {
		fit = "height",
		size = height,
		default = {
			{ model = model, weight = 1, scale = { 1, 1 }, yaw = false, turn = 180, sink = sink, anchor = anchor },
		},
	}
end

-- miasto R17 (2026-12-23): a piece of the town wall. Its box is city_wall_02's, which stands in until the model is
-- imported. span: the stone runs 16 of the box's 16.8 (footing rocks and parapet lips past its ends, art budzet_v2.txt)
local function wallPiece(model: string, weight: number): Variant
	local function piece(name: string): Variant
		return { model = name, weight = weight, scale = { 1, 1 }, yaw = false, sink = 0.103, span = 16 / 16.8 }
	end
	local out = piece(model)
	out.fallback = piece("city_wall_02")
	return joined(out)
end

-- 2026-12-23 (miasto R18, art/zespol/miasto/mur-oporowy v3): a terrace's retaining wall `height` studs high over its
-- z 0 (1.5 more under it), stretched to its length (Logic/TownGen/Structures retaining; the slot's scale is its height
-- with the coping); `anchor` the wall's axis off its box's middle. Its front (Blender -Y) is the template's +Z: a half
-- turn puts it on the slot's -Z, the low side. The generator's boxes stand until it is imported. A corner post stands
-- 0.08 over the coping and is never stretched.
local function retain(model: string, height: number, anchor: number, post: boolean?): Entry
	local box = height + (if post then 1.58 else 1.5)
	return {
		fit = "height",
		size = box / height,
		city = {
			{
				model = model,
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 1.5 / box,
				span = if post then nil else 1,
				anchor = { 0, anchor },
			},
		},
	}
end

-- 2026-12-23 (miasto R22, art/zespol/miasto/skala-zamkowa v3): a module of the castle rock's cliffs (Logic/TownGen/
-- Structures cliffRuns), 1:1 in height, `height` its box, 1.5 of it under its z 0, 12 long and stretched to its share of
-- the run; the front (Blender -Y) to the slot's -Z, `anchor` the run's axis off the box's middle.
local function cliff(model: string, height: number, anchor: { number }, span: number?): Entry
	return {
		fit = "height",
		size = height,
		city = {
			{
				model = model,
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 1.5 / height,
				span = span,
				anchor = anchor,
			},
		},
	}
end

-- 2026-12-23 (miasto R19, art/zespol/miasto/zejscia v3): a piece of a ramp or a stairs, 1:1 (`height` of its box with
-- the import's marker cube, which reaches 1 over z 0; `under` of it below z 0), its pivot `anchor` off the box's
-- middle. The slot's +X is uphill (Logic/TownGen/Structures ramps): the balustrades climb along +X, the stairs, the
-- paving and the sill along Blender +Y (`turn` -90).
local function way(model: string, height: number, under: number, anchor: { number }, turn: number?): Entry
	return {
		fit = "height",
		size = height,
		city = {
			{
				model = model,
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = turn,
				sink = under / height,
				anchor = anchor,
			},
		},
	}
end

-- 2026-12-23 (miasto R20, art/zespol/miasto/cmentarz v5): a piece of the graveyard (Logic/TownGen/Graveyard), 1:1, its
-- pivot (the middle of its foot) on the slot's foot, its front (Blender -Y) to the slot's +Z; `height` its box, `sink`
-- the part of it under the ground, `anchor` the pivot off the box's middle.
local function grave(model: string, height: number, sink: number, anchor: { number }, span: number?): Entry
	return {
		fit = "height",
		size = height,
		city = {
			{ model = model, weight = 1, scale = { 1, 1 }, yaw = false, sink = sink, span = span, anchor = anchor },
		},
	}
end

-- 2026-12-18 (miasto R10, art/zespol/miasto/zapelniacze v3): the city's little scenes in gardens, yards and the
-- outskirts (Data/Town city `fillers`, Logic/TownGen/Fillers), 1:1 (the model's height incl. what stands in the
-- ground), each on its own ground patch of at most 12 x 12; front (Blender -Y) to the slot's -Z, the pivot (the
-- middle of the base) on the slot's foot. Only the generator's simple pieces collide (Kit.KEEP_PIECES "prop:fill").
-- `before`: the model that stands there until `model` is imported (miasto-lzejsze: the cheaper ones, same box)
local function filler(model: string, height: number, anchor: { number }, sink: number, before: string?): Entry
	local function variant(name: string): Variant
		return { model = name, weight = 1, scale = { 1, 1 }, yaw = false, turn = 180, sink = sink, anchor = anchor }
	end
	local only = variant(model)
	if before then
		only.fallback = variant(before)
	end
	return {
		fit = "height",
		size = height,
		city = { only },
	}
end

-- 2026-12-23 (miasto-lzejsze, art/zespol/miasto/lzejsze): the street lamp with 40% fewer triangles, the same box and look;
-- the model of R03 (latarnia v1) stands until it is imported.
local function streetLamp(anchor: { number }): Variant
	local function lamp(model: string): Variant
		return { model = model, weight = 1, scale = { 1, 1 }, yaw = false, anchor = anchor }
	end
	local out = lamp("city_streetlamp_lt_01")
	out.fallback = lamp("city_streetlamp_01")
	return out
end

-- 2026-12-23 (miasto R23, art/zespol/miasto/podworka v3): the city's own fence, cart, woodpile and haystack: its list beside
-- `default`, the older Blender prop, which the other maps keep and which stands in the city until the new one is
-- imported (the same box, so the same fit and stretch).
local function yard(model: string, before: Variant): { Variant }
	local out = table.clone(before)
	out.model = model
	out.fallback = before
	return { out }
end
-- miasto R23 (kwiaty-glazy v3): a clump of the city's meadows; `before` = the clump of the plant pack until its import
local function clump(
	model: string,
	weight: number,
	scale: { number },
	sink: number,
	anchor: { number },
	before: Variant
): Variant
	return {
		model = model,
		weight = weight,
		scale = scale,
		yaw = true,
		sink = sink,
		anchor = anchor,
		fallback = before,
	}
end

-- 2026-12-23 (miasto R24, art/zespol/miasto/pola-uprawy and pola-granice v3): a module of the fields outside the walls
-- (Logic/FarmBuild), 1:1 at slot scale 1: `height` its box, `sink` the share of it under its z 0, `anchor` its pivot off
-- the box's middle, `pitch` the studs it covers along the slot's X out of its box's `long`. No `default`: the generator's
-- slabs stay on every other map, and in the city until the import.
local function field(
	model: string,
	height: number,
	sink: number,
	anchor: { number },
	pitch: number?,
	long: number?,
	colors: { [string]: string }?
): Entry
	return {
		fit = "height",
		size = height,
		city = {
			{
				model = model,
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 0,
				sink = sink,
				anchor = anchor,
				span = if pitch and long then pitch / long else nil,
				colors = colors,
			},
		},
	}
end

-- The standing grain: two modules in turn, one colour of the stalks (a fifth darker than Logic/Farmland.CROPS `c`) and one of
-- the ears (its `top`) per crop.
local GRAIN: { [string]: { lan: string, klosy: string } } = {
	wheat = { lan = "#9E7D3A", klosy = "#DDB860" },
	rye = { lan = "#8B774D", klosy = "#C9B07A" },
	barley = { lan = "#A4945D", klosy = "#E2D08E" },
	oats = { lan = "#828046", klosy = "#B9B46C" },
}

-- the kinds of the plan's fillers (docs/miasto/tools/extras.py FILLERS) and their models
Kit.fillerModel = table.freeze({
	well = "city_fill_studnia",
	washing = "city_fill_pranie",
	woodpile = "city_fill_drewno",
	garden = "city_fill_ogrodek",
	hayCart = "city_fill_woz",
	dovecote = "city_fill_golebnik",
	workshop = "city_fill_warsztat",
	henhouse = "city_fill_kurnik",
}) :: { [string]: string }

-- 2026-12-22 (miasto R11, owner 100/100): the quay sets of art/zespol/miasto/nabrzeze v7 (Data/Town city `quays`,
-- Logic/TownGen/Quays) and the gardens' greens of art/zespol/miasto/ogrody v5 (city `greens`, Logic/TownGen/Greens), 1:1
-- like the fillers: front (Blender -Y) to the slot's -Z (the water, a green's street), the pivot on the slot's foot
-- (the pier, the stairs and the barge: the water level; the crane, the bollards and the greens: the ground), `anchor`
-- the pivot off the box's middle, `sink` the part of the box under it (piles, the stairs' wet step, the hull).
Kit.quayModel = table.freeze({
	pier = "city_quay_pier_01",
	stairs = "city_quay_stairs_01",
	barge = "city_quay_barge_01",
	crane = "city_quay_crane_01",
	bollards = "city_quay_bollards_01",
}) :: { [string]: string }
Kit.greenModel = table.freeze({
	hedge = "city_garden_hedge_lt_01",
	flowerbed = "city_garden_flowerbed_01",
	pergola = "city_garden_pergola_01",
	appletree = "city_garden_appletree_01",
	beds = "city_garden_beds_01",
	compost = "city_garden_compost_01",
}) :: { [string]: string }

-- 2026-12-16 (miasto R05): the kind of a market stall (Data/Town city `stalls` id -> "prop:stall<Kind>" slot); an id
-- not listed takes its own word ("stall_herbs" -> herbs) when such a slot exists, else the generator's stall alone
Kit.stallKind = table.freeze({
	stall_bread = "Bread",
	stall_cloth = "Cloth",
	stall_pottery = "Pottery",
	stall_fish = "Fish",
	stall_herbs = "Herbs",
	stall_merchant = "General",
	stall_backpacker = "General",
	stall_general = "General",
}) :: { [string]: string }

-- 2026-12-22 (miasto R14, art/zespol/miasto/szyldy v3, owner 100/100): the carved sign on the ridge of the stall of a
-- vendor (Data/Town city `stalls` id -> "prop:stallSign<Kind>"): Bogdan's purse, Hilda's backpack, Bazyli the barber's
-- mirror and shears (the cloth stall), Jagna's fish (Logic/TownGen/Props).
Kit.stallSign = table.freeze({
	stall_merchant = "Purse",
	stall_backpacker = "Backpack",
	stall_cloth = "Barber",
	stall_fish = "Fish",
}) :: { [string]: string }
-- the ridge's apex of the Blender stalls (stragany v03_b: the canvas' top at Blender z 11.85 over the base's middle) in
-- the stall's frame, 0.25 lower: the art's saddle feet are cut for a gentler roof, so the sill sits in the canvas
Kit.STALL_RIDGE = 11.6

Kit.slots = {
	["tree:oak"] = {
		fit = "height",
		size = 17,
		grass = BROADLEAF,
		city = CITY_BROADLEAF,
		town = {
			townTree("city_tree_oak_01", 3, { 0.73, 0.84 }, 0.038, { 0.11, 0.16 }, 8.08, CITY_BROADLEAF[1], 6),
			townTree("city_tree_oak_02", 2, { 0.82, 0.94 }, 0.034, { 0.11, -0.07 }, 6.19, CITY_BROADLEAF[3]),
		},
	},
	["tree:birch"] = {
		fit = "height",
		size = 19,
		grass = { v("grass_tree_16", 3, 0.95, 1.1, nil, BIRCH), v("grass_tree_07", 2, 0.95, 1.05, nil, BIRCH) },
		city = { v("grass_tree_16", 1, 0.7, 0.8, nil, BIRCH) },
		town = {
			townTree(
				"city_tree_birch_01",
				1,
				{ 0.65, 0.74 },
				0.038,
				{ -0.06, -0.11 },
				5.35,
				v("grass_tree_16", 1, 0.7, 0.8, nil, BIRCH)
			),
		},
	},
	["tree:willow"] = {
		fit = "height",
		size = 15,
		grass = { v("grass_tree_06", 1, 0.95, 1.05, nil, BIRCH), v("grass_tree_03", 1, 0.95, 1.05, nil, BIRCH) },
		city = { v("grass_tree_06", 1, 0.75, 0.85, nil, BIRCH) },
		town = {
			townTree(
				"city_tree_willow_01",
				1,
				{ 0.74, 0.85 },
				0.042,
				{ 0.07, -1.22 },
				7.29,
				v("grass_tree_06", 1, 0.75, 0.85, nil, BIRCH)
			),
		},
	},
	["tree:pine"] = { fit = "height", size = 24, grass = SPRUCE, city = SPRUCE },
	-- 2026-12-25 (laki-wyglad): `grass` too, the Meadows' lands plant them (they stood as the generator's green balls)
	-- W15: the Duskwood's species (WorldGen/Flora): gnarled oaks and dark pines, the giant oaks, moss willows by water
	["tree:gnarledOak"] = { fit = "height", size = 17, grass = BROADLEAF, forest = FOREST_BROADLEAF },
	["tree:darkPine"] = { fit = "height", size = 24, grass = SPRUCE, forest = FOREST_CONIFER },
	["tree:giantOak"] = {
		fit = "height",
		size = 22,
		grass = { v("grass_tree_19", 2, 0.95, 1.05, nil, OAK), v("grass_tree_15", 1, 1, 1.1, nil, OAK) },
		forest = { v("grass_tree_19", 2, 1.1, 1.25, nil, MOSS), v("grass_tree_15", 1, 1.15, 1.3, nil, DARK) },
	},
	-- W19: Frostpeak's pines: the Yasu conifers under a pale, frosted green (bor.md-like rule, szczyty.md)
	["tree:snowPine"] = {
		fit = "height",
		size = 20,
		snow = {
			v("grass_tree_08", 3, 0.95, 1.15, nil, "#7E9690"),
			v("grass_tree_10", 3, 0.95, 1.15, nil, "#6F8A82"),
			v("grass_tree_11", 2, 0.9, 1.1, nil, "#8AA19A"),
			v("grass_tree_12", 2, 0.9, 1.05, nil, "#7A928B"),
		},
	},
	["tree:mossWillow"] = {
		fit = "height",
		size = 13,
		grass = { v("grass_tree_06", 1, 0.95, 1.05, nil, BIRCH), v("grass_tree_03", 1, 0.95, 1.05, nil, BIRCH) },
		forest = { v("grass_tree_06", 1, 0.95, 1.05, nil, MOSS), v("grass_tree_03", 1, 0.95, 1.05, nil, MOSS) },
	},
	["under:bush"] = {
		fit = "height",
		size = 3.2,
		grass = {
			v("grass_bush_01", 1, 0.85, 1.15, nil, OAK),
			v("grass_bush_02", 1, 0.85, 1.15, nil, OAK),
			v("grass_bush_03", 1, 0.85, 1.15, nil, OAK),
		},
		-- 2026-12-16 (Studio: grass cubes on the city's meadows): the city's meadows and fallow fields (TownGen)
		city = {
			v("grass_bush_01", 1, 0.8, 1.05, nil, OAK),
			v("grass_bush_03", 1, 0.8, 1.05, nil, OAK),
		},
		town = {
			townTree(
				"city_bush_01",
				3,
				{ 0.72, 0.83 },
				0.04,
				{ 0.08, 0.23 },
				3.06,
				v("grass_bush_01", 1, 0.8, 1.05, nil, OAK)
			),
			townTree(
				"city_bush_02",
				1,
				{ 0.67, 0.77 },
				0.026,
				{ -0.18, 0.15 },
				3.18,
				v("grass_bush_03", 1, 0.8, 1.05, nil, OAK)
			),
		},
	},
	["under:sapling"] = {
		fit = "height",
		size = 5.5,
		grass = { v("grass_tree_14", 1, 0.85, 1.1, nil, OAK), v("grass_tree_12", 1, 0.85, 1.05, nil, PINE) },
		forest = { v("grass_tree_14", 1, 0.85, 1.1, nil, DARK), v("grass_tree_12", 1, 0.85, 1.05, nil, DARK) },
	},
	-- W28: the junipers of the Wolf Hills and the ravine were the generator's green ellipsoids on the Meadows (no
	-- model); now the small Yasu conifers under the pine green, a size smaller than the saplings
	["under:juniper"] = {
		fit = "height",
		size = 5,
		grass = { v("grass_tree_12", 2, 0.8, 1.05, nil, PINE), v("grass_tree_11", 1, 0.75, 0.95, nil, PINE) },
	},
	-- W15: the Duskwood's berry bushes and brambles: the Yasu bushes under dark leaves
	["under:berryBush"] = {
		fit = "height",
		size = 3.2,
		forest = { v("grass_bush_01", 1, 0.85, 1.15, nil, MOSS), v("grass_bush_02", 1, 0.85, 1.15, nil, DARK) },
	},
	["under:bramble"] = {
		fit = "height",
		size = 3,
		forest = { v("grass_bush_03", 1, 0.8, 1.1, nil, DARK), v("grass_bush_02", 1, 0.8, 1.1, nil, MOSS) },
	},
	["rock"] = {
		fit = "width",
		size = 1.25,
		grass = ROCKS,
		-- W15 / W19: the Duskwood keeps the grey-blue rock, Frostpeak takes a pale slate (2026-12-25: paler, the dark ones read as litter on the snow)
		forest = ROCKS,
		snow = {
			painted(ROCKS[1], "#A3ACB6", "Slate"),
			painted(ROCKS[2], "#929CA7", "Slate"),
			painted(ROCKS[3], "#B0B8C0", "Rock"),
			painted(ROCKS[4], "#8A949F", "Slate"),
			painted(ROCKS[5], "#A0A9B1", "Rock"),
			painted(ROCKS[6], "#97A1AB", "Slate"),
		},
		desert = {
			painted(ROCKS[1], "#7A4630", "Sandstone"),
			painted(ROCKS[2], "#5A3426", "Basalt"),
			painted(ROCKS[3], "#8A5A3A", "Sandstone"),
			painted(ROCKS[4], "#3E302C", "Basalt"),
			painted(ROCKS[5], "#6E3E2A", "Rock"),
			painted(ROCKS[6], "#4A3A34", "Basalt"),
		},
	},
	-- W12: the city's gardens, orchards and the cemetery yews (TownGen Parts.tree, a little smaller than in the wild)
	["tree:apple"] = {
		fit = "height",
		size = 9,
		grass = { v("grass_tree_14", 2, 0.9, 1.1, nil, BIRCH), v("grass_tree_03", 1, 0.65, 0.75, nil, BIRCH) }, -- 2026-12-25
		city = { v("grass_tree_14", 2, 0.9, 1.1, nil, BIRCH), v("grass_tree_03", 1, 0.65, 0.75, nil, BIRCH) },
		town = {
			townTree(
				"city_tree_apple_01",
				1,
				{ 0.94, 1.08 },
				0.055,
				{ -0.14, 0.3 },
				3.81,
				v("grass_tree_14", 1, 0.9, 1.1, nil, BIRCH)
			),
		},
	},
	["tree:yew"] = {
		fit = "height",
		size = 15,
		city = { v("grass_tree_12", 1, 0.95, 1.05, nil, PINE), v("grass_tree_08", 1, 0.85, 0.95, nil, PINE) },
	},
	-- W12: landmarks from Tripo (docs/wyglad/mapy/miasto.md A2): the Mage Tower and the Lady with the Thorn
	["landmark:mageTower"] = { fit = "height", size = 48, city = { fixed("city_landmark_01", 0) } },
	["landmark:fountainStatue"] = { fit = "height", size = 6.5, city = { fixed("city_statue_01", 180) } },
	-- W12 (owner's Tripo models, 2026-10-18): the street lamp, the draw well (city, Meadows farms, villages) and the
	-- fruit stand in place of the bread stall on the market
	-- 2026-12-16 (miasto R03, art/zespol/miasto/latarnia v1): the Blender street lamp, its arm to +X like the
	-- generator's; its box centre is 0.68 off the post, the post stands on the slot (the generator's post)
	["prop:lamp"] = {
		fit = "height",
		size = 9,
		default = { streetLamp({ -0.68, 0 }) },
	},
	["prop:well"] = { fit = "height", size = 7.6, default = { v("common_well_01", 1, 0.95, 1.05) } },
	-- 2026-12-16 (miasto R05, art/zespol/miasto/stragany v03_b): one Blender stall per kind of goods (Kit.stallKind)
	-- in place of the Tripo fruit stand on the bread stall; 1:1 (16.13 from the posts' feet 1.5 under the ground),
	-- the front (counter) to the generator's -Z (half turn), the middle of its 10 x 5 base on the stall's spot (its box
	-- reaches past it to the sign's arm). Without the model the generator's stall stays.
	["prop:stallBread"] = stall("city_stall_bread_01"),
	["prop:stallCloth"] = stall("city_stall_cloth_01"),
	["prop:stallPottery"] = stall("city_stall_pottery_01"),
	["prop:stallFish"] = stall("city_stall_fish_01"),
	["prop:stallHerbs"] = stall("city_stall_herbs_01"),
	["prop:stallGeneral"] = stall("city_stall_general_01"),
	-- the market props of the same set (TownGen/Props.marketProp), 1:1, the middle of each base on the slot, the
	-- front of the model (Blender -Y) to the slot's -Z
	["prop:marketCart"] = market("city_market_cart_01", 5.07, { 1.85, 0 }),
	["prop:marketBarrels"] = market("city_market_barrels_01", 2.87, { -0.93, 0.2 }),
	["prop:marketCrates"] = market("city_market_crates_01", 4.2, { -0.7, -0.55 }),
	["prop:marketAppleBasket"] = market("city_market_applebasket_01", 1.87, { -0.4, -0.1 }),
	["prop:marketBasketRack"] = market("city_market_basketrack_01", 5.68, { -0.27, 0.27 }),
	["prop:marketPriceBoard"] = market("city_market_priceboard_01", 3.93, { 0, 0 }),
	["prop:marketWell"] = market("city_market_well_01", 7.77, { -1.72, 0 }, 0.129),
	["prop:marketTable"] = market("city_market_table_01", 8.25, { 0, 0 }, 0.061),
	-- 2026-12-18 (miasto R10): the fillers (Kit.fillerModel), slot key "prop:fill" .. the kind with a capital
	["prop:fillWell"] = filler("city_fill_studnia", 7.57, { 0.27, -0.59 }, 0.044),
	["prop:fillWashing"] = filler("city_fill_pranie", 6.82, { -0.08, 0.06 }, 0.003),
	["prop:fillWoodpile"] = filler("city_fill_drewno", 5.08, { -0.1, -0.34 }, 0.018),
	["prop:fillGarden"] = filler("city_fill_ogrodek", 6.19, { -0.04, -0.33 }, 0.002),
	["prop:fillHayCart"] = filler("city_fill_woz", 5.57, { 0.31, 0.01 }, 0.04),
	["prop:fillDovecote"] = filler("city_fill_golebnik", 12.74, { 0.28, 0.23 }, 0.006),
	["prop:fillWorkshop"] = filler("city_fill_warsztat", 5.79, { 0.25, -0.25 }, 0.032),
	["prop:fillHenhouse"] = filler("city_fill_kurnik", 5.73, { 0.32, -0.04 }, 0.009),
	-- 2026-12-22 (miasto R11): the quay sets' parts (Kit.quayModel, slot "prop:quay" .. the part with a capital)
	["prop:quayPier"] = filler("city_quay_pier_01", 9.205, { -0.068, 1.14 }, 0.2179),
	["prop:quayStairs"] = filler("city_quay_stairs_01", 9.319, { 0, 0.229 }, 0.2361),
	["prop:quayBarge"] = filler("city_quay_barge_01", 3.168, { 0, 0.345 }, 0.142),
	["prop:quayCrane"] = filler("city_quay_crane_01", 13.506, { -0.048, -2.201 }, 0.0026),
	["prop:quayBollards"] = filler("city_quay_bollards_01", 2.509, { 0, -0.213 }, 0.3782),
	-- the gardens' greens (Kit.greenModel, slot "prop:green" .. the kind with a capital); a hedge per 8-stud module
	["prop:greenHedge"] = filler("city_garden_hedge_lt_01", 3, { 0, -0.028 }, 0.055, "city_garden_hedge_01"),
	["prop:greenFlowerbed"] = filler("city_garden_flowerbed_01", 4.562, { -0.01, 0.008 }, 0),
	["prop:greenPergola"] = filler("city_garden_pergola_01", 7.268, { -0.125, -0.19 }, 0),
	["prop:greenAppletree"] = filler("city_garden_appletree_01", 9.033, { -0.117, -0.153 }, 0),
	["prop:greenBeds"] = filler("city_garden_beds_01", 3.573, { 0.099, 0.029 }, 0),
	-- 2026-12-23 (miasto R22, art/zespol/miasto/ogrody-zamkowe v3): what stands in the formal gardens, the vineyards and
	-- the herb gardens (Logic/TownGen/Parterre), a vine row per module of about 6 studs
	["prop:greenTopiaryDouble"] = filler("city_topiary_double_01", 4.864, { 0, 0 }, 0.0621),
	["prop:greenTopiaryCone"] = filler("city_topiary_cone_01", 4.624, { 0.006, -0.008 }, 0.0657),
	["prop:greenSundial"] = filler("city_sundial_01", 3.129, { 0, 0.005 }, 0.0968),
	["prop:greenStag"] = filler("city_stag_01", 5.57, { 0.005, -0.012 }, 0.0544),
	["prop:greenVinerow"] = filler("city_vinerow_01", 4.122, { 0, -0.015 }, 0.0733),
	["prop:greenHerbbed"] = filler("city_herbbed_01", 1.828, { -0.012, 0.008 }, 0.1313),
	["prop:greenCompost"] = filler("city_garden_compost_01", 3.47, { -0.091, -0.091 }, 0),
	-- 2026-12-22 (miasto R13, art/zespol/miasto/meble-ulic v3, owner 100/100): the street furniture (Data/Town
	-- `furniture`, Logic/TownGen/Furniture), 1:1 like the greens: its height, the pivot (the middle of its base on the
	-- ground) off its box's middle and the part of its box under the ground
	["prop:fameHall"] = filler("city_fame_03", 22.75, { 0, -4.79 }, 0), -- miasto R21, rynek-dodatki v3 (as the next two)
	["prop:plazaPlanterA"] = filler("city_planter_a_03", 8.453, { 0, 0 }, 0),
	-- miasto R29 (choragwie-uliczne v3): the four classes' street flags, the mast on the slot's foot
	["prop:flagWarrior"] = filler("city_flag_warrior_01", 18.15, { -1.16, 0 }, 0.022),
	["prop:flagHunter"] = filler("city_flag_hunter_01", 18.15, { -1.16, 0 }, 0.022),
	["prop:flagMage"] = filler("city_flag_mage_01", 18.15, { -1.16, 0 }, 0.022),
	["prop:flagCleric"] = filler("city_flag_cleric_01", 18.15, { -1.16, 0 }, 0.022),
	-- miasto R30 (zielen-miejska v1): grass and loose stones on the paving's edge (Logic/TownEdges), stones to the street
	["prop:edgeTuftA"] = filler("city_edge_tuft_01", 1.38, { -0.026, -0.081 }, 0.217),
	["prop:edgeTuftB"] = filler("city_edge_tuft_02", 1.38, { 0.09, -0.04 }, 0.217),
	["prop:edgeTuftC"] = filler("city_edge_tuft_03", 1.38, { -0.208, -0.076 }, 0.217),
	["prop:plazaPlanterB"] = filler("city_planter_b_03", 8.3, { 0, 0 }, 0),
	-- miasto R22 (gospodarstwo v3): the Forge's water wheel with its pier, trestle and chute, z 0 the water's level
	["prop:forgeWheel"] = filler("city_forgewheel_01", 18.004, { -0.76, -0.208 }, 0.2279),
	-- miasto R23 (kwiaty-glazy v3): the pond's boulders (Logic/TownGen/Props), the reeds and lilies along the low banks
	-- (Logic/TownGen/Shore), 1:1 at slot scale 1, z 0 the water's level
	["prop:boulderA"] = filler("city_boulder_a_01", 9.984, { -0.27, -0.03 }, 0.637),
	["prop:boulderB"] = filler("city_boulder_b_01", 9.112, { 0.51, -0.15 }, 0.674),
	["prop:boulderC"] = filler("city_boulder_c_01", 9.602, { 0.42, -0.02 }, 0.702),
	["prop:reeds"] = filler("city_reeds_01", 6.3, { 0.22, -0.01 }, 0.349),
	["prop:lilies"] = filler("city_lilies_01", 0.475, { -0.04, 0.13 }, -0.063),
	-- miasto R24: the fields outside the walls (Logic/FarmBuild; the grain's keys are added below)
	["field:green"] = field("city_youngcrop_01", 1.4, 0.2171, { 0.144, 0.004 }, 20, 20.59),
	["field:furrows"] = field("city_furrows_01", 0.98, 0.4083, { 0, -0.039 }, 20, 20),
	["field:stook"] = {
		fit = "height",
		size = 3,
		city = {
			{
				model = "city_stook_01",
				weight = 1,
				scale = { 0.9, 1.05 },
				yaw = true,
				sink = 0.1,
				anchor = { 0.05, 0 },
			},
		},
	},
	["field:bale"] = {
		fit = "height",
		size = 2.564,
		city = {
			{
				model = "city_haybale_01",
				weight = 1,
				scale = { 0.95, 1.05 },
				yaw = true,
				sink = 0.04,
				anchor = { 0, -0.03 },
			},
		},
	},
	["field:hedge"] = field("city_hedge_a_01", 4.6, 0.1739, { 0, 0.012 }, 24, 25.6),
	["field:hedgeB"] = field("city_hedge_b_01", 4.6, 0.1739, { 0, 0.008 }, 24, 25.6),
	["field:wall"] = field("city_fieldwall_a_01", 3, 0.2667, { 0, -0.674 }, 24, 24.7),
	["field:wallB"] = field("city_fieldwall_b_01", 3.055, 0.2618, { 0, 0.036 }, 24, 24.7),
	["field:gate"] = field("city_fieldgate_01", 5.258, 0.1724, { -0.011, -0.6 }),
	["field:stile"] = field("city_stile_01", 4.231, 0.1933, { 0.044, -0.003 }),
	-- the scarecrow (Logic/Scarecrow.place): leaning one way and, mirrored, the other
	["field:scarecrow"] = filler("city_scarecrow_01", 7.052, { -0.303, 0.144 }, 0.1247),
	["field:scarecrowB"] = filler("city_scarecrow_01b", 7.052, { 0.303, 0.144 }, 0.1247),
	-- miasto R37 (Logic/TownGen/Floor): the Rynek's inlays, 1:1 (the box 174.144 deep), laid by the middle of its box; _03 (2026-12-25): the roundabout
	["prop:floorRynek"] = {
		fit = "width",
		size = 174.144,
		city = {
			{ model = "city_rynek_floor_03", weight = 1, scale = { 1, 1 }, yaw = false, turn = 0, anchor = { 0, 0 } },
		},
	},
	["prop:streetSignpost"] = filler("city_street_signpost_01", 10.46, { -0.24, -0.43 }, 0),
	["prop:streetWell"] = filler("city_street_well_01", 7.4, { -0.035, -0.045 }, 0),
	["prop:streetTrough"] = filler("city_street_trough_01", 4.19, { -0.015, 0.105 }, 0.0024),
	["prop:streetBench"] = filler("city_street_bench_01", 3.65, { -0.045, 0.275 }, 0),
	["prop:streetPostercolumn"] = filler("city_street_postercolumn_01", 8.98, { 0, 0 }, 0),
	["prop:streetRainbarrels"] = filler("city_street_rainbarrels_01", 5.78, { -0.375, -0.275 }, 0.0104),
	["prop:streetPeddlercart"] = filler("city_street_peddlercart_01", 5.33, { 0, -0.775 }, 0.0056),
	-- miasto R26 (2026-12-24, art/zespol/miasto/rynek-zycie v2, przedpola v2): the scenes of the squares, 1:1 too
	["prop:streetInnGarden"] = filler("city_rynek_garden_01", 12.95, { 0, 0.03 }, 0),
	["prop:streetHerald"] = filler("city_rynek_herald_01", 15.55, { 0, 0.08 }, 0.0032),
	["prop:streetWagon"] = filler("city_rynek_wagon_01", 7.65, { -0.435, 0.065 }, 0.0052),
	["prop:streetFruitStall"] = filler("city_rynek_fruit_01", 10.42, { -0.04, 0.12 }, 0),
	["prop:streetBard"] = filler("city_rynek_bard_01", 13.9, { 0.035, 0.28 }, 0),
	["prop:streetFlowerShop"] = filler("city_rynek_flowers_01", 9.62, { 0.005, 0.04 }, 0.0019),
	["prop:streetCiderWagon"] = filler("city_rynek_cider_01", 9.58, { -0.055, -0.105 }, 0),
	["prop:streetForgeYard"] = filler("city_yard_forge_01", 9.63, { 0.015, 0.29 }, 0.0623),
	["prop:streetOreYard"] = filler("city_yard_ore_01", 5.71, { 0.04, 0.025 }, 0.1051),
	["prop:streetArcheryRange"] = filler("city_yard_archery_01", 6.75, { 0.035, 0.04 }, 0.0889),
	["prop:streetTicketBooth"] = filler("city_yard_arena_01", 14.2, { -0.055, 0.305 }, 0.0423),
	-- miasto R31: the Rynek's puppets, linden and baker, the fishers' corner, the arena's stall and shields; the sets by
	-- the houses' doors (Logic/TownGen/Doors)
	["prop:streetPuppetBooth"] = filler("city_rynek_puppet_01", 10.95, { 0.206, 0.323 }, 0),
	["prop:streetOldLinden"] = filler("city_rynek_linden_01", 14.96, { 0.243, -0.036 }, 0),
	["prop:streetBaker"] = filler("city_rynek_baker_01", 9.28, { 0.021, -0.293 }, 0),
	["prop:streetQuayMarket"] = filler("city_quay_market_01", 5.94, { 0.006, 0.424 }, 0),
	["prop:streetArenaStall"] = filler("city_arena_stall_01", 10.9, { -0.038, 0.039 }, 0),
	["prop:streetArenaShields"] = filler("city_arena_shields_01", 5.34, { 0.01, -0.108 }, 0),
	["prop:doorBench"] = filler("city_door_bench_01", 2.68, { -0.01, 0.267 }, 0),
	["prop:doorWood"] = filler("city_door_wood_01", 2.82, { 0.037, -0.011 }, 0.0008),
	["prop:doorPots"] = filler("city_door_pots_01", 3.03, { -0.176, -0.024 }, 0),
	["prop:doorBarrel"] = filler("city_door_barrel_01", 3.71, { 0.087, 0.119 }, 0),
	["prop:doorCrates"] = filler("city_door_crates_01", 1.98, { 0.006, 0 }, 0),
	-- miasto R35: the merchants' goods under the townhouses' windows on the main streets (Logic/TownGen/Doors)
	["prop:waresCloth"] = filler("city_wares_cloth_01", 2.24, { -0.003, 0.131 }, 0),
	["prop:waresVeg"] = filler("city_wares_veg_01", 2.03, { 0.035, 0.112 }, 0),
	["prop:waresPottery"] = filler("city_wares_pottery_01", 2.28, { -0.022, 0.101 }, 0),
	["prop:waresSpices"] = filler("city_wares_spices_01", 2.22, { -0.048, 0.104 }, 0),
	-- miasto R33: the trades' signs on the townhouses' fronts (Logic/TownGen/HouseSigns): the pivot under the wall plate,
	-- the wall in the slot's z 0 (the box measured with its marker cube, Data/KitMarks: -1.224, a hair into the wall)
	["prop:shopBeer"] = filler("city_shopsign_beer_01", 3.575, { 0, -1.2 }, 0),
	["prop:shopAnvil"] = filler("city_shopsign_anvil_01", 3.715, { 0, -1.2 }, 0),
	["prop:shopHerbs"] = filler("city_shopsign_herbs_01", 3.71, { 0, -1.2 }, 0),
	["prop:shopAntlers"] = filler("city_shopsign_antlers_01", 3.735, { 0, -1.2 }, 0),
	["prop:shopBread"] = filler("city_shopsign_bread_01", 3.715, { 0, -1.2 }, 0),
	-- 2026-12-22 (miasto R14, art/zespol/miasto/szyldy v3, owner 100/100): the stall signs (Kit.stallSign), 1:1 like
	-- the furniture, the pivot the ridge's apex (the saddle feet hang 0.51 under it), front (Blender -Y) to the stall's
	-- counter; client detail, no collision
	["prop:stallSignPurse"] = filler("city_stallsign_purse_01", 6.64, { 0, 0.035 }, 0.0768),
	["prop:stallSignBackpack"] = filler("city_stallsign_backpack_01", 6.36, { -0.08, -0.15 }, 0.0802),
	["prop:stallSignBarber"] = filler("city_stallsign_barber_01", 6.46, { -0.01, -0.04 }, 0.0789),
	["prop:stallSignFish"] = filler("city_stallsign_fish_01", 6.79, { 0, -0.04 }, 0.0751),
	-- 2026-12-08, the owner's Blender props (docs/wyglad/BLENDER-MAPA.md): the small props every region's generator
	-- draws (Blueprint.beginProp keeps a tent's or a lantern's turn and a campfire's or a lantern's effect pieces). Sizes
	-- are the generators' own: the campfire's stone ring, a lantern post of 6 (scaled by its height), a barrel of 2.2,
	-- a crate of 1 (scaled by its side), the camp tent's ridge.
	["prop:campfire"] = {
		fit = "width",
		size = 4.7,
		default = { v("common_campfire_01", 2, 0.95, 1.05), v("common_campfire_02", 1, 0.95, 1.05) },
	},
	-- 2026-12-08 (Studio Play, the Meadows' road lanterns): the imported common_lantern_01 has its arm and lamp to its
	-- -X (the spec, docs/wyglad/BLENDER-MAPA.md, says +X), so the lamp hung away from the road and 1.7 studs from its
	-- light: turned half round, it matches Kit.lantern (post at x, lamp, light and anchor at x + 1.1)
	-- 2026-12-16 (miasto R03): the new street lamp here too (no half turn: its arm is +X), its post on the
	-- generator's post (the slot's foot is 0.65 towards the lamp: 0.39 off the box centre in model studs)
	["prop:lantern"] = {
		fit = "height",
		size = 6,
		default = { streetLamp({ 0.39, 0 }) },
	},
	-- 2026-12-08: bridges over streams and lava (WorldGen/Structures, MeadowsGen/Water): built 24 / 26 long along their
	-- X (the deck with its ends), stretched to the crossing; the deck top BRIDGE_DECK over the model's foot
	["prop:woodBridge"] = { fit = "width", size = 24, default = { fixed("common_woodbridge_01", 0) } },
	["prop:stoneBridge"] = { fit = "width", size = 26, default = { fixed("common_stonebridge_01", 0) } },
	-- 2026-12-08: small props of farms, gardens and rests (TownGen/Parts, MeadowsGen/Dressing); the bench and the
	-- woodpile are stretched to their length along the slot's X, the haystack scales with its radius
	["prop:bench"] = { fit = "height", size = 1.8, default = { fixed("common_bench_01", 0) } },
	["prop:stoneBench"] = { fit = "width", size = 4.4, default = { fixed("common_stonebench_01", 0) } },
	["prop:haystack"] = {
		fit = "width",
		size = 2.3,
		default = { v("common_haystack_01", 1, 0.95, 1.05) },
		city = yard("city_haystack_04", v("common_haystack_01", 1, 0.95, 1.05)),
	},
	["prop:cart"] = {
		fit = "width",
		size = 7.8,
		default = { fixed("common_cart_01", 180) },
		city = yard("city_cart_04", fixed("common_cart_01", 180)),
	}, -- Studio 2026-12-08: shafts +Y in Blender = +Z
	["prop:woodpile"] = {
		fit = "height",
		size = 3.2,
		default = { fixed("common_woodpile_01", 0) },
		city = yard("city_woodpile_04", fixed("common_woodpile_01", 0)),
	},
	-- 2026-12-08: the hunters' lodge props (TownGen/ClassHalls); the target is the same from both faces, the hide rack is
	-- stretched to its length along the slot's X (2026-12-12: the market's pillory went, it stood before the Hall of Fame)
	["prop:archeryTarget"] = { fit = "height", size = 4.9, default = { fixed("common_archerytarget_01", 0) } },
	["prop:hideRack"] = { fit = "height", size = 3.45, default = { fixed("common_hiderack_01", 0) } },
	["prop:quiver"] = { fit = "height", size = 2.85, default = { fixed("common_quiver_01", 0) } },
	-- 2026-12-08: the training yards' straw dummies and spear racks (TownGen/Gardens). 2026-12-22: no slot for the
	-- scarecrows: common_scarecrow_01 has its arms along a cross bar; Logic/Scarecrow draws them
	["prop:dummy"] = { fit = "height", size = 5.95, default = { fixed("common_dummy_01", 0) } },
	["prop:weaponRack"] = { fit = "height", size = 5.14, default = { fixed("common_weaponrack_01", 0) } },
	-- 2026-12-08: the farmland's post mill (TownGen/Outside, sails kept from the game), the hunters' antlers
	-- (TownGen/ClassHalls, scaled with the pair) and the spring maypole (TownGen/Spring)
	["prop:postMill"] = { fit = "height", size = 19.94, default = { fixed("city_postmill_01", 0) } },
	["prop:antlers"] = { fit = "height", size = 2.25, default = { fixed("common_antlers_01", 0) } },
	["prop:maypole"] = { fit = "height", size = 16.75, default = { fixed("city_maypole_01", 0) } },
	-- 2026-12-08: the forge's anvil on its stump, quench tub and grindstone (TownGen/Specials)
	["prop:anvil"] = { fit = "height", size = 2.64, default = { fixed("common_anvil_01", 0) } },
	["prop:quenchTub"] = { fit = "height", size = 1.76, default = { fixed("common_quenchtub_01", 0) } },
	["prop:grindstone"] = { fit = "height", size = 3.55, default = { fixed("common_grindstone_01", 0) } },
	-- 2026-12-08: the ruined round tower outside the town (TownGen/Outside)
	["prop:ruin"] = { fit = "height", size = 11.04, default = { fixed("city_ruin_01", 0) } },
	["prop:barrel"] = {
		fit = "height",
		size = 2.2,
		default = { v("common_barrel_01", 2, 0.95, 1.05), v("common_barrel_02", 1, 0.95, 1.05) },
	},
	["prop:crate"] = {
		fit = "height",
		size = 1,
		default = { v("common_crate_01", 2, 0.95, 1.05), v("common_crate_02", 1, 0.95, 1.05) },
	},
	-- 2026-12-08: fences (TownGen/Parts.fence): one span between two posts, its post at the span's -X end and the
	-- posts a stud deep under the slot's foot; stretched to the span (4 to 8 studs); the last post of a fence alone
	-- miasto R23: every other span is the "B" one (the same fence with other rails or boards)
	["prop:fenceRail"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencerail_01", 0) },
		city = yard("city_fencerail_04", fixed("common_fencerail_01", 0)),
	},
	["prop:fenceRailB"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencerail_01", 0) },
		city = yard("city_fencerail_04b", fixed("common_fencerail_01", 0)),
	},
	["prop:fencePicket"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencepicket_01", 0) },
		city = yard("city_fencepicket_04", fixed("common_fencepicket_01", 0)),
	},
	["prop:fencePicketB"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencepicket_01", 0) },
		city = yard("city_fencepicket_04b", fixed("common_fencepicket_01", 0)),
	},
	["prop:fenceWattle"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencewattle_01", 0) },
		city = yard("city_fencewattle_04", fixed("common_fencewattle_01", 0)),
	},
	["prop:fenceWattleB"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencewattle_01", 0) },
		city = yard("city_fencewattle_04b", fixed("common_fencewattle_01", 0)),
	},
	["prop:fencePost"] = {
		fit = "height",
		size = 3.8,
		default = { fixed("common_fencepost_01", 0) },
		city = yard("city_fencepost_04", fixed("common_fencepost_01", 0)),
	},
	-- 2026-12-23 (miasto R20): the graveyard by the cathedral (Logic/TownGen/Graveyard): five graves, the lych gate, the
	-- wall with its urn niches to the inside (its back, Blender +Y), the corner posts, the buildings, the oak, the fence
	-- of the family plots and the raven on its pedestal
	["prop:graveA"] = grave("city_grave_a_03", 2.92, 0.1027, { 0, 0.005 }),
	["prop:graveB"] = grave("city_grave_b_03", 3.14, 0.0955, { -0.09, 0 }),
	["prop:graveC"] = grave("city_grave_c_03", 3.11, 0.1061, { 0.02, 0.095 }),
	["prop:graveD"] = grave("city_grave_d_03", 2.41, 0.083, { -0.025, -0.045 }),
	["prop:graveE"] = grave("city_grave_e_03", 3.47, 0.0951, { 0.05, 0.055 }),
	["prop:graveGate"] = grave("city_grave_gate_05", 14.09, 0.0426, { 0, 0.42 }),
	["prop:graveWall"] = grave("city_grave_wall_05", 3.2, 0.1875, { 0, 0 }, 1),
	["prop:graveCorner"] = grave("city_grave_corner_05", 4.35, 0.1379, { 0, 0 }),
	["prop:graveMausoleum"] = grave("city_grave_mausoleum_05", 18.14, 0.0331, { 0, 0.375 }),
	["prop:graveColumbarium"] = grave("city_grave_columbarium_05", 6.97, 0.0861, { 0, 0 }),
	["prop:graveLantern"] = grave("city_grave_lantern_05", 5.27, 0.0759, { 0.015, -0.09 }),
	["prop:graveOak"] = grave("city_grave_oak_04", 17.35, 0.0271, { 0.125, -0.845 }),
	["prop:graveFence"] = grave("city_grave_fence_04", 2.22, 0.1802, { 0, 0 }),
	["prop:graveCrypt"] = grave("city_grave_crypt_03", 14.17, 0.0423, { 0, -0.1 }),
	["prop:graveWatcher"] = grave("city_grave_watcher_03", 10.03, 0.0399, { 0.01, 0.175 }),
	-- 2026-12-08: the city's quest board (roofed, notes pinned, a lantern on its arm at the front right; front to -Z)
	-- and the fire bowls: the arena's bowl on a post, Frostpeak's tripod brazier (the flames stay the game's)
	["prop:questBoard"] = { fit = "height", size = 8.3, default = { fixed("city_questboard_01", 0) } },
	["prop:brazierBowl"] = { fit = "height", size = 1.9, default = { v("common_brazier_01", 1, 1, 1) } },
	["prop:brazierTripod"] = { fit = "height", size = 3.7, default = { v("common_brazier_02", 1, 1, 1) } },
	["prop:tent"] = { fit = "height", size = 4.75, default = { fixed("common_tent_01", 0) } },
	-- 2026-10-18, the owner's Tripo models: the Old Tree of the Duskwood (bor.md A2, crown over the forest), the Meadows
	-- gate, the wayside shrine, the goblin totem, Grimrok's throne and the Moss Cave's mushrooms (cave maps: default)
	["landmark:elderTree"] = { fit = "height", size = 80, forest = { fixed("forest_landmark_03", 0) } },
	["landmark:meadowsGate"] = { fit = "width", size = 21, grass = { fixed("common_gate_01", 0) } },
	["landmark:shrine"] = { fit = "height", size = 10.5, grass = { fixed("grass_landmark_02", 0) } },
	["landmark:goblinTotem"] = { fit = "height", size = 21, grass = { fixed("grass_totem_01", 0) } },
	["landmark:grimrokThrone"] = { fit = "height", size = 14, default = { fixed("dungeon_landmark_01", 0) } },
	["landmark:caveMushrooms"] = { fit = "height", size = 4, default = { v("cave_landmark_02", 1, 0.9, 1.2) } },
	-- W13: the burnt post mill south of the Crows' Field (Logic/LandCrows; 2026-12-25 on Mill Vale)
	["landmark:mill"] = { fit = "height", size = 34, grass = { fixed("grass_landmark_01", 0) } },
	-- W19-20 (szczyty.md 1.2, 1.8): the Frost Peaks' Tripo landmarks to come (the generator's pieces until the models
	-- are in Assets.Kit.snow): the intact colossus of the Giants' Gate, the Frozen Falls, the Ice Watch's corner towers
	-- and the Harpy Queen's nest
	["landmark:giantColossus"] = { fit = "height", size = 24.5, snow = { fixed("snow_landmark_04", 0) } },
	["landmark:frozenFalls"] = { fit = "height", size = 39, snow = { fixed("snow_landmark_01", 180) } },
	["landmark:watchTower"] = { fit = "height", size = 34, snow = { fixed("snow_landmark_02", 0) } },
	-- owner 2026-10-20 (TRIPO-REKWIZYTY-MAP): the Duskwood's cult runestones and the Vael chapel, the Ashen Wastes'
	-- Ribcage Gate and the skull over the hyenas' den
	["landmark:cultStone"] = { fit = "height", size = 6, forest = { v("forest_landmark_01", 1, 1, 1) } },
	["landmark:chapel"] = { fit = "width", size = 18, forest = { fixed("forest_landmark_02", 90) } },
	["landmark:ribcage"] = { fit = "width", size = 30, desert = { fixed("desert_landmark_03", 90) } },
	["landmark:bigSkull"] = { fit = "height", size = 9, desert = { fixed("desert_landmark_04", 0) } },
	-- the hooded mourners with lanterns at the Gate of the Forgotten (Crypt, bor.md: forest_landmark_04)
	["landmark:mourner"] = { fit = "height", size = 14, crypt = { fixed("forest_landmark_04", 0) } },
	["landmark:harpyNest"] = { fit = "width", size = 14, snow = { fixed("snow_nest_01", 0) } },
	-- owner 2026-10-20 (no paid packs: Tripo / CC0, docs/wyglad/ZAKUPY.md, TRIPO-KIT-MIASTO): the city's ordinary
	-- houses, one slot per house (TownGen/Houses): fitted to the lot's longer side (the slot's scale, size 1) and
	-- stretched to its front; the front faces local -Z. Without the model the generator's house stays.
	-- 2026-12-18 (miasto R10): the Blender houses (blenderHouse above), the Quaternius ones only as their fallback.
	-- Burghers: the 3- and 2-storey townhouses (a terrace: stretched up to 1.35 to close the row), the narrow one on
	-- the narrow lots alone (a lot front of 13 at most, its sides an alley's width off its neighbours); cottages and
	-- workshops stand apart (a little stretch, the rest of the lot is yard); the corner house on the corner lots
	-- (Logic/LotPads.kitKey: `house:corner:R` the cross street on the front's right, `L` on its left).
	["house:burgher:3"] = {
		fit = "width",
		size = 1,
		city = {
			blenderHouse({
				model = "city_townhouse_3f_lt_01",
				before = "city_townhouse_3f",
				foot = { 12, 16, 30.78 },
				door = 3.6,
				half = 1.8,
				anchor = { 0, -0.97 },
				weight = 3,
				stretch = 1.35,
				fallback = house("city_house_01", 6, 0),
			}),
			blenderHouse({
				model = "city_townhouse_narrow_lt_01",
				before = "city_townhouse_narrow",
				foot = { 8, 16, 26.18 },
				door = 1.7,
				half = 1.5,
				anchor = { 0, -0.66 },
				stretch = 1.25,
				maxFront = 13,
				fallback = house("city_house_02", 6, 0),
			}),
		},
	},
	["house:burgher:2"] = {
		fit = "width",
		size = 1,
		city = {
			blenderHouse({
				model = "city_townhouse_2f_lt_01",
				before = "city_townhouse_2f",
				foot = { 12, 16, 23.78 },
				door = 3.6,
				half = 1.8,
				anchor = { 0, -1.19 },
				weight = 2,
				stretch = 1.35,
				fallback = house("city_house_03", 4, 1),
			}),
			blenderHouse({
				model = "city_townhouse_narrow_lt_01",
				before = "city_townhouse_narrow",
				foot = { 8, 16, 26.18 },
				door = 1.7,
				half = 1.5,
				anchor = { 0, -0.66 },
				stretch = 1.25,
				maxFront = 13,
				fallback = house("city_house_02", 6, 0),
			}),
		},
	},
	["house:cottage:1"] = { fit = "width", size = 1, city = COTTAGES },
	["house:cottage:2"] = { fit = "width", size = 1, city = COTTAGES },
	["house:craft:1"] = { fit = "width", size = 1, city = WORKSHOPS },
	["house:craft:2"] = { fit = "width", size = 1, city = WORKSHOPS },
	["house:patrician:2"] = { fit = "width", size = 1, city = { PATRICIAN } },
	["house:patrician:3"] = { fit = "width", size = 1, city = { PATRICIAN } },
	["house:corner:R"] = { fit = "width", size = 1, city = { corner(180) } },
	["house:corner:L"] = { fit = "width", size = 1, city = { corner(90) } },
	-- the town wall (TownGen/Structures): a dry piece from the low ground to the merlons (the slot's scale is that
	-- height) stretched to its length, a corner tower to its merlons, the gatehouse to its full width (34)
	-- 2026-12-16 (miasto R03, art/zespol/miasto/mur-brama v1): the Blender wall. Its ground line z = 0 on the slot's
	-- foot (`sink`: the rock foundation under it) and sizes so that on level ground the walkway (model z 16) meets the
	-- generator's (16.5 over the foot), the round tower and the barbican stand 1:1 (the barbican's passage is the
	-- generator's 14, its towers reach 3 past the old 34 over the wall's pieces); the collision stays the generator's
	-- 2026-12-22 (miasto R11, art/zespol/miasto/baszta-schody v4): the switchback stairs with their turret up to the
	-- wall's walk and the timber guard post, against the wall's inner face (Logic/TownGen/Structures wallStairs), 1:1;
	-- no turn: the front (Blender -Y, the city) is the template's +Z, the slot's +Z into the city; the pivot (the
	-- footprint's middle at the first step's sill) on the slot's foot. The collision is the generator's ("wall:").
	["wall:stairs"] = {
		fit = "height",
		size = 32.6,
		city = { { model = "city_wallstairs_01", weight = 1, scale = { 1, 1 }, yaw = false, sink = 0.0123 } },
	},
	["wall:guard"] = {
		fit = "height",
		size = 13.51,
		city = { { model = "city_wallguard_01", weight = 1, scale = { 1, 1 }, yaw = false, sink = 0.0296 } },
	},
	-- 2026-12-23 (miasto R17, art/zespol/miasto/mur v2, owner 100/100): the plain piece (v2_a) and the one with the
	-- buttress, ivy and torch (v2_b), plain upright loopholes (city_wall_02's read as crosses). The same box as
	-- city_wall_02, which stands in until they are imported. "wall:segmentPlain": the pieces with stairs or a guard
	-- post at their inner face (Logic/TownGen/Structures `bare`), never the torch.
	["wall:segment"] = {
		fit = "height",
		size = 1.22,
		city = { wallPiece("city_wall_03", 2), wallPiece("city_wall_04", 1) },
	},
	["wall:segmentPlain"] = {
		fit = "height",
		size = 1.22,
		city = { wallPiece("city_wall_03", 1) },
	},
	-- 2026-12-23 (miasto R18): the terraces' retaining walls by height (8, 12, 18) and length (22, 9), with the posts
	-- of their square corners (Logic/TownGen/Structures retainSlot, retainPosts); R32: the high post for the cathedral's
	-- terrace (no low corner in the plan: that post would keep the generator's box)
	["retain:lowLong"] = retain("city_retain_low_01", 8, -0.229),
	["retain:lowShort"] = retain("city_retain_low_02", 8, -0.22),
	["retain:midLong"] = retain("city_retain_mid_01", 12, -0.34),
	["retain:midShort"] = retain("city_retain_mid_02", 12, -0.229),
	["retain:highLong"] = retain("city_retain_high_01", 18, -0.41),
	["retain:highShort"] = retain("city_retain_high_02", 18, -0.41),
	["retain:midPost"] = retain("city_retain_midpost_01", 12, -0.005, true),
	["retain:highPost"] = retain("city_retain_highpost_01", 18, -0.005, true),
	-- 2026-12-24 (miasto R28, art/zespol/miasto/mury-nisze v4): the castle rock, two modules 24 studs long in turn (their
	-- stones reach past the module into the neighbour: `span`), and its buttress (R22)
	["cliff:a"] = cliff("city_cliff_rock_01", 22, { -0.388, -1.39 }, 24 / 28.324),
	["cliff:b"] = cliff("city_cliff_rock_02", 22.01, { -0.388, -1.39 }, 24 / 28.324),
	["cliff:post"] = cliff("city_cliff_post_01", 22.08, { -0.006, -1.09 }),
	-- the terraces' walls (same art): the ram's fountain in its niche and the long banner of the key, 1:1, backs on the
	-- wall's face (Logic/TownGen/Structures WALL_DECOR)
	["retain:niche"] = {
		fit = "height",
		size = 14.5,
		city = {
			{
				model = "city_retain_niche_01",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 1.5 / 14.5,
				anchor = { 0, -2.21 },
			},
		},
	},
	["retain:banner"] = {
		fit = "height",
		size = 12.25,
		city = {
			{
				model = "city_retain_banner_01",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 0,
				anchor = { 0, -0.68 },
			},
		},
	},
	-- 2026-12-23 (miasto R19, art/zespol/miasto/brama-wodna v3, owner 100/100): the water gate, one piece 32 long over
	-- the river, its z 0 the water's level (the slot is 37.22 high from there), 8 more under it; no turn: the field
	-- side (Blender +Y) is the slot's -Z. The generator's wall on a grate stands until it is imported.
	["wall:watergate"] = {
		fit = "height",
		size = 1,
		city = {
			{
				model = "city_watergate_01",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				sink = 8 / 37.22,
				anchor = { 0, 0.74 },
				span = 1,
			},
		},
	},
	-- 2026-12-23 (miasto R19, art/zespol/miasto/zejscia v3, owner 100/100): the Healing Stairs and the ramps' parts
	["ramp:stairs"] = way("city_stairs_healer_01", 16.57, 1.5, { 0, 14.225 }, -90),
	["ramp:railRoyal"] = way("city_ramprail_01", 4.84, 1.17, { 0, 0 }),
	["ramp:railWest"] = way("city_ramprail_02", 5.3, 1.4, { 0, 0 }),
	["ramp:post"] = way("city_ramppost_01", 6.67, 0.6, { 0, 0 }),
	["ramp:paving"] = way("city_ramppaving_01", 1.4, 0.4, { 0, 0 }, -90),
	["ramp:sill"] = way("city_rampsill_01", 1.4, 0.4, { 0, 0.115 }, -90),
	-- 2026-12-22 (miasto R13, art/zespol/miasto/baszty v3, owner 100/100): the corner towers in turn along the wall
	-- (Logic/TownGen/Structures tower), the round one (v3_a, 47.84 high with its rocks 2.39 under its z 0) and the
	-- square one with the timber gallery (v3_b, 36.76, 2.36 under), each 1:1 on level ground (the slot 25.3 high,
	-- Structures.TOWER_SLOT). No turn: the field side (Blender +Y) is the template's -Z, the slot's -Z out of the city;
	-- `anchor` the tower's axis off its box's middle. Until they are imported the old round tower stands in both
	-- (`fallback`: city_tower_02 at its old size 1.664, its `scale` that size over this entry's).
	["wall:tower"] = {
		fit = "height",
		size = 47.84 / 25.3,
		city = {
			joined({
				model = "city_tower_03",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				sink = 2.39 / 47.84,
				anchor = { 0.045, 0 },
				fallback = {
					model = "city_tower_02",
					weight = 1,
					scale = { 1.664 * 25.3 / 47.84, 1.664 * 25.3 / 47.84 },
					yaw = false,
					sink = 0.052,
				},
			}),
		},
	},
	["wall:towerSquare"] = {
		fit = "height",
		size = 36.76 / 25.3,
		city = {
			joined({
				model = "city_tower_04",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				sink = 2.36 / 36.76,
				anchor = { -0.045, 0 },
				fallback = {
					model = "city_tower_02",
					weight = 1,
					scale = { 1.664 * 25.3 / 36.76, 1.664 * 25.3 / 36.76 },
					yaw = false,
					sink = 0.052,
				},
			}),
		},
	},
	-- 2026-12-23 (miasto R21, art/zespol/miasto/mosty-zwodzone v3): the drawbridges at the gate towers and the postern's
	-- narrow one (Logic/TownGen/Outside drawbridge), 1:1, their z 0 (the deck's top) on the slot's foot, the road's end
	-- (Blender -Y) to the slot's -Z.
	["outside:drawbridge"] = {
		fit = "height",
		size = 31.2,
		city = {
			{
				model = "city_drawbridge_01",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 18.5 / 31.2,
				anchor = { 0, -2.05 },
			},
		},
	},
	-- 2026-12-23 (miasto R22, art/zespol/miasto/gospodarstwo v3): the thatched barn of the city's farms (TownGen/Outside),
	-- 1:1, its threshold on the slot's foot, the ladder and the hay at its right gable (the slot's -X)
	["outside:barn"] = filler("city_barn_01", 20.154, { -1.424, -0.45 }, 3 / 20.154),
	["outside:drawbridgeSmall"] = {
		fit = "height",
		size = 19.3,
		city = {
			{
				model = "city_drawbridge_02",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 9.8 / 19.3,
				anchor = { 0, -0.95 },
			},
		},
	},
	-- 2026-12-22 (miasto R13, art/zespol/miasto/furtka v3, owner 100/100): the Rabbit Postern, the hunters' lodge over
	-- the gate (Logic/TownGen/Structures postern, slot width 34), 1:1 (its box 31.86 wide: x -16.81..15.05 with the
	-- square tower on one side). Its front (Blender -Y, the hunters' hill) is the template's +Z: a half turn puts it on
	-- the slot's -Z; `anchor` the passage's middle on the wall's axis off its box's middle (Blender y -9.5..7); its z 0
	-- (the passage's floor) on the slot's foot (Structures.POSTERN_FLOOR over the gate's floor). Until it is imported
	-- the old gatehouse stands there as before (`fallback` as at "wall:gatetower": 1.362 of the slot's 34 wide).
	["wall:postern"] = {
		fit = "width",
		size = 31.86 / 34,
		city = {
			joined({
				model = "city_gate_04",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 0,
				anchor = { 0.88, -1.25 },
				fallback = {
					model = "city_gate_02",
					weight = 1,
					scale = { 1.362 * 34 / 31.86, 1.362 * 34 / 31.86 },
					yaw = false,
					sink = 2.9 / 50.3,
				},
			}),
		},
	},
	-- 2026-12-22 (miasto R12, art/zespol/miasto/brama-kupiecka v3, owner 100/100): the gate tower of the Merchants'
	-- Gate at every city gate but the Rabbit Postern (Logic/TownGen/Structures gateTower, slot width 34), 1:1 (its
	-- box 40.16 wide). Its front (Blender -Y, out of the city) is the template's +Z: a half turn puts it on the slot's
	-- -Z; its wall axis (Blender y 0) is 1.575 behind its box's middle (Blender y -13.15..10); its z 0 (the passage's
	-- floor) on the slot's foot (the generator's passage floor, Structures.TOWER_GATE_FLOOR over the gate's floor).
	-- Until it is imported the old gatehouse stands there as before (`fallback`: the size of the old slot "wall:gate",
	-- 1.362 of the slot's width, its `scale` that size over this entry's; its sink 2.2 + 0.7 of its 50.3, the foot 0.7
	-- higher than the old gatehouse's).
	["wall:gatetower"] = {
		fit = "width",
		size = 40.16 / 34,
		city = {
			joined({
				model = "city_gate_03",
				weight = 1,
				scale = { 1, 1 },
				yaw = false,
				turn = 180,
				sink = 0,
				anchor = { 0, -1.575 },
				fallback = {
					model = "city_gate_02",
					weight = 1,
					scale = { 1.362 * 34 / 40.16, 1.362 * 34 / 40.16 },
					yaw = false,
					sink = 2.9 / 50.3,
				},
			}),
		},
	},
	-- dead trees (WorldGen/Flora): the Duskwood's black dead trees, the Wastes' burnt trees and stumps, Frostpeak's
	-- frost-killed trees (CC0 Quaternius or Tripo, docs TRIPO-KIT-MIASTO)
	-- 2026-10-21: Quaternius Stylized Nature MegaKit dead trees (CC0, tools/kit/prepare_kit.py), painted per region
	["tree:blackDead"] = {
		fit = "height",
		size = 12,
		forest = {
			painted(v("forest_deadtree_01", 1, 0.9, 1.15), "#2E2824", "Wood"),
			painted(v("forest_deadtree_02", 1, 0.9, 1.15), "#2A2420", "Wood"),
		},
		desert = { painted(v("desert_deadtree_01", 1, 0.9, 1.1), "#2A2220", "Wood") },
	},
	-- 2026-12-08: the Meadows' dead trees (MeadowsGen/Nature "dead", a 10-stud trunk) were still parts: the same
	-- Quaternius dead trees, painted a weathered grey-brown
	["tree:dead"] = {
		fit = "height",
		size = 10,
		grass = {
			painted(v("forest_deadtree_01", 1, 0.9, 1.15), "#6E6258", "Wood"),
			painted(v("forest_deadtree_02", 1, 0.9, 1.15), "#64584E", "Wood"),
		},
	},
	-- 2026-12-08 (owner: "map elements are still blocks"): the undergrowth and region flora the generators still drew
	-- from parts. Plants from the CC0 Quaternius Stylized Nature MegaKit (tools/kit/prepare_plants.py), the stumps,
	-- the log, the twig bush, the snowed shrub, the ice spikes, the dead palm and the giant toadstool modelled in
	-- Blender (tools/kit/build_props.py)
	-- 2026-12-08 (Studio): taller than the generator's clumps, so the flowers stand out of the meadow grass
	["under:poppies"] = {
		fit = "height",
		size = 1.6,
		grass = { v("grass_flowers_01", 1, 0.85, 1.15) },
	},
	["under:wildflowers"] = {
		fit = "height",
		size = 1.4,
		grass = { v("grass_flowers_02", 2, 0.8, 1.1), v("grass_flowers_01", 1, 0.8, 1.05) },
		-- miasto R23 (kwiaty-glazy v3): four flowers and an ear of grass
		city = {
			clump(
				"city_flowers_white_01",
				3,
				{ 0.95, 1.2 },
				0.097,
				{ 0.08, -0.01 },
				v("grass_flowers_02", 1, 0.8, 1.1)
			),
			clump("city_flowers_yellow_01", 3, { 0.9, 1.15 }, 0.1, { 0.12, 0.09 }, v("grass_flowers_02", 1, 0.8, 1.1)),
			clump("city_flowers_violet_01", 2, { 1.05, 1.3 }, 0.086, { 0.03, 0 }, v("grass_flowers_02", 1, 0.8, 1.1)),
			clump(
				"city_flowers_poppy_01",
				2,
				{ 0.95, 1.2 },
				0.089,
				{ 0.04, -0.04 },
				v("grass_flowers_01", 1, 0.8, 1.05)
			),
			clump("city_grass_ears_01", 4, { 1, 1.25 }, 0.089, { 0.08, 0.04 }, v("grass_flowers_01", 1, 0.8, 1.05)),
		},
	},
	["under:mushrooms"] = {
		fit = "height",
		size = 0.7,
		grass = { v("common_mushroom_01", 2, 0.8, 1.2), v("common_mushroom_02", 1, 0.8, 1.1) },
		forest = { v("common_mushroom_01", 2, 0.8, 1.2), v("common_mushroom_02", 1, 0.8, 1.1) },
	},
	-- the Duskwood's toadstools keep their glow: the small mushrooms painted in the old neon
	["under:toadstools"] = {
		fit = "height",
		size = 1.3,
		forest = {
			painted(v("common_mushroom_01", 2, 0.8, 1.2), "#7CFFC0", "Neon"),
			painted(v("common_mushroom_01", 1, 0.7, 1), "#B8F0FF", "Neon"),
		},
	},
	["under:stump"] = {
		fit = "height",
		size = 1.6,
		grass = { v("common_stump_01", 2, 0.85, 1.15, 0.05), v("common_stump_02", 1, 0.85, 1.15, 0.05) },
		forest = { v("common_stump_01", 1, 0.9, 1.2, 0.05), v("common_stump_02", 1, 0.9, 1.2, 0.05) },
	},
	["under:reedbed"] = {
		fit = "height",
		size = 3.6,
		grass = { painted(v("common_reeds_01", 1, 0.85, 1.15), "#7A7E48", "Grass") },
		forest = { painted(v("common_reeds_01", 1, 0.85, 1.15), "#6E7244", "Grass") },
		desert = { painted(v("common_reeds_01", 1, 0.85, 1.15), "#8A8248", "Grass") },
	},
	["under:fern"] = { fit = "width", size = 3, forest = { v("forest_fern_01", 1, 0.8, 1.2) } },
	["under:deadfall"] = { fit = "width", size = 5, forest = { v("forest_log_01", 1, 0.85, 1.15, 0.1) } },
	["under:thorns"] = {
		fit = "height",
		size = 2.4,
		forest = { painted(v("common_twigs_01", 1, 0.85, 1.15), "#3A2A26", "Wood") },
		desert = { painted(v("common_twigs_01", 1, 0.85, 1.15), "#4A3A2E", "Wood") },
	},
	["under:deadBush"] = {
		fit = "height",
		size = 1.8,
		desert = { painted(v("common_twigs_01", 1, 0.8, 1.15), "#6A5A48", "Wood") },
	},
	["under:snowShrub"] = { fit = "width", size = 3.2, snow = { v("snow_shrub_01", 1, 0.85, 1.15, 0.1) } },
	["tree:giantMushroom"] = {
		fit = "height",
		size = 8.5,
		forest = { v("forest_giantmushroom_01", 1, 0.9, 1.15) },
	},
	["tree:deadPalm"] = { fit = "height", size = 13, desert = { v("desert_deadpalm_01", 1, 0.9, 1.1) } },
	["tree:iceSpike"] = { fit = "height", size = 10, snow = { v("snow_icespike_01", 1, 0.85, 1.15, 0.05) } },
	["tree:burntTree"] = {
		fit = "height",
		size = 11,
		desert = {
			painted(v("desert_deadtree_01", 1, 0.9, 1.15), "#241E1C", "Wood"),
			painted(v("desert_deadtree_02", 1, 0.9, 1.15), "#2C2420", "Wood"),
		},
	},
	-- 2026-12-08: desert_stump_01 is the tall broken snag modelled in Blender (tools/kit/build_props.py), painted charred
	["tree:charredStump"] = {
		fit = "height",
		size = 4,
		desert = {
			painted(v("desert_stump_01", 2, 0.8, 1.2, 0.05), "#221C1A", "Wood"),
			painted(v("desert_stump_01", 1, 0.7, 1, 0.05), "#2C2420", "Wood"),
		},
	},
	["tree:frozenDead"] = {
		fit = "height",
		size = 10.5,
		snow = { painted(v("snow_deadtree_01", 1, 0.9, 1.15), "#7E8A96", "Wood") },
	},
} :: { [string]: Entry }

-- 2026-12-25: the Crows' Field's stubble (Logic/LandCrows): the young crop's module, straw-coloured, 1.1 tall
do
	local colors = { upr_mlode_zielen = "#9A8450", upr_mlode_zielen_jasna = "#C2A968" }
	local stubble: Entry = field("city_youngcrop_01", 1.4, 0.2171, { 0.144, 0.004 }, 20, 20.59, colors)
	stubble.grass, stubble.city = stubble.city, nil
	Kit.slots["field:stubble"] = stubble
end

-- miasto R24: the standing grain's two modules per crop
for crop, colors in GRAIN do
	Kit.slots[`field:{crop}`] =
		field("city_grain_a_01", 3.745, 0.267, { -0.12, 0 }, 20, 20.62, colors :: { [string]: string })
	Kit.slots[`field:{crop}B`] =
		field("city_grain_b_01", 3.75, 0.2667, { -0.203, 0 }, 20, 20.58, colors :: { [string]: string })
end

-- 2026-12-24 (the game against tools/cityview): the entries of the Blender models (`turn`, `anchor`) are written for a
-- template whose front (Blender -Y) looks along +Z, but Studio's Import 3D lays a GLB with its front along -Z (as
-- Util/TownModels.placeGeo knows since 2026-12-16): houses, gates, walls and stalls stood back to front. The resolver
-- (Util/KitAssets) turns these templates half round before the entry's own turn and anchor. They are the city's models
-- coloured by Data/KitColors; the older packs (common_*, city_house_* ...) have their turns read off the game and stay.
function Kit.importTurned(model: string): boolean
	return string.sub(model, 1, 5) == "city_" and KitColors[model] ~= nil
end

return Kit
