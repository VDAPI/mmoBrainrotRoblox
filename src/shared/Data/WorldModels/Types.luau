--!strict
-- Types of the open world's landmark models (Data/WorldModels; generated geometry: tools/kit/world_models.py).

-- The model's own data (Data/WorldModels/Models/<name>.luau), Blender units and axes: x right, y back, z up, the
-- front faces -Y; the origin is where the placement stands (Logic/ModelFrame turns it into the world).
export type Light = { p: { number }, range: number, brightness: number, color: string, lamp: boolean }
-- 2026-12-23: a turning group: the meshes named `prefix...` turn about the axis along Blender y through `p`, `speed`
-- degrees a second (TownFxController; default the sails' own; negative turns the other way)
export type Spin = { prefix: string, p: { number }, speed: number? }
-- R05: a client effect at a Blender point (TownFxController: "smoke" a chimney's smoke in `color`, "fire" flames)
export type Fx = { kind: string, p: { number }, color: string? }
-- R05: one piece of a set (the outposts' gate, wagon, stable, board, signpost, campfire): its meshes are the template's
-- whose names start with `mesh`; its own frame is the art's layout point `origin` turned by `yaw` (degrees,
-- counter-clockwise from above); `size` and the collision, lights and effects are in that frame.
export type Piece = {
	mesh: string,
	origin: { number },
	yaw: number,
	size: { min: { number }, max: { number } },
	collide: { any },
	lights: { Light },
	fx: { Fx }?,
}
-- 2026-12-23: the model's own ground mesh as heights (Blender z) at the grid points (x + i * step, y + j * step), row by
-- row (`nx` points a row, false: no ground there). The terrain under the model is drawn along it (after the pads:
-- Logic/WorldModels.reliefHeight), so a player walks the model's banks, mounds and pond beds on real ground.
export type Relief = { x: number, y: number, step: number, nx: number, z: { number | boolean } }
export type Geo = {
	model: string, -- ReplicatedStorage.Assets.Kit.world.<model> (Import 3D, sorted by tools/studio/sort_imports)
	box: { min: { number }, max: { number } }, -- the imported model's bounds (scale and pivot come from it)
	tris: number,
	-- R08: the largest single MeshPart's triangles (the monster camps are over the one-mesh budget as a whole, each of
	-- their meshes under it; tests/worldmodels.spec)
	meshMax: number?,
	colors: { [string]: string }, -- mesh name (without "__<Material>") -> colour
	transparent: { [string]: number },
	shadowless: { string }, -- mesh names that cast no shadow (the volcano's plume)
	-- { kind = "box" | "ramp" | "cyl", ... } as Data/Town/Types (Util/TownModels.collide); R13: "truss" a box that is a
	-- climbable TrussPart (the old quarry's ladders and scaffold posts)
	collide: { any },
	lights: { Light }, -- lamp = true: a lantern, lit at night only (TownFxController "lamp", Util/LightBudget)
	spin: { Spin }?, -- meshes turning about an axis along Blender y (sails, mill wheels)
	fx: { Fx }?,
	relief: Relief?,
	-- R05: a set's pieces (the template holds them all in the art's layout; each piece is placed on its own)
	pieces: { [string]: Piece }?,
	-- R05: the geometry of one piece (Logic/WorldModels.pieceGeo): only the meshes named `piece...` stay, the template
	-- placed so the piece's frame is the placement's (`origin`, `yaw` as Piece)
	piece: string?,
	origin: { number }?,
	yaw: number?,
	scale: number?, -- 2026-12-23: how many times the art's size its numbers are (Logic/WorldModels.scaledGeo; nil: 1)
}

-- How the model meets the ground (World/WorldModelWriter): the base height is the lowest terrain (a ray down, water
-- skipped unless `water`) under the `samples` (Blender (x, y) points of the model) less `sink`; or the fixed world
-- height `y` (a backdrop past the world's edge stands over no terrain).
export type Ground = { samples: { { number } }?, water: boolean?, sink: number?, y: number? }

-- A terrain pad round the Blender point (x, y): the ground is set to `h` studs over the base within `rIn` and eases
-- back into the existing ground by `rOut` (a knoll, a levelled foot, a bank under a ramp's end).
-- 2026-12-23 `keep`: the ground keeps the material it has (a road through a village's levelled green stays a road);
-- `material` then only where nothing solid was found
-- 2026-12-24 `over`: drawn after the model's own relief (Geo.relief) and only where it is higher: a drift, a bank on it
export type Pad = {
	x: number,
	y: number,
	rIn: number,
	rOut: number,
	h: number,
	material: string,
	keep: boolean?,
	over: boolean?,
}

-- R09: a hole cut into the terrain round the Blender point (x, y) (after the pads): an ellipse of the semi-axes rx, ry
-- (or with `rect` the rectangle of those half-sizes) where the ground goes down to `depth` studs under the base,
-- rising back to the old ground over the outer `edge` part of its radius (0..1; 0: a sheer cut), so a model's own
-- floor below its base shows (the oasis's dried basin, the crypt's stairs down a cut in the ruins' ground).
-- `bank` (a rect hole): the last studs before its +x end rise from the floor to the ground, a way out on foot.
export type Hole = {
	x: number,
	y: number,
	rx: number,
	ry: number,
	depth: number,
	rect: boolean?,
	edge: number?,
	bank: number?,
	top: number?, -- 2026-12-23: how high over the base the ground above it goes too (64; a hall cut into a hill)
	water: number?, -- 2026-12-24: filled with water up to this height over the base (a fall's basin)
}

-- Where it stands. Exactly one of `at` (map-relative studs on `map`, its open-world offset), `world` (world studs) or
-- `way` (on a walked way of Data/WorldWays: at the position { segment, t } or where its pass's river crosses it; the
-- Blender point `anchor` of the model stands there and the model's +Y points along the way). Turned by `rot` (the
-- city convention: the front, Blender -Y, faces (-sin rot, -cos rot)) or to face the world point `faceTo`.
export type Placement = {
	id: string,
	model: string,
	map: string, -- the region it belongs to (Data/Maps id)
	-- 2026-12-23 "hall": the inside of a tunnel way's hall under the mountains (`tunnel`), on the hall's floor (a fixed
	-- `ground.y`: a ray from above meets the mountain); no pads, holes or clearing: the hall's own pits are cut by
	-- World/TunnelWriter (Data/Terrain/Tunnels Hall.shafts)
	-- 2026-12-24 "dressing": a few small pieces of a set (`pieces`, `gateless`) on the rims of another placement's bare
	-- plaza and Elite's place (`dresses`): Data/WorldModels/Dressing, checked piece by piece in tests/worldmodels_dressing.spec
	role: "landmark" | "backdrop" | "pass" | "outpost" | "watch" | "camp" | "hall" | "dressing",
	-- role "dressing": the placement (its id) whose place these pieces dress. They stand in ITS frame, its pieces' `at` in
	-- WORLD studs of it (what world_audit's dumps print, no matter its `scale`), at the pieces' own size: they move and
	-- turn with it and carry no `at`, `rot`, `scale`, pads or clearing of their own (they stand on
	-- ground the generators leave bare: the specs check that nothing of theirs is in them).
	dresses: string?,
	tunnel: string?, -- role "hall": the tunnel (Data/Terrain/Tunnels id) with the hall whose `model` this is
	-- 2026-12-23: wired before the owner's rating (docs/zespol/swiat/PRZYGOTOWANE.md): its GLB waits in
	-- art/zespol/swiat/<model>/import, not in do_importu; counted apart in tests/worldmodels.spec
	-- (tests/fixtures/preparedModels), so each such model can be dropped alone; the mark goes when the model is accepted (tools/swiat/wydaj_przygotowane.py)
	prepared: boolean?,
	-- 2026-12-25: meshes of the model left out where it stands (their names without "__<Material>"): plants that hide the
	-- monsters (Logic/LowCover)
	leave: { string }?,
	at: { x: number, z: number }?,
	world: { x: number, z: number }?,
	way: { id: string, at: { number }?, river: boolean?, anchor: { number }? }?,
	rot: number?,
	faceTo: { number }?,
	-- 2026-12-23: the whole placed model this many times the art's size (default 1): its mesh, collision, ladders, lights,
	-- relief, and every art length of this record (samples, sink, anchor, pads, holes, clear, gate, walk, deck, fishing,
	-- camp, the set's pieces). Everything here stays in the ART'S studs; Logic/WorldModels.active hands it out in world
	-- studs (docs/zespol/swiat/WIEKSZE-MIEJSCA.md). Not for role "hall" (its pits are cut by World/TunnelWriter).
	scale: number?,
	-- 2026-12-23: collision pieces more than the art's (as Geo.collide, the art's studs), for what an enlarged model gets: a
	-- ramp before a step over 2.2 now, a box in a hollow nobody jumps out of any more. Invisible: only where the player
	-- does not see a gap under it.
	fill: { any }?,
	ground: Ground,
	pads: { Pad },
	-- R09: holes cut into the terrain (Hole)
	holes: { Hole }?,
	-- the generators keep trees, rocks and props this many studs from the origin (Logic/WorldModels.clearings)
	clear: number?,
	-- 2026-12-23: a place of a crooked shape (the Crows' Field): these circles { x, y, r } (Blender) instead of the one
	-- round its origin (Logic/WorldModels.clearings)
	clears: { { number } }?,
	-- 2026-12-25: circles { x, y, r } (art studs) no generated tree stands in, so the place is seen from its way in; rocks
	-- and props may (Logic/WorldModels.views, read by Logic/DuskwoodGen)
	views: { { number } }?,
	-- 2026-12-23: a place monsters roam through between its solid things: a circle { x, y, r } (Blender) round each of
	-- them, 6 studs and more past its walls, where no group spawns and no pack walks (Data/Areas `avoid` takes them:
	-- Logic/WorldModels.keepOff) instead of one circle over the whole place
	keep: { { number } }?,
	-- streamed to every player wherever they are (a backdrop seen from across the world; Roblox streaming radius 512)
	persistent: boolean,
	-- pass models: the half-width of the way's floor the collision keeps free (default: the way's `half`), or for a
	-- gate across the way the clear `width` and `height` its passage keeps (tests/worldmodels.spec)
	-- R05: a gate on a region's road (no way): `approach` studs either side of it the road stays inside the passage (0:
	-- the road ends before it, its end in front of the passage)
	walk: number?,
	gate: { width: number, height: number, approach: number? }?,
	-- placeholder parts this model replaces (a folder under Workspace.World and the part names in it)
	replaces: { folder: string, names: { string } }?,
	-- R05: the generator's Builds of `map` (by name) the model stands for: the server's shell and the client's detail
	-- leave them out while the model is imported (Util/TownModels.skipWorld)
	replacesBuilds: { string }?,
	-- R05: the sites (Data/Areas) the model stands for (their avoid circles and the 30-stud distance do not apply to
	-- it) and the NPC places inside it (kept off its collision instead of 20 studs away; tests/worldmodels.spec)
	sites: { string }?,
	spots: { string }?,
	-- R11: a road of the map (its index in Data/Areas `roads`) that runs through the model on the model's own walk
	-- (the lava forge: over its bridge, the crossing's stone bridge it stands for); the roads' distance does not apply
	-- to it, the road keeps off the model's collision instead (tests/worldmodels.spec R11)
	throughRoad: number?,
	-- R12: more such roads (the misty crossroads: the main road and the village road meet at its signpost)
	throughRoads: { number }?,
	-- R12: the collision pieces whose top is at most `deck` studs over the base are walked floors, not walls: a gate's
	-- passage runs over them (the giants' bridge and stair) and the NPC places inside stand on them (the crossroads'
	-- bowl and terrace; tests/worldmodels.spec)
	deck: number?,
	-- R05 outposts (role "outpost"): the outpost (Data/Outposts id) and the set's pieces besides the gate, which stands
	-- at the placement itself (the road's middle under it): each at the gate frame's Blender point `at` turned by `yaw`
	-- (degrees, counter-clockwise from above) on the ground under its own footprint
	outpost: string?,
	pieces: { SetPiece }?,
	-- the set stands without its gate, only its `pieces` round the placement's point (the Fisher's Haven's wagon)
	gateless: boolean?,
	piece: string?, -- an expanded piece's own placement (Logic/WorldModels.active)
	-- 2026-12-26: what the set wears in this land (a key of Data/WorldModels `looks`): its own colours of roofs, cloth and
	-- walls, and over every piece the land's piece `<look>_<piece>` of the look's model, once that file is imported
	look: string?,
	-- an expanded land's piece: the id of the placement it lies on; it stands at that one's base and only together with it
	over: string?,
	-- R06 the field watch (role "watch"): the site (Data/FieldWatch id) whose tower the set is, the land (Data/Lands id)
	-- it stands on (nil: the city's square), and for an expanded piece whether it is a wall run of the gate (`wall`):
	-- the walls close the road's floor either side of the gate's passage (tests/fieldwatch.spec)
	fieldWatch: string?,
	land: string?,
	wall: boolean?,
	-- R08 the monster camps (role "camp"): the home of a hunting ground's monsters (docs/zespol/swiat/PLAN.md §10-§11)
	camp: Camp?,
	-- R09: the fishing spots on the model's deck (a placement on a fixed `ground.y`: the fisher's haven's jetty)
	fishing: Fishing?,
}

-- R09: a model's own fishing spots (Data/GatherNodes `kind`): where the angler stands on the deck (Blender { x, y } at
-- the deck's top `deck` over the base) and the way the line goes ({ dx, dy }: the buoys float that way, over water).
-- R10 `hole`: the spots fish through ice holes of this radius (the trappers' camp): { dx, dy } reaches the hole's middle
-- and the buoys float in the hole there (Services/GatherService), not out over open water.
export type Fishing = { kind: string, deck: number, spots: { { number } }, hole: number? }

-- R08: a monster camp's hunting ground (Data/Areas id) and the kind leading its camp group, the open plazas inside its
-- walls (Blender { x, y, r }: the camp group stands in the first, nothing collides in any), its gate (the Blender
-- point in the passage) and the Blender point before the gate where the way in starts (`door`).
export type Camp = {
	area: string,
	kind: string,
	plaza: { { number } },
	gate: { number },
	door: { number },
	elite: CampElite?,
	-- 2026-12-23: an open place { x, y, r, h } (Blender) on a floor of the model `h` studs over the base (the giants' upper
	-- court): the area's second own group waits there as the first does in the plaza (Logic/SpawnerPlan). Only for a
	-- placement on a fixed `ground.y`.
	upper: { number }?,
	-- 2026-12-24: who that second group is (default the camp's `kind`): the dragonspawn before their terrace (h under 0: the
	-- floor of the lair's bowl)
	upperKind: string?,
}

-- 2026-12-23: the elite's own place in the camp: the free circle { x, y, r } (Blender) round it. "elite": one Elite of
-- `kind` (default the camp's) more in the area (Logic/AreaSpawns.placeElites); "elite2": the area's Elite II hideout
-- stands here (Data/Areas `lairs`: WorldModels.hideout gives it this circle), no monster more.
export type CampElite = { x: number, y: number, r: number, variant: "elite" | "elite2", kind: string? }

-- R05: one piece of a set's placement besides its gate: the gate frame's Blender point `at` it stands on, turned by
-- `yaw` (degrees, counter-clockwise from above); R06 `wall`: a wall run of the gate (Placement.wall).
-- `sink`: this piece's own `ground.sink`, instead of the placement's (the wagon's paving, level with the ground).
export type SetPiece = { piece: string, at: { number }, yaw: number, wall: boolean?, sink: number? }

-- 2026-12-26: a land's look of a set (Placement.look): `colors` by the last part of a mesh's name ("dach": every roof),
-- `model`: the file with the land's own pieces.
export type Look = { model: string, colors: { [string]: string } }

return nil
