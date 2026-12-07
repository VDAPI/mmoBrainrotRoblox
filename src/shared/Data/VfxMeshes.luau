--!strict
-- Blender meshes of the skill effects (owner 2026-12-07). Each is one MeshPart at ReplicatedStorage.Assets.Vfx.<name>
-- (a Model from Import 3D around it is fine); client/Vfx/MeshFx clones and pools it, and every piece that has a mesh
-- here keeps its old look when the mesh is not imported. Coordinates as built in Blender and exported to Roblox: Y up,
-- forward -Z, roughly unit size. Logic/VfxMesh turns a caller's size in studs into the part's size from the mesh's own
-- size (`axis` measured, `span` of that axis per stud of the caller's size), so a re-export at another scale still fits.
--   anchor "centre"  the bounding box's centre sits at the caller's frame
--          "base"    its bottom sits at the frame (spikes, columns, domes, auras standing on the ground)
--          "front"   its -Z face lies `front` x the caller's size ahead of the frame (a slash arc round its blow origin,
--                    the leading orb of a fire bolt whose tongues trail behind)
-- Looks only.

export type Spec = {
	axis: string, -- "x" | "z": the axis that measures the caller's size
	span: number, -- that axis' extent per stud of the caller's size (2 = a radius across X, 1 = a length along Z)
	anchor: string, -- "centre" | "base" | "front"
	front: number?, -- "front": the -Z face's distance ahead of the frame per stud of the caller's size (default 1)
	material: string, -- the default Enum.Material name
	transparency: number, -- the default transparency at full show
	timing: string, -- the default curve (timing below)
}

-- The life curve of a played mesh (Logic/VfxMesh.sample), all shares of its life:
--   from      the scale at the start (1 = the full size at once)
--   grow      the share of the life over which it grows from `from` to 1 (ease out)
--   fadeAt    the share at which it starts fading out (quad in)
--   endScale  the scale it reaches by the end of the fade
--   sink      rises from under its anchor while it grows and sinks back while it fades (spikes, crystals, columns)
export type Timing = {
	from: number,
	grow: number,
	fadeAt: number,
	endScale: number,
	sink: boolean?,
}

local VfxMeshes = {}

VfxMeshes.FOLDER = "Vfx" -- ReplicatedStorage.Assets.<FOLDER>

VfxMeshes.meshes = table.freeze({
	fx_slash = {
		axis = "x",
		span = 1.9,
		anchor = "front",
		front = 1,
		material = "Neon",
		transparency = 0.15,
		timing = "sweep",
	},
	fx_ring = { axis = "x", span = 2.16, anchor = "centre", material = "Neon", transparency = 0.1, timing = "wave" },
	fx_spikes = { axis = "x", span = 2, anchor = "base", material = "Slate", transparency = 0, timing = "rise" },
	fx_spiral = { axis = "x", span = 2, anchor = "base", material = "Neon", transparency = 0.35, timing = "hold" },
	fx_flames = { axis = "x", span = 2, anchor = "base", material = "Neon", transparency = 0.3, timing = "hold" },
	fx_shield = {
		axis = "x",
		span = 2,
		anchor = "base",
		material = "ForceField",
		transparency = 0.1,
		timing = "hold",
	},
	fx_pillar = { axis = "x", span = 2, anchor = "base", material = "Neon", transparency = 0.35, timing = "column" },
	fx_rune = { axis = "x", span = 2, anchor = "centre", material = "Neon", transparency = 0.2, timing = "hold" },
	fx_ice = { axis = "z", span = 1, anchor = "centre", material = "Glass", transparency = 0.15, timing = "pop" },
	fx_fireorb = {
		axis = "x",
		span = 2,
		anchor = "front",
		front = 1,
		material = "Neon",
		transparency = 0.05,
		timing = "pop",
	},
	fx_burst = { axis = "x", span = 2, anchor = "base", material = "Glass", transparency = 0.1, timing = "rise" },
	fx_star = { axis = "x", span = 2, anchor = "centre", material = "Neon", transparency = 0.05, timing = "pop" },
	fx_leaf = {
		axis = "z",
		span = 1,
		anchor = "centre",
		material = "SmoothPlastic",
		transparency = 0,
		timing = "hold",
	},
	fx_feather = { axis = "z", span = 1, anchor = "centre", material = "Neon", transparency = 0.2, timing = "hold" },
	fx_crack = { axis = "x", span = 2, anchor = "centre", material = "Slate", transparency = 0, timing = "hold" },
	fx_meteor = { axis = "x", span = 2, anchor = "centre", material = "Basalt", transparency = 0, timing = "hold" },
} :: { [string]: Spec })

VfxMeshes.timing = table.freeze({
	-- a ring running out over the ground: grows over its whole life, fading from a third on
	wave = { from = 0.15, grow = 1, fadeAt = 0.3, endScale = 1 },
	-- a flash, a star, a bursting crystal: quick swell, a short hold, out a little wider
	pop = { from = 0.4, grow = 0.25, fadeAt = 0.45, endScale = 1.15 },
	-- a rune, an aura, a shield, cracks: in almost at full size, held, faded at the end
	hold = { from = 0.85, grow = 0.12, fadeAt = 0.8, endScale = 1 },
	-- spikes and crystals thrust up from under the ground, held, sunk back
	rise = { from = 1, grow = 0.15, fadeAt = 0.7, endScale = 1, sink = true },
	-- a cutting arc: drawn in over the sweep, fading fast, a little wider as it goes
	sweep = { from = 0.9, grow = 0.3, fadeAt = 0.35, endScale = 1.05 },
	-- a column of light rising from the ground, then narrowing as it fades (the old pillar's 0.35 / 0.65)
	column = { from = 0.2, grow = 0.35, fadeAt = 0.35, endScale = 0.5, sink = true },
} :: { [string]: Timing })

-- Live mesh parts per device (touch without a keyboard = phone, Vfx/Pool.isTouch): past it a piece falls back to its
-- old look. Free clones kept per mesh, seconds before looking again for a mesh that was missing, seconds a stopped
-- (looping) mesh takes to fade.
VfxMeshes.maxLive = table.freeze({ desktop = 64, touch = 32 })
VfxMeshes.freePerName = 16
VfxMeshes.recheck = 5
VfxMeshes.stopFade = 0.3

-- What the pieces ask of the meshes (client/Vfx/Library, WkFx, LmHunterMage, LmShots, HazardFx):
VfxMeshes.pieces = table.freeze({
	-- fx_slash covers this many degrees of a sweep; a wider sweep lays more arcs side by side
	slashArc = 144,
	-- distance from a character's root down to its feet (auras, shields, foot runes)
	feet = 2.9,
	-- Library.shield: the dome's radius from the feet (the old bubble was 7.5 across round the body's centre; the dome
	-- must clear the head)
	shield = 4.4,
	-- Library.aura: the spiral's radius and height round a character, its turn (rad/s)
	aura = table.freeze({ radius = 1.9, height = 5, spin = 1.6 }),
	-- WkFx loops: the radius and height of the rage flames, the holy spiral and the guard dome, the foot rune's radius
	loop = table.freeze({ flames = 1.8, flameHeight = 2.4, spiral = 1.8, spiralHeight = 4.6, dome = 2.6, rune = 2.5 }),
	-- leaves (Library.leafBurst) and feathers (WkFx.wkFeathers): how many, their length (studs), how high they are
	-- thrown / fall from, how far out and how long they flutter
	leaves = table.freeze({ count = 7, simple = 3, length = 0.7, rise = 3.5, spread = 2.6, life = 1.4 }),
	feathers = table.freeze({ count = 9, simple = 3, length = 0.8, fall = 4, spread = 2.4, life = 1.8 }),
	-- the camera-facing star of a hit (Library.impactFlash) against the flash's size, and its life
	star = table.freeze({ scale = 0.55, seconds = 0.14 }),
	-- ice crystals bursting from the ground (Library.frostBlast, LmHunterMage.lmIceSpikes): radius per size, life
	burst = table.freeze({ radius = 1.3, seconds = 0.75 }),
	-- the Mage's fire orb (Library.projectile with `flame`) and an ice shard: the orb's radius and the shard's length
	-- per projectile size
	fireorb = 0.55,
	shard = 1.9,
	-- a boss's fire orb against its hit radius, an icicle's length
	hazardOrb = 0.8,
	icicle = 3.8,
	iceLob = 4.5,
})

return VfxMeshes
