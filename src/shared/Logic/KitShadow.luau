--!strict
-- 2026-12-23 (miasto-plynnosc): which meshes of the city's Blender models cast a shadow (Util/KitAssets,
-- tools/TownCells). A model of 100 studs is up to 100 meshes and each was drawn into the shadow map again, also the
-- ones that lie flat on another mesh of the same model (moss, soot, stains, joints, painted signs) or are smaller than
-- the generator's own parts that cast none (2 studs, Util/BlueprintBuild): their shadow falls inside the shadow of
-- what they lie on. Mesh names are the art's `<part>__<Material>`. Pure (no Roblox API).

local KitShadow = {}

-- The longest side (studs) under which a mesh casts no shadow.
KitShadow.MIN_SIDE = 2

-- Words of a mesh's name (between "_") that mean a skin on another mesh. "fuga" (joints), "mgla" (mist) and Neon cast
-- none since R14 (Util/KitAssets.paintNamed).
KitShadow.SKIN = table.freeze({
	ryp = true, -- miasto R37: the slabs in the Rynek's floor
	mech = true,
	mech2 = true,
	moss = true,
	porost = true,
	porosty = true,
	sadza = true,
	soot = true,
	zaciek = true,
	zacieki = true,
	smuga = true,
	brud = true,
	plama = true,
	plamy = true,
	bloto = true,
	cien = true,
	joint = true,
	mortar = true,
	fugi = true,
	otwor = true,
	szczeliny = true,
	slit = true,
	napis = true,
	runa = true,
	rune = true,
	glyph = true,
	farba = true,
	zboze = true, -- miasto R24: the crops of the fields and the ploughed furrows
	mlode = true,
	bruzdy = true,
	trzcina = true, -- miasto R23: reeds (no shadow, like the grass)
	palka = true,
	trawa = true,
	trawa5 = true,
	darn5 = true,
	kepa1 = true, -- miasto R30: the clumps on the paving's edges
	kepa2 = true,
	kepa3 = true,
}) :: { [string]: boolean }

-- Does the mesh `name` cast a shadow (its size apart)? A name without a material (a pack's model) always does.
function KitShadow.casts(name: string): boolean
	local base = string.match(name, "^(.-)__%a+$")
	if not base then
		return true
	end
	for word in string.gmatch(base, "[^_]+") do
		if KitShadow.SKIN[word] then
			return false
		end
	end
	return true
end

return KitShadow
