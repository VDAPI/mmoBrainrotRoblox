--!strict
-- Types of the starting city plan (S21). The data itself is generated: see city.luau and docs/miasto/MIASTO.md.
-- Coordinates are map-relative studs: x east, z south (north = -z). `rot` and `facing` are degrees around Y;
-- the front of a building is its local -Z, so the front direction is (-sin(rot), -cos(rot)): 0 north, 90 west,
-- 180 south, 270 east.

export type Vec2 = { number } -- { x, z }
export type Vec3 = { number } -- { x, z, y }

export type Gate = {
	id: string,
	x: number,
	z: number,
	rot: number,
	out: Vec2,
	-- the map the gate's road leads to (owner 2026-12-17: walked, no portal; the Rabbit Postern leads nowhere yet)
	target: string?,
	arrive: Vec2,
}

export type Plateau = { id: string, y: number, blend: number, edge: "soft" | "wall" | "cliff", poly: { Vec2 } }
export type Ramp = { id: string, name: string, w: number, stairs: boolean, pts: { Vec3 } }

export type Terrain = {
	insideNoise: { amp: number, scale: number, seed: number, base: number? },
	outside: {
		fade: number,
		base: number,
		amp: number,
		scale: number,
		seed: number,
		riseFrom: number,
		rise: number,
	},
	moat: { center: number, half: number, bed: number },
	-- R06 (plan B): `pts` / `width` = the main course (the wall's water gates, the sketch); the water itself is the
	-- `channels` (polylines with a width) and the pond `lake` round the `rock` (Logic/TownTerrain.water)
	river: {
		pts: { Vec2 },
		width: number,
		bank: number,
		bed: number,
		water: number,
		lakeDepth: number?,
		channels: { { id: string, w: number, pts: { Vec2 } } }?,
		lake: { Vec2 }?,
		rock: { Vec2 }?,
	},
	plateaus: { Plateau },
	ramps: { Ramp },
}

export type Street = { id: string, name: string, kind: "main" | "lane" | "alley", w: number, pts: { Vec2 } }
-- y1 / y2 (R06): the deck height at the local -Z / +Z end (a sloped deck between banks of different heights)
export type Bridge = {
	id: string,
	kind: "stone" | "wood",
	x: number,
	z: number,
	rot: number,
	len: number,
	w: number,
	y1: number?,
	y2: number?,
}
export type Square = { id: string, mat: string, poly: { Vec2 } }
export type Special = { id: string, kind: string, x: number, z: number, w: number, d: number, rot: number }
export type Stall = { id: string, x: number, z: number, rot: number, color: string, npc: string? }
-- R06 follow-up: a market prop (Logic/TownGen/Props.marketProp; kind of Props.MARKET_KINDS), footprint w x d (local
-- X x Z, the same as Props.marketSize), front local -Z
export type MarketProp = { kind: string, x: number, z: number, rot: number, w: number, d: number }
-- `noSign` (owner 2026-12-15): a second NPC of a building (the forge's crafters); the building's sign stands by its lead
export type Spot = { x: number, z: number, facing: number, at: string?, noSign: boolean?, floor: number? }
export type District = { id: string, style: string, poly: { Vec2 } }

export type Lot = {
	id: string,
	kind: "townhouse" | "workshopHouse" | "cottage",
	style: "burgher" | "patrician" | "craft" | "cottage",
	x: number,
	z: number,
	w: number,
	d: number,
	rot: number,
	floors: number,
	seed: number,
	arcade: boolean?,
	-- 2026-12-18 (miasto R10): a corner lot, the cross street on the "R"ight or "L"eft of its front (the corner house)
	corner: string?,
}

export type Retaining = {
	id: string,
	kind: "retaining" | "cliff" | "rampSide",
	a: Vec2,
	b: Vec2,
	top: number,
	bottom: number,
	parapet: boolean,
}

-- clear (miasto R10): { x, z, r } of the fillers standing in the garden; its own planting keeps off them
export type Garden = { id: string, kind: string, seed: number, poly: { Vec2 }, clear: { { number } }? }
-- miasto R10: a little scene in a garden (Logic/TownGen/Fillers, Data/Kit "prop:fill<Kind>"), front local -Z
export type Filler = { id: string, kind: string, x: number, z: number, rot: number, garden: string }
-- miasto R11: a green of a garden (Logic/TownGen/Greens, Data/Kit "prop:green<Kind>"), front local -Z; a hedge is a
-- row of `n` 8-stud modules along local X round (x, z)
export type Green = { id: string, kind: string, x: number, z: number, rot: number, n: number?, garden: string }
-- miasto R11: a quay set (Logic/TownGen/Quays): origin on the water's edge at the water level, local -Z to the water;
-- each part ("pier", "stairs", "barge", "crane", "bollards") at x / z in that frame, turned `rot`
export type QuayPart = { kind: string, x: number, z: number, rot: number }
export type Quay = { id: string, x: number, z: number, rot: number, parts: { QuayPart } }
-- miasto R11: a stairs up the town wall or a guard post against its inner face (Logic/TownGen/Structures): x, z on
-- the wall's centre line, local +X along the wall, local +Z into the city
export type WallStair = { id: string, kind: string, x: number, z: number, rot: number }
-- miasto R13: a piece of street furniture (Logic/TownGen/Furniture, Data/Kit "prop:street<Kind>"), front local -Z;
-- kind "signpost", "well", "trough", "bench", "postercolumn", "rainbarrels" or "peddlercart"
export type Furniture = { id: string, kind: string, x: number, z: number, rot: number }
export type Lamp = { id: string, kind: "post" | "rampLantern", x: number, z: number, rot: number? } -- W28: rot = arm toward the road
export type Field = { id: string, crop: string, rows: number, seed: number, poly: { Vec2 } }
export type OutsideRoad = {
	gate: string,
	w: number,
	pts: { Vec2 },
	bridge: { x: number, z: number, rot: number, len: number, w: number },
}

export type City = {
	size: number,
	wall: { Vec2 },
	gates: { Gate },
	terrain: Terrain,
	streets: { Street },
	bridges: { Bridge },
	squares: { Square },
	specials: { Special },
	stalls: { Stall },
	market: { MarketProp },
	-- 2026-12-16: the Rynek's paving in three tones (a poly, or a walk `pts` + `w`; TownTerrain before the squares) and
	-- its furniture (Logic/TownGen/Props plaza: "planter", "bench", "Cart", "Barrels", "Crates")
	-- (each entry { mat, poly } or { mat, pts, w }; untyped: the generated literal mixes the two shapes)
	paving: { any }?,
	plaza: { { kind: string, x: number, z: number, rot: number } }?,
	marketWays: { { id: string, a: Vec2, b: Vec2, w: number } },
	-- R06 follow-up: the Forge's water wheel (axle height y over the water, radius r; Logic/TownGen/Props)
	forgeWheel: { x: number, z: number, rot: number, y: number, r: number }?,
	boulders: { { number } }?, -- 2026-12-16: { x, z, size } in the pond round the Mage's Rock
	forgeRace: { a: { number }, b: { number }, w: number }?, -- 2026-12-16: the mill race to the Forge's wheel
	npcs: { [string]: Spot },
	spawn: Spot,
	arena: { x: number, z: number, half: number, stands: number, exit: Vec2, duel: { Vec2 } },
	selectCamera: { eye: { number }, look: { number } },
	fountain: Vec2,
	wells: { Vec2 },
	cemetery: { Vec2 },
	districts: { District },
	lots: { Lot },
	retaining: { Retaining },
	gardens: { Garden },
	fillers: { Filler }?,
	greens: { Green }?,
	quays: { Quay }?,
	wallStairs: { WallStair }?,
	furniture: { Furniture }?, -- miasto R13: Town/furniture (tools/town_furniture.luau)
	lamps: { Lamp },
	outside: {
		forestStart: number,
		windmill: { x: number, z: number, rot: number },
		farms: { { x: number, z: number, rot: number } },
		ruin: { x: number, z: number },
		roads: { OutsideRoad },
		fields: { Field },
	},
}

-- 2026-12-16: a whole Blender building (Data/Town/models.luau, Data/Town/Models/*, Logic/TownModels). Blender units.
export type ModelBox = { kind: "box", x: { number }, y: { number }, z: { number }, yaw: number?, floor: boolean? }
-- a wedge over a flight of stairs: y = { low end, high end }, z = { height there, height at the high end }, on a block
-- down to `base`; `yaw` (2026-12-16, the arena's stands) turns it about its own centre like a box
export type ModelRamp = { kind: "ramp", x: { number }, y: { number }, z: { number }, base: number, yaw: number? }
export type ModelCyl = { kind: "cyl", c: { number }, r: number, z: { number } }
export type ModelLight = {
	kind: "point" | "spot",
	p: { number },
	to: { number }?, -- spot: the point the light comes from (it shines from `to` through `p` and on)
	range: number,
	brightness: number,
	angle: number?,
	color: string,
	beam: number?, -- spot: width of a faint beam from `to` to `p`
}
export type TownModelGeo = {
	model: string, -- Assets.Kit.city.<model>
	box: { min: { number }, max: { number } }, -- the imported model's bounds (scale and pivot come from it)
	hide: { string }, -- name prefixes of meshes left out (the model's own ground: the city terrain takes it)
	interior: { box: { number }, hide: { string } }?, -- zone { x0, y0, z0, x1, y1, z1 } and meshes hidden inside
	colors: { [string]: string }, -- mesh name (without "__<Material>") -> colour
	transparent: { [string]: number },
	grid: { x0: number, y0: number, step: number, nx: number, ny: number, h: { number } }, -- ground (Blender z)
	core: { { number } }, -- footprint rects { x0, y0, x1, y1 }: nothing else stands there
	collide: { any }, -- ModelBox | ModelRamp | ModelCyl
	lights: { ModelLight },
	npcs: { [string]: { p: { number }, look: { number } } },
	sign: { number },
	arrive: { number },
	-- 2026-12-23 (miasto-lzejsze): the same building with fewer triangles (same box, mesh names and colours): it stands
	-- in `model`'s place once it is imported (Util/TownModels)
	lighter: string?,
	-- 2026-12-16 (the arena, tools/kit/arena_model.py): statues cloned from one Blender model per class
	statueModels: { [string]: ModelStatueKind }?,
	statueColors: { [string]: string }?, -- statue mesh name (without "__<Material>") -> colour
	statues: { ModelStatue }?,
	fame: TownModelFame?, -- 2026-12-16: the Hall of Fame on the Champions' Square (World/ChampionSquare)
	-- 2026-12-17 (miasto R08, the watermill): a water wheel (meshes `kolo_`) turned by the client about Blender x
	-- through its axle point `p` (radius `r`; Util/TownModels, TownFxController "wheel")
	wheel: { p: { number }, r: number }?,
}
-- 2026-12-16 (pvp.plac v04, tools/kit/town_models.py --square): the Hall of Fame built into a model. `statues` per
-- class key (Data/Classes ids): the bronze statue model (Assets.Kit.city.<model>), its box height and its box's bottom
-- centre from the feet; `boards` the 12 x 6 writing fields (centre `p`, front -Y; the 3v3 on the back);
-- `plinths` per hall ("arena" | "tourney") and bracket index: foot `p`, turn `rot` (front -Y), top height, width and
-- the plaque (centre on the front face, width, height). Blender units of the model.
export type TownModelFame = {
	statues: { [string]: { model: string, height: number, centre: { number } } },
	statueColors: { [string]: string },
	boards: { { hall: string, p: { number }, w: number, h: number, d: number } },
	plinths: {
		{
			hall: string,
			index: number,
			p: { number },
			rot: number,
			top: number,
			w: number,
			plaque: { p: { number }, w: number, h: number },
		}
	},
}
-- one statue model (Assets.Kit.city.<model>): its box height, the figure height it was built at, and its box's bottom
-- centre from the figure's feet (Blender frame of the statue)
-- (2026-12-23, miasto-lzejsze: `small` = a figure with fewer triangles, its back open, for the spots in a wall's niche
-- under Logic/TownModels.SMALL_STATUE)
export type ModelStatueKind = {
	model: string,
	height: number,
	built: number,
	centre: { number },
	small: { model: string, height: number, centre: { number } }?,
}
-- a statue spot: Blender point of the feet, turn about z (degrees), figure height (studs)
export type ModelStatue = { class: string, p: { number }, rot: number, height: number }
export type TownModelPlace = {
	id: string, -- the special building it stands for (or, without one, its own place id: 2026-12-16 miasto-R03)
	model: string,
	x: number,
	z: number,
	y: number,
	rot: number,
	blend: number,
	special: { x: number, z: number, w: number, d: number }?, -- nil: a place with no generator building
	noSign: boolean?, -- its NPCs get no signpost (the war table)
	signpost: boolean?, -- a place without an NPC of its own that still gets its signpost (the guildhall, the Trial Yard)
	sign: { number }?, -- R06: the sign's Blender point instead of the model's own (geo.sign)
	raise: boolean?, -- 2026-12-16: its ground never below the plan's (Logic/TownModels.ground)
	-- 2026-12-16: NPC spots instead of the model's own (geo.npcs: { p = { x, y, floor z }, look = { x, y } });
	-- 2026-12-22 (R14): `false` drops the model's own spot (Varek left the House of Companies for its courtyard)
	npcs: { [string]: { p: { number }, look: { number } } | false }?,
	move: { [string]: { x: number, z: number, rot: number } }?, -- other specials moved out of its way (the stable)
	-- 2026-12-16: the tags of generated Builds (Logic/TownGen) the model replaces while it is present
	props: { string }?,
	clear: { [string]: { string } },
	streets: { Street }?,
	cemetery: { Vec2 }?,
	-- 2026-12-16 (the arena): the Ristalle's sand centre moves here (city.arena with its way out and duel spots)
	arena: { x: number, z: number, exit: { number }? }?,
}
export type TownModel = TownModelPlace & { geo: TownModelGeo }
-- R06 (2026-12-16, tools/kit/bridge_models.py, Town/BridgeModels): the Blender model of a plan bridge (by its id).
-- Blender units and axes of the bridge: x east along it (the plan's local +Z end, `y2`), y north, z up, the origin its
-- middle on the water; placed at the bridge's x, z turned by rot + 90 (Logic/ModelFrame.bridge).
export type TownBridgeModel = {
	model: string, -- Assets.Kit.city.<model> (colours: Data/KitColors)
	box: { min: { number }, max: { number } }, -- the imported model's bounds (scale and pivot come from it)
	half: number, -- the half width of the walkable deck strip the slabs cover
	deck: { { number } }, -- the deck's profile { x, top } from the west end to the east end
	wheel: { p: { number }, r: number }?, -- a water wheel (meshes `_anim_wheel_`): its axle point, turning about y
	lights: { { p: { number }, range: number, brightness: number, color: string } },
	-- { kind = "slab", a = { x, top }, b = { x, top }, y = { y0, y1 }, t } (a pitched deck slab) | ModelBox
	collide: { any },
}

return nil
