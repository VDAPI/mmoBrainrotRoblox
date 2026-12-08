--!strict
-- The face parts Util/AvatarBuild draws from parts (pure data, so tests read it in Lune): W10 beards, and (owner
-- 2026-12-07, look shop) the head details and the face paints without an image. Looks only.

-- W10: facial hair from parts in the hair colour, placed from the face's front attachment (FaceFrontAttachment: the
-- nose tip; +Y up, -Z out of the face): { width, height, depth, x, y, z, shape, transparency? } in head widths.
-- Shapes: "block", "ball" and "round" (owner 2026-12-07: a sphere mesh stretched to the size; owner 2026-12-08: a
-- "ball" too, a Ball part ignored the size). Owner 2026-12-08: only the fallback now: with the face kit imported
-- (Data/FaceKit) the beards and details are the Blender models welded to the head.
local BEARDS: { [string]: { { any } } } = {
	-- owner 2026-12-07: seven more (the look shop sells five of them)
	beard_stubble = {
		{ 0.62, 0.2, 0.05, 0, -0.4, 0.0, "block", 0.55 },
		{ 0.1, 0.22, 0.05, -0.29, -0.24, 0.02, "block", 0.55 },
		{ 0.1, 0.22, 0.05, 0.29, -0.24, 0.02, "block", 0.55 },
	},
	beard_chinstrap = {
		{ 0.58, 0.07, 0.1, 0, -0.48, 0.05, "block" },
		{ 0.07, 0.34, 0.12, -0.3, -0.3, 0.08, "block" },
		{ 0.07, 0.34, 0.12, 0.3, -0.3, 0.08, "block" },
	},
	beard_handlebar = {
		{ 0.4, 0.07, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.08, 0.14, 0.08, -0.23, -0.1, 0.02, "round" },
		{ 0.08, 0.14, 0.08, 0.23, -0.1, 0.02, "round" },
	},
	beard_muttonchops = {
		{ 0.36, 0.07, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.15, 0.34, 0.2, -0.3, -0.24, 0.12, "round" },
		{ 0.15, 0.34, 0.2, 0.3, -0.24, 0.12, "round" },
	},
	beard_forked = {
		{ 0.36, 0.08, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.6, 0.26, 0.3, 0, -0.32, 0.17, "round" },
		{ 0.14, 0.36, 0.14, -0.1, -0.56, 0.1, "round" },
		{ 0.14, 0.36, 0.14, 0.1, -0.56, 0.1, "round" },
	},
	beard_braided = {
		{ 0.36, 0.08, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.66, 0.3, 0.34, 0, -0.32, 0.19, "round" },
		{ 0.17, 0.16, 0.17, 0, -0.52, 0.1, "round" },
		{ 0.15, 0.15, 0.15, 0, -0.65, 0.1, "round" },
		{ 0.13, 0.14, 0.13, 0, -0.77, 0.1, "round" },
	},
	beard_twinbraids = {
		{ 0.36, 0.08, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.6, 0.24, 0.3, 0, -0.32, 0.17, "round" },
		{ 0.13, 0.14, 0.13, -0.13, -0.5, 0.1, "round" },
		{ 0.12, 0.13, 0.12, -0.13, -0.62, 0.1, "round" },
		{ 0.11, 0.12, 0.11, -0.13, -0.73, 0.1, "round" },
		{ 0.13, 0.14, 0.13, 0.13, -0.5, 0.1, "round" },
		{ 0.12, 0.13, 0.12, 0.13, -0.62, 0.1, "round" },
		{ 0.11, 0.12, 0.11, 0.13, -0.73, 0.1, "round" },
	},
	beard_moustache = {
		{ 0.34, 0.07, 0.12, 0, -0.15, 0.02, "block" },
	},
	beard_goatee = {
		{ 0.3, 0.07, 0.1, 0, -0.15, 0.02, "block" },
		{ 0.18, 0.2, 0.14, 0, -0.33, 0.04, "ball" },
	},
	beard_short = {
		{ 0.34, 0.07, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.6, 0.24, 0.3, 0, -0.32, 0.17, "ball" },
	},
	beard_full = {
		{ 0.36, 0.08, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.74, 0.32, 0.4, 0, -0.32, 0.22, "ball" },
		{ 0.5, 0.26, 0.26, 0, -0.44, 0.12, "ball" },
	},
	beard_long = {
		{ 0.36, 0.08, 0.12, 0, -0.15, 0.02, "block" },
		{ 0.72, 0.3, 0.38, 0, -0.32, 0.21, "ball" },
		{ 0.38, 0.55, 0.22, 0, -0.62, 0.12, "ball" },
	},
	-- owner 2026-12-08: three more (modelled in Blender, Data/FaceKit; these parts only until the kit is imported)
	beard_vandyke = {
		{ 0.34, 0.07, 0.1, 0, -0.15, 0.02, "round" },
		{ 0.14, 0.26, 0.12, 0, -0.36, 0.04, "round" },
	},
	beard_bushy = {
		{ 0.4, 0.09, 0.14, 0, -0.15, 0.03, "round" },
		{ 0.82, 0.36, 0.44, 0, -0.32, 0.24, "round" },
		{ 0.58, 0.3, 0.3, 0, -0.48, 0.14, "round" },
	},
	beard_sage = {
		{ 0.38, 0.08, 0.12, 0, -0.15, 0.02, "round" },
		{ 0.72, 0.3, 0.38, 0, -0.32, 0.21, "round" },
		{ 0.4, 0.75, 0.22, 0, -0.72, 0.12, "round" },
	},
}

-- Owner 2026-12-07 (look shop): the colours of the head details (looks only)
local DETAIL_COLORS: { [string]: string } = {
	gold = "#C9A45C",
	silver = "#B8BEC6",
	leather = "#3A2A1E",
	cloth = "#6E2E22",
	gem = "#4A8FE7",
	quill = "#E8E0CC",
	tip = "#4A3A2A",
	lens = "#E8F0F4",
}

-- Owner 2026-12-07 (look shop): the head details (Data/ClassLooks.DETAILS) and the face paints drawn from parts
-- (Data/ClassLooks.PAINTS without an image in Data/BodyLooks.paints), placed from the centre of the head in head sizes
-- (x, y, z; +Y up, -Z the face): { width, height, depth, x, y, z, shape, colour, transparency?, tilt? } with the
-- colour a DETAIL_COLORS key or "hair" (the hair colour) / "paint" (the paint colour), the tilt a turn about the
-- head's Z axis in radians.
local DETAILS: { [string]: { { any } } } = {
	detail_headband = {
		{ 1.05, 0.1, 1.05, 0, 0.27, 0, "block", "cloth" },
		{ 0.16, 0.14, 0.1, 0.14, 0.25, 0.55, "round", "cloth" },
	},
	detail_circlet = {
		{ 1.04, 0.05, 1.04, 0, 0.3, 0, "block", "gold" },
		{ 0.1, 0.13, 0.06, 0, 0.31, -0.53, "round", "gem" },
	},
	detail_earrings = {
		{ 0.07, 0.07, 0.07, -0.53, -0.12, 0, "round", "gold" },
		{ 0.05, 0.11, 0.05, -0.53, -0.22, 0, "round", "gold" },
		{ 0.07, 0.07, 0.07, 0.53, -0.12, 0, "round", "gold" },
		{ 0.05, 0.11, 0.05, 0.53, -0.22, 0, "round", "gold" },
	},
	detail_eyepatch = {
		{ 0.24, 0.2, 0.04, 0.2, 0.06, -0.52, "block", "leather" },
		{ 1.03, 0.035, 1.03, 0, 0.1, 0, "block", "leather", 0, 0.12 },
	},
	detail_feather = {
		{ 0.05, 0.5, 0.14, 0.53, 0.38, 0.12, "block", "quill", 0, -0.35 },
		{ 0.06, 0.12, 0.15, 0.62, 0.6, 0.12, "round", "tip", 0, -0.35 },
	},
	detail_beads = {
		{ 0.07, 0.36, 0.07, -0.48, -0.12, -0.25, "block", "hair" },
		{ 0.1, 0.08, 0.1, -0.48, -0.04, -0.25, "round", "gold" },
		{ 0.1, 0.08, 0.1, -0.48, -0.22, -0.25, "round", "silver" },
		{ 0.07, 0.36, 0.07, 0.48, -0.12, -0.25, "block", "hair" },
		{ 0.1, 0.08, 0.1, 0.48, -0.04, -0.25, "round", "gold" },
		{ 0.1, 0.08, 0.1, 0.48, -0.22, -0.25, "round", "silver" },
	},
	detail_monocle = {
		{ 0.22, 0.22, 0.03, -0.2, 0.06, -0.53, "round", "lens", 0.45 },
		{ 0.24, 0.24, 0.02, -0.2, 0.06, -0.52, "round", "gold" },
		{ 0.02, 0.32, 0.02, -0.33, -0.12, -0.52, "block", "gold" },
	},
}

local PAINT_SHAPES: { [string]: { { any } } } = {
	paint_band = {
		{ 0.98, 0.16, 0.02, 0, 0.08, -0.5, "block", "paint" },
	},
	paint_cheeks = {
		{ 0.15, 0.045, 0.02, -0.28, -0.04, -0.5, "block", "paint" },
		{ 0.15, 0.045, 0.02, -0.28, -0.13, -0.5, "block", "paint" },
		{ 0.15, 0.045, 0.02, 0.28, -0.04, -0.5, "block", "paint" },
		{ 0.15, 0.045, 0.02, 0.28, -0.13, -0.5, "block", "paint" },
	},
	paint_chin = {
		{ 0.05, 0.2, 0.02, -0.11, -0.37, -0.5, "block", "paint" },
		{ 0.05, 0.2, 0.02, 0, -0.37, -0.5, "block", "paint" },
		{ 0.05, 0.2, 0.02, 0.11, -0.37, -0.5, "block", "paint" },
	},
	paint_half = {
		{ 0.47, 0.94, 0.02, -0.245, 0, -0.5, "block", "paint", 0.15 },
	},
}

return table.freeze({
	BEARDS = table.freeze(BEARDS),
	DETAILS = table.freeze(DETAILS),
	PAINT_SHAPES = table.freeze(PAINT_SHAPES),
	DETAIL_COLORS = table.freeze(DETAIL_COLORS),
})
