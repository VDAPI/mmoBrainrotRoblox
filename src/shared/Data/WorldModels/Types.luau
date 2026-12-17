--!strict
-- Types of the open world's landmark models (Data/WorldModels; generated geometry: tools/kit/world_models.py).

-- The model's own data (Data/WorldModels/Models/<name>.luau), Blender units and axes: x right, y back, z up, the
-- front faces -Y; the origin is where the placement stands (Logic/ModelFrame turns it into the world).
export type Light = { p: { number }, range: number, brightness: number, color: string, lamp: boolean }
export type Geo = {
	model: string, -- ReplicatedStorage.Assets.Kit.world.<model> (Import 3D, sorted by tools/studio/sort_imports)
	box: { min: { number }, max: { number } }, -- the imported model's bounds (scale and pivot come from it)
	tris: number,
	colors: { [string]: string }, -- mesh name (without "__<Material>") -> colour
	transparent: { [string]: number },
	shadowless: { string }, -- mesh names that cast no shadow (the volcano's plume)
	collide: { any }, -- { kind = "box" | "ramp" | "cyl", ... } as Data/Town/Types (Util/TownModels.collide)
	lights: { Light }, -- lamp = true: a lantern, lit at night only (TownFxController "lamp", Util/LightBudget)
	spin: { prefix: string, p: { number } }?, -- meshes turning about the axis along Blender y through `p` (sails)
}

-- How the model meets the ground (World/WorldModelWriter): the base height is the lowest terrain (a ray down, water
-- skipped unless `water`) under the `samples` (Blender (x, y) points of the model) less `sink`; or the fixed world
-- height `y` (a backdrop past the world's edge stands over no terrain).
export type Ground = { samples: { { number } }?, water: boolean?, sink: number?, y: number? }

-- A terrain pad round the Blender point (x, y): the ground is set to `h` studs over the base within `rIn` and eases
-- back into the existing ground by `rOut` (a knoll, a levelled foot, a bank under a ramp's end).
export type Pad = { x: number, y: number, rIn: number, rOut: number, h: number, material: string }

-- Where it stands. Exactly one of `at` (map-relative studs on `map`, its open-world offset), `world` (world studs) or
-- `way` (on a walked way of Data/WorldWays: at the position { segment, t } or where its pass's river crosses it; the
-- Blender point `anchor` of the model stands there and the model's +Y points along the way). Turned by `rot` (the
-- city convention: the front, Blender -Y, faces (-sin rot, -cos rot)) or to face the world point `faceTo`.
export type Placement = {
	id: string,
	model: string,
	map: string, -- the region it belongs to (Data/Maps id)
	role: "landmark" | "backdrop" | "pass",
	at: { x: number, z: number }?,
	world: { x: number, z: number }?,
	way: { id: string, at: { number }?, river: boolean?, anchor: { number }? }?,
	rot: number?,
	faceTo: { number }?,
	ground: Ground,
	pads: { Pad },
	-- the generators keep trees, rocks and props this many studs from the origin (Logic/WorldModels.clearings)
	clear: number?,
	-- streamed to every player wherever they are (a backdrop seen from across the world; Roblox streaming radius 512)
	persistent: boolean,
	-- pass models: the half-width of the way's floor the collision keeps free (default: the way's `half`), or for a
	-- gate across the way the clear `width` and `height` its passage keeps (tests/worldmodels.spec)
	walk: number?,
	gate: { width: number, height: number }?,
	-- placeholder parts this model replaces (a folder under Workspace.World and the part names in it)
	replaces: { folder: string, names: { string } }?,
}

return nil
