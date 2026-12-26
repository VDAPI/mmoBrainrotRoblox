--!strict
-- Studio helper (2026-12-07): after Import 3D of the files in Downloads\do_wgrania\DO_IMPORTU (any number at once),
-- copy this whole file into View -> Command Bar and press Enter (Edit mode, not Play). It finds every imported model in
-- Workspace and moves it, under its file name, into the folder the game reads:
--   kit_*, npc_*   -> ReplicatedStorage.Assets.ClassLooks   (outfit kits of classes, shop and NPCs)
--   pet_*          -> ReplicatedStorage.Assets.Pets
--   face_kit       -> ReplicatedStorage.Assets.FaceLooks    (beards, head details and face masks, 2026-12-08)
--   face_b_heads, face_b_hair, face_b_beards, face_b_heads_k, face_b_hair_k (the women's)
--                  -> ReplicatedStorage.Assets.FaceLooks    (2026-12-23, tools/postac/glowa, Data/HeadB: the sculpted
--                     heads, their hairstyles, brows, beards and details; their textures stay, painted over the part's
--                     colour: AlphaMode Overlay)
--   fx_*, lu_*     -> ReplicatedStorage.Assets.Vfx          (the MeshPart itself)
--   vein_*, bush_* -> ReplicatedStorage.Assets.Gather
--   loot_*         -> ReplicatedStorage.Assets.Loot         (the loot pouch and chest, 2026-12-09)
--   weapons_*      -> ReplicatedStorage.Assets.Weapons.<name> (2026-12-25, tools/weapons/forge: a theme's 24 held items and
--                     their ornaments `<item>_r2` .. `_r5`; a Folder with every mesh right in it, named after its item)
--   gear_*         -> ReplicatedStorage.Assets.MountGear    (2026-12-13: skinned armour/banners of the mount looks,
--                     tools/mountgear; named after its mesh `gear_mountskin_<look>`, Util/MountGear fits it)
--   <folder>_<prop>_NN (common_barrel_01, city_wall_01; R10 also city_townhouse_*, city_fill_*;
--                  R11 city_quay_*_01, city_garden_*_01, city_wallstairs_01, city_wallguard_01;
--                  R12 city_gate_03, city_guardhouse_01, city_granary_01;
--                  R13 city_tower_03, city_tower_04, city_gate_04, city_street_*_01;
--                  R14 city_scriptorium_01, city_guildbanners_01, city_oblivionshrine_01, city_stallsign_*_01;
--                  R15 city_wagonstation_01; R16 city_trainingyard_01; R17 city_wall_03, city_wall_04;
--                  R18 city_retain_*_01/_02; R19 city_watergate_01, city_stairs_healer_01, city_ramprail_01/_02,
--                  city_ramppost_01, city_ramppaving_01, city_rampsill_01; R20 city_grave_*_03/_04/_05;
--                  R21 city_tree_*_01/_02, city_bush_01/_02,
--                  city_drawbridge_01/_02, city_fame_03, city_planter_a_03, city_planter_b_03;
--                  R22 city_cliff_*_01, city_topiary_*_01, city_sundial_01, city_stag_01, city_vinerow_01, city_herbbed_01,
--                  city_barn_01, city_forgewheel_01, city_alchemy_cauldron_01;
--                  R23 city_fence*_04/_04b, city_cart_04, city_woodpile_04, city_haystack_04, city_signpost_04,
--                  city_flowers_*_01, city_grass_ears_01, city_boulder_*_01, city_reeds_01, city_lilies_01;
--                  R24 city_grain_a/b_01, city_youngcrop_01, city_stook_01, city_haybale_01, city_furrows_01,
--                  city_hedge_a/b_01, city_fieldwall_a/b_01, city_scarecrow_01/_01b, city_stile_01, city_fieldgate_01;
--                  city_garden_hedge_lt_01, city_streetlamp_lt_01, city_arena_lt_01, city_arena<class>_lt_01,
--                  city_townhouse_<3f|2f|narrow>_lt_01, city_<cottage|workshop|patrician|corner>_lt_01)
--                  -> ReplicatedStorage.Assets.Kit.<folder> (map props; a GLB
--                     by its `<name>__ref` marker, an FBX by its own name or its mesh's; leaf and petal plants get
--                     AlphaMode.Transparency)
--   body_b, kb_*   -> ReplicatedStorage.Assets.BodyB (2026-12-16, tools/postac/roblox_b.py: body B, the slim R15 body,
--                     its parts renamed from `<Part>_Geo`, the skin showing through the texture: AlphaMode Overlay;
--                     the B outfits' kits of stand-ins and rigid pieces, both sides drawn; body B's accessory
--                     attachments, which Import 3D of a rig leaves at the model's origin, moved to where
--                     ReplicatedStorage.Shared.Data.OutfitsB puts them, also on a body_b already in the folder;
--                     kb_nag_* = a reward outfit's ornament (Data/RewardOutfits): run tools/studio/import_dyes.luau after;
--                     body_k = the woman's body, tools/postac/roblox_k.py, its attachments from Data/BodyK)
--   lb_*           -> ReplicatedStorage.Assets.Layered.<name> (the B outfits' layers, like lc_* below)
--   lc_*           -> ReplicatedStorage.Assets.Layered.<name> (2026-12-11: the layers of the layered class looks,
--                     tools/layered; an Accessory whose MeshPart "Handle" keeps the WrapLayer and the attachment, made
--                     here from the imported model)
-- Import 3D names the root of every .glb "Scene" (and wraps each piece in a "<piece>_Node" Model): such a model is
-- named after its marker part (`ClericWarden__ref` -> kit_cleric_warden, `NpcGuard__ref` -> npc_guard,
-- `pet_cat__ref` -> pet_cat) or, for an effect, after its only MeshPart (fx_*). A model of the same name already in
-- the folder is replaced; scripts inside are removed. 2026-12-24: also takes a model inserted as an asset
-- (InsertService, the Asset Manager) instead of Import 3D: its PackageLinks go first, at any depth, so nothing in Assets
-- stays linked to a package, and a layer's points that landed on its RootPart move to the mesh. Anything else stays in Workspace and is listed. Then save the
-- place. One undo step (Ctrl+Z) reverts the whole move.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ROUTES: { { prefix: string, folder: string } } = {
	{ prefix = "kit_", folder = "ClassLooks" },
	{ prefix = "npc_", folder = "ClassLooks" },
	{ prefix = "pet_", folder = "Pets" },
	{ prefix = "face_", folder = "FaceLooks" },
	{ prefix = "fx_", folder = "Vfx" },
	{ prefix = "lu_", folder = "Vfx" }, -- the level-up scenes' crystal
	{ prefix = "vein_", folder = "Gather" },
	{ prefix = "bush_", folder = "Gather" },
	{ prefix = "loot_", folder = "Loot" },
	{ prefix = "gear_", folder = "MountGear" },
	{ prefix = "weapons_", folder = "Weapons" },
	{ prefix = "kb_", folder = "BodyB" },
	{ prefix = "kbk_", folder = "BodyB" }, -- 2026-12-25: the woman's cut (tools/postac/roblox_k.py)
	{ prefix = "body_b", folder = "BodyB" },
	{ prefix = "body_k", folder = "BodyB" },
}

-- Kit plants whose leaves and petals cut out by the texture's alpha (tools/kit/prepare_plants.py).
local KIT_ALPHA = { grass_flowers_01 = true, grass_flowers_02 = true, forest_fern_01 = true }

-- World models with single blades and leaves (Data/WorldModels): their meshes drawn from both sides, by the start of the
-- mesh's name (2026-12-23: the Crows' Field's grain and weeds; the reeds of its ditches, the coins in its nests).
local BOTH_SIDES: { [string]: { string } } = {
	city_grain_a_01 = { "upr_zboze_a_lan", "upr_zboze_a_klosy" }, -- the city's grain (miasto R24): one-faced ears
	city_grain_b_01 = { "upr_zboze_b_lan", "upr_zboze_b_klosy" },
	world_crow_field_grain_01 = { "lany_" },
	-- boss halls (2026-12-25, the same check): the banners of Vael, floor mosaics, open stones and planks
	cave_pack_grimrok_01 = {
		"cave_grimrok_beben_01_belki",
		"cave_grimrok_beben_01_drewno",
		"cave_grimrok_beben_01_rdza",
		"cave_grimrok_lup_woz_01_drewno2",
		"cave_grimrok_tron_czaszka_01_pustka",
		"cave_grimrok_tron_ozdoby_01_braz",
		"cave_grimrok_tron_ozdoby_01_drewno",
		"cave_grimrok_tron_ozdoby_01_patyna",
		"cave_grimrok_tron_ozdoby_01_stal",
		"cave_grimrok_tron_ozdoby_01_zelazo",
	},
	cave_pack_morvane_01 = {
		"cave_morvane_choragiew_01_tkanina",
		"cave_morvane_luk_absydy_01_kamien",
		"cave_morvane_medalion_01_inkrust",
		"cave_morvane_medalion_01_mozaika_b",
		"cave_morvane_posadzka_01_mozaika_a",
		"cave_morvane_posadzka_01_mozaika_b",
		"cave_morvane_sarkofag_krolowej_01_srebro",
		"cave_morvane_sarkofag_rycerza_01_kamien",
		"cave_morvane_wneka_01_kamien",
		"cave_morvane_zwornik_01_kamien",
	},
	world_hrimvald_barrow_01 = { "kurhan_wneka", "kurhan_blask_c" }, -- the gate's niche and its glow, seen from the ring
	cave_pack_azgor_01 = {
		"cave_azgor_paszcza_broda_01_twarz2",
	},
	-- the Crystal Heart's boat: its planks are single sheets, seen from the deck and from under the ice's plates
	world_crystal_heart_01 = { "krysztal_drewno", "krysztal_deski", "krysztal_burta", "krysztal_pas" },
	-- the roofs' shingles stand open at their feet: the next course's back shows through
	world_witch_hut_01 = { "chata_dach", "chata_podbitka" },
	world_crow_field_01 = {
		"krucze_p_",
		"krucze_zloto",
		"krucze_srebro",
		"krucze_klejnot",
		"krucze_cien",
		"krucze_pioro",
		"krucze_pioro2",
		"krucze_pioro3",
	},
	-- caves (jaskinie R08): open sheets whose back is seen from the rooms (tools/maps/caveview.py --backs)
	cave_pack_barrow_01 = {
		"cave_barrow_boat_01_wood_l",
		"cave_barrow_boat_02_wood",
		"cave_barrow_burrow_01_earth",
		"cave_barrow_head_01_kingh",
	},
	cave_pack_crypt_01 = {
		"cave_crypt_aisle_01_dark",
		"cave_crypt_bay_01_pale",
		"cave_crypt_columns_01_pale",
		"cave_crypt_kingbay_01_pale",
		"cave_crypt_knight_01_dark",
		"cave_crypt_oculus_01_day",
		"cave_crypt_oculus_01_void",
		"cave_crypt_soulwell_01_void",
	},
	cave_pack_den_01 = {
		"cave_den_comblet_01_comb",
		"cave_den_fungi_01_gill",
		"cave_den_fungi_02_gill",
		"cave_den_moonstone_01_moon_g",
		"cave_den_nest_01_bark_x",
		"cave_den_nest_01_comb",
		"cave_den_oldbear_01_comb",
		"cave_den_taproot_01_comb",
		"cave_den_vault_bear_01_bark",
		"cave_den_vault_wet_01_bark_d",
		"cave_den_wagon_01_iron",
	},
	cave_pack_forge_01 = {
		"cave_forge_heartcore_01_brass",
		"cave_forge_mould_01_stone",
		"cave_forge_runs_01_brass",
		"cave_forge_runs_01_hot",
		"cave_forge_swag_01_brass",
	},
	cave_pack_grotto_01 = {
		"cave_grotto_mammoth_01_pane",
	},
	cave_pack_heart_01 = {
		"cave_heart_burrow_01_drift",
		"cave_heart_burrow_01_slate3",
		"cave_heart_slit_01_deep",
		"cave_heart_slit_01_light",
		"cave_heart_wing_01_membrane",
	},
	cave_pack_hold_01 = {
		"cave_hold_flower_01_ice1",
		"cave_hold_flower_01_ice2",
		"cave_hold_hoarwall_01_ice1",
		"cave_hold_hoarwall_01_snow",
		"cave_hold_keep_01_ice2",
		"cave_hold_wave_01_ice1",
		"cave_hold_wave_01_ice2",
		"cave_hold_wave_01_ice3",
		"cave_hold_wave_01_rime",
	},
	cave_pack_lair_01 = {
		"cave_lair_chimney_02_egg",
		"cave_lair_chimney_02_ember",
		"cave_lair_queennest_01_eggshell",
		"cave_lair_stash_01_shield",
		"cave_lair_stash_01_soot",
		"cave_lair_wagon_01_burnt",
		"cave_lair_wagon_01_iron",
	},
	cave_pack_mine_01 = {
		"cave_mine_airshaft_01_day",
		"cave_mine_airshaft_01_void",
		"cave_mine_bulkhead_01_hot",
		"cave_mine_bulkhead_01_melt",
		"cave_mine_shaftlight_01_day",
		"cave_mine_shaftlight_01_void",
	},
	cave_pack_moss_01 = {
		"cave_moss_bearden_01_moss",
		"cave_moss_curtain_01_moss",
		"cave_moss_elder_01_cap2",
		"cave_moss_elder_01_moss",
		"cave_moss_mouth_01_moss", -- R09: the frame of the way out is walked round
		"cave_moss_mouth_01_run",
		"cave_moss_shrine_01_moss",
		"cave_moss_shrooms_01_cap",
		"cave_moss_shrooms_02_cap",
		"cave_moss_verge_01_moss",
		"cave_moss_web_01_hole",
		"cave_moss_web_01_veil",
	},
	cave_pack_rocks_01 = {
		"cave_rock_buttress_01_nalot",
	},
	cave_pack_smugglers_01 = {
		"cave_smugglers_boat_01_bal",
		"cave_smugglers_boat_01_deska2",
		"cave_smugglers_exitgate_01_deska",
		"cave_smugglers_moon_01_ksiezyc",
		"cave_smugglers_repair_01_bal",
		"cave_smugglers_repair_01_deska",
	},
	cave_pack_warren_01 = {
		"cave_warren_spider_cart_01_plotno",
		"cave_warren_web_canopy_01_plotno",
		"cave_warren_web_wall_01_plotno",
	},
}

-- Draws the meshes of BOTH_SIDES from both sides; returns how many were not yet.
local function bothSides(item: Instance, name: string): number
	local changed = 0
	for _, d in item:GetDescendants() do
		-- the mesh may be a "<piece>_Node" Model's only part (Import 3D)
		local holder = if d:IsA("MeshPart") then d.Parent else nil
		for _, prefix in BOTH_SIDES[name] or {} do
			if
				d:IsA("MeshPart")
				and not d.DoubleSided
				and (
					string.sub(d.Name, 1, #prefix) == prefix
					or (holder ~= nil and string.sub(holder.Name, 1, #prefix) == prefix)
				)
			then
				d.DoubleSided = true
				changed += 1
			end
		end
	end
	return changed
end

-- Layered clothing (Data/LayeredLooks): every layer's file is named lc_<look>[_<layer>].
local function layered(name: string): boolean
	return string.match(name, "^l[cb]_") ~= nil or string.sub(name, 1, 4) == "lbk_"
end

-- 2026-12-16: body B as Import 3D makes it (a rig Model with a Humanoid; its parts carry WrapTargets)
local function isBodyB(item: Instance): boolean
	if not item:IsA("Model") or not item:FindFirstChildWhichIsA("Humanoid", true) then
		return false
	end
	local lower = item:FindFirstChild("LowerTorso", true) or item:FindFirstChild("LowerTorso_Geo", true)
	return lower ~= nil and lower:FindFirstChildWhichIsA("WrapTarget") ~= nil
end

-- 2026-12-26: the ornament of a reward outfit (Data/RewardOutfits, kb_nag_*) wears the outfit's own colour map, whose alpha
-- is the dyed cloth: AlphaMode TintMask under a white Color, so the ornament is drawn as painted. A mesh the importer
-- left with a TextureID (no normal map in the file) gets its SurfaceAppearance here. Returns how many it set.
local function ornamentTextures(model: Instance): number
	local set = 0
	for _, d in model:GetDescendants() do
		if not d:IsA("MeshPart") then
			continue
		end
		local look: any = d:FindFirstChildOfClass("SurfaceAppearance")
		if not look and d.TextureID ~= "" then
			look = Instance.new("SurfaceAppearance")
			look.ColorMap = d.TextureID
			look.Parent = d
			d.TextureID = ""
		end
		if look then
			look.AlphaMode = Enum.AlphaMode.TintMask
			look.Color = Color3.new(1, 1, 1)
			set += 1
		end
	end
	return set
end

-- 2026-12-23 (owner: "the face's colour does not change"): Import 3D makes a SurfaceAppearance only for a mesh with a
-- normal map; the heads, the eyes and the stubble came with their texture in TextureID, which hides the part's colour.
-- Every textured mesh of a face_b_* model gets one, so the skin, eye or hair colour of the look shows through its
-- half-transparent painting; the stubble alone is see-through hair on the skin (Data/HeadB.PER_FACE). Returns how many
-- it made.
local function headTextures(model: Instance): number
	local made = 0
	for _, d in model:GetDescendants() do
		if not d:IsA("MeshPart") then
			continue
		end
		local look: any = d:FindFirstChildOfClass("SurfaceAppearance")
		if not look and d.TextureID ~= "" then
			look = Instance.new("SurfaceAppearance")
			look.ColorMap = d.TextureID
			look.Parent = d
			d.TextureID = ""
			made += 1
		end
		if look then
			local holder = if d.Parent then d.Parent.Name else ""
			local stubble = string.find(d.Name, "^beard_stubble_") ~= nil
				or string.find(holder, "^beard_stubble_") ~= nil
			look.AlphaMode = if stubble then Enum.AlphaMode.Transparency else Enum.AlphaMode.Overlay
		end
	end
	return made
end

local function folder(parent: Instance, name: string): Instance
	local found = parent:FindFirstChild(name)
	if found then
		return found
	end
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

local function route(name: string): string?
	for _, r in ROUTES do
		if string.sub(name, 1, #r.prefix) == r.prefix then
			return r.folder
		end
	end
	-- 2026-12-08: map props of the asset kit (docs/wyglad/BLENDER-MAPA.md): `common_barrel_01` -> Kit/common;
	-- miasto R05: a prefab of several words too (`city_stall_bread_01`, `city_market_cart_01` -> Kit/city)
	local kitFolder = string.match(name, "^(%l+)_[%l_]+_%d%db?$") -- (`b`: miasto R23, the second look of a fence)
		-- miasto R10 (2026-12-18): the townhouses and the fillers keep the art's names (`city_townhouse_3f`,
		-- `city_fill_studnia`); miasto R11 (2026-12-22): the quays, the gardens' greens, the wall's stairs and guard
		-- posts take the plain pattern above (`city_quay_pier_01`, `city_garden_hedge_01`, `city_wallstairs_01`)
		or string.match(name, "^(city)_townhouse_%w+$")
		or string.match(name, "^(city)_townhouse_%w+_lt_%d%d$")
		or string.match(name, "^(city)_fill_%l+$")
	if kitFolder then
		return `Kit/{kitFolder}`
	end
	return nil
end

-- "ClericWarden" -> "cleric_warden"
local function snake(camel: string): string
	return string.lower((string.gsub(camel, "(%l)(%u)", "%1_%2")))
end

-- The file name of an imported model: its own name when it already is one, else from its marker or its only mesh.
local function fileName(item: Instance): string?
	if route(item.Name) or layered(item.Name) then
		return item.Name
	end
	if isBodyB(item) then
		-- the woman's body (tools/postac/roblox_k.py) has the same parts: told by its narrower chest (1.38 to 1.66)
		local chest = item:FindFirstChild("UpperTorso_Geo", true) or item:FindFirstChild("UpperTorso", true)
		return if chest and chest:IsA("BasePart") and chest.Size.X / chest.Size.Y < 0.86 then "body_k" else "body_b"
	end
	local meshes: { MeshPart } = {}
	for _, d in item:GetDescendants() do
		if d:IsA("BasePart") then
			local base = string.gsub(d.Name, "%.%d+$", "")
			local prefix = string.match(base, "^(.-)__ref$")
			-- 2026-12-08: a marker whose mesh kept Blender's name ("Cube") sits in a Model named after its node
			local holder = d.Parent
			if not prefix and holder and holder ~= item and holder:IsA("Model") then
				local node = string.gsub(string.gsub(holder.Name, "%.%d+$", ""), "_Node$", "")
				prefix = string.match(node, "^(.-)__ref$")
			end
			if prefix then
				if string.find(prefix, "_", 1, true) then
					return prefix -- pet_cat, vein_copper, bush_firebloom
				elseif string.sub(prefix, 1, 3) == "Npc" then
					return "npc_" .. snake(string.sub(prefix, 4))
				end
				return "kit_" .. snake(prefix)
			end
			if d:IsA("MeshPart") then
				-- a layer of a layered look: its mesh with the WrapLayer the importer made from its cages
				local mesh = string.gsub(string.gsub(base, "%.%d+$", ""), "_Node$", "")
				if layered(mesh) and d:FindFirstChildWhichIsA("WrapLayer") then
					return mesh
				end
				-- a mount look's gear (tools/mountgear): one skinned mesh named after the file
				if string.match(mesh, "^gear_mountskin_[%w_]+$") then
					return mesh
				end
				table.insert(meshes, d)
			end
		end
	end
	-- An effect: the shortest fx_* mesh name (Import 3D may add extra pieces such as "fx_fireorb2").
	local best: string? = nil
	for _, mesh in meshes do
		local base = string.gsub(string.gsub(mesh.Name, "%.%d+$", ""), "_Node$", "")
		-- an FBX of the kit (tools/kit/*.py): one mesh named after the model
		local kitName = string.match(base, "^(%l+_%l+_%d%d)")
		if kitName and route(kitName) then
			return kitName
		end
		if string.sub(base, 1, 3) == "fx_" and (best == nil or #base < #(best :: string)) then
			best = base
		end
	end
	return best
end

-- The MeshPart of an imported effect called `name`.
local function effectMesh(item: Instance, name: string): MeshPart?
	for _, d in item:GetDescendants() do
		if d:IsA("MeshPart") and string.gsub(d.Name, "%.%d+$", "") == name then
			return d
		end
	end
	return nil
end

local function stripScripts(item: Instance)
	for _, d in item:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		end
	end
end

local function place(dest: Instance, item: Instance, name: string)
	local old = dest:FindFirstChild(name)
	if old and old ~= item then
		old:Destroy()
	end
	item.Name = name
	item.Parent = dest
end

-- 2026-12-24: a model inserted as a package loses its links (only models this script sorts).
local function unlinkPackages(item: Instance)
	for _, d in item:GetDescendants() do
		if d:IsA("PackageLink") then
			d:Destroy()
		end
	end
end

-- The accessory points a layer may carry (tools/postac/roblox_b.py, tools/layered/lclib.py); never the rig's own
-- (`*RigAttachment`) nor `Root`, which would match the body's HumanoidRootPart.
local LAYER_POINTS = { "BodyFront", "BodyBack", "WaistCenter", "WaistFront", "WaistBack", "Neck" }

-- 2026-12-24: in a layer inserted as an asset the points (`BodyFront`) are Attachments of its RootPart, not of the mesh:
-- they move to the mesh, standing where they stood. A point the mesh already has stays as it is.
local function rootPointsToHandle(item: Instance, handle: MeshPart)
	for _, point in LAYER_POINTS do
		local names = { point, point .. "_Att", point .. "Attachment" }
		local has = false
		for _, name in names do
			has = has or handle:FindFirstChild(name) ~= nil
		end
		if has then
			continue
		end
		for _, d in item:GetDescendants() do
			local part = d.Parent
			if
				d.ClassName == "Attachment" -- (not a Bone)
				and table.find(names, d.Name)
				and part
				and part ~= handle
				and part:IsA("BasePart")
			then
				local at = part.CFrame * (d :: Attachment).CFrame
				d.Parent = handle;
				(d :: Attachment).CFrame = handle.CFrame:ToObjectSpace(at)
				break
			end
		end
	end
end

-- An Accessory "<id>" with the imported MeshPart as "Handle" (WrapLayer kept, rig leftovers dropped).
local function toAccessory(item: Instance, id: string): Instance?
	if item:IsA("Accessory") then
		return item
	end
	local inner = item:FindFirstChildWhichIsA("Accessory", true)
	if inner then
		return inner
	end
	local handle: MeshPart? = nil
	for _, d in item:GetDescendants() do
		if d:IsA("MeshPart") and d:FindFirstChildWhichIsA("WrapLayer") then
			handle = d
			break
		end
	end
	if not handle then
		return nil
	end
	local accessory = Instance.new("Accessory")
	accessory.Name = id
	-- an attachment marker (`BodyFront_Att`) the importer left as a part: the attachment where it stands
	for _, d in item:GetDescendants() do
		local point = if d:IsA("BasePart") then string.match(d.Name, "^(%a+)_Att$") else nil
		if point and d ~= handle and not handle:FindFirstChild(point .. "Attachment") then
			local attachment = Instance.new("Attachment")
			attachment.Name = point .. "Attachment"
			attachment.CFrame = handle.CFrame:ToObjectSpace(CFrame.new((d :: BasePart).Position))
			attachment.Parent = handle
		end
	end
	rootPointsToHandle(item, handle)
	for _, c in handle:GetChildren() do
		if not (c:IsA("WrapLayer") or c:IsA("SurfaceAppearance") or c:IsA("Attachment")) then
			c:Destroy()
		end
	end
	-- 2026-12-12: Import 3D now turns the marker into an Attachment named after the point (`BodyFront`), placed where
	-- the marker stood; Humanoid:AddAccessory matches the body's `BodyFrontAttachment`, so it takes that name
	for _, c in handle:GetChildren() do
		if c:IsA("Attachment") and not string.find(c.Name, "Attachment$") then
			local point = string.gsub(c.Name, "_Att$", "")
			if string.match(point, "^%a+$") and not handle:FindFirstChild(point .. "Attachment") then
				c.Name = point .. "Attachment"
			end
		end
	end
	handle.Name = "Handle"
	handle.Anchored = false
	handle.CanCollide = false
	handle.CanQuery = false
	handle.CanTouch = false
	handle.Massless = true
	if not handle:FindFirstChild("BodyFrontAttachment") then
		local attachment = Instance.new("Attachment")
		attachment.Name = "BodyFrontAttachment"
		attachment.Parent = handle
	end
	handle.Parent = accessory
	return accessory
end

local recording = ChangeHistoryService:TryBeginRecording("Vaelthorn: sort imported models")
local assets = folder(ReplicatedStorage, "Assets")
-- 2026-12-16 (Studio R02): Import 3D of body B as a rig puts the accessory attachments (WaistCenter, Hat, BodyBack,
-- LeftGrip, ...) at the model's origin; each goes where Data/OutfitsB says (part-local, Roblox axes). The rig
-- attachments (`*RigAttachment`) stay: they join the parts. Returns how many it moved or made.
local function fixBodyAttachments(model: Instance, from: string): number
	local shared = ReplicatedStorage:FindFirstChild("Shared")
	local data = shared and shared:FindFirstChild("Data")
	local module = data and data:FindFirstChild(from)
	if not (module and module:IsA("ModuleScript")) then
		warn(
			`[sort_imports] ReplicatedStorage.Shared.Data.{from} missing (Rojo not synced?): the body's attachments left`
		)
		return 0
	end
	local ok, outfits = pcall(require, module)
	if not ok then
		warn(`[sort_imports] {from}: {outfits}`)
		return 0
	end
	local count = 0
	for _, d in model:GetDescendants() do
		if not d:IsA("MeshPart") then
			continue
		end
		local at = (outfits :: any).attachments[d.Name]
		if not at then
			continue
		end
		for attachment, position in at do
			if string.find(attachment, "RigAttachment$") then
				continue
			end
			local found = d:FindFirstChild(attachment)
			if not (found and found:IsA("Attachment")) then
				if found then
					found:Destroy()
				end
				found = Instance.new("Attachment")
				found.Name = attachment
				found.Parent = d
			end
			(found :: Attachment).Position = Vector3.new(position[1], position[2], position[3]) -- orientation kept
			count += 1
		end
	end
	return count
end

-- 2026-12-25: the woman's cut of an outfit (lbk_*, kbk_*: tools/postac/roblox_k.py) comes without maps: each piece takes a
-- copy of the SurfaceAppearance of the man's piece of the same name. Run over the whole place, so the order of imports
-- does not matter. Returns how many it dressed and the pieces whose man's piece (or its look) is not in the place.
local function dressWomanCuts(): (number, { string })
	local dressed, bare = 0, {}
	local function base(part: Instance): string
		return (string.gsub(string.gsub(part.Name, "%.%d+$", ""), "_Node$", ""))
	end
	local function dress(piece: MeshPart, man: Instance?, label: string)
		local look = man and man:FindFirstChildOfClass("SurfaceAppearance")
		if not look then
			table.insert(bare, label)
			return
		end
		for _, old in piece:GetChildren() do
			if old:IsA("SurfaceAppearance") then
				old:Destroy()
			end
		end
		piece.TextureID = ""
		look:Clone().Parent = piece
		dressed += 1
	end
	local layers = assets:FindFirstChild("Layered")
	for _, item in if layers then layers:GetChildren() else {} do
		local piece = if string.sub(item.Name, 1, 4) == "lbk_" then item:FindFirstChild("Handle") else nil
		if layers and piece and piece:IsA("MeshPart") then
			local man = layers:FindFirstChild("lb_" .. string.sub(item.Name, 5))
			dress(piece, man and man:FindFirstChild("Handle"), item.Name)
		end
	end
	local kits = assets:FindFirstChild("BodyB")
	for _, kit in if kits then kits:GetChildren() else {} do
		if not kits or string.sub(kit.Name, 1, 4) ~= "kbk_" then
			continue
		end
		-- Import 3D may keep a piece's name on the Model round it
		local function pieces(of: Instance?): { [string]: MeshPart }
			local out: { [string]: MeshPart } = {}
			for _, d in if of then of:GetDescendants() else {} do
				if d:IsA("MeshPart") then
					out[base(d)] = d
					local holder = d.Parent
					if holder and holder ~= of and holder:IsA("Model") then
						out[base(holder)] = d
					end
				end
			end
			return out
		end
		local men = pieces(kits:FindFirstChild("kb_" .. string.sub(kit.Name, 5)))
		for name, piece in pieces(kit) do
			if string.sub(name, 1, 4) == "lbk_" then
				dress(piece, men["lb_" .. string.sub(name, 5)], name)
			end
		end
	end
	return dressed, bare
end

-- A weapon pack: a Folder of its meshes under their item names (the importer's wrappers, marker and suffixes gone).
local function weaponPack(item: Instance): Folder
	local pack = Instance.new("Folder")
	for _, d in item:GetDescendants() do
		if not d:IsA("MeshPart") or string.find(d.Name, "__ref", 1, true) then
			continue
		end
		local name = string.gsub(string.gsub(d.Name, "%.%d+$", ""), "_Node$", "")
		if not string.find(name, "_", 1, true) and d.Parent then
			-- a mesh that lost its name sits in a Model named after its node
			name = string.gsub(string.gsub(d.Parent.Name, "%.%d+$", ""), "_Node$", "")
		end
		for _, child in d:GetChildren() do
			if not child:IsA("SurfaceAppearance") then
				child:Destroy()
			end
		end
		d.Name = name
		d.Anchored = true
		d.CanCollide = false
		d.Parent = pack
	end
	item:Destroy()
	return pack
end

local moved: { [string]: { string } } = {}
local left: { string } = {}
for _, item in workspace:GetChildren() do
	if not (item:IsA("Model") or item:IsA("MeshPart") or item:IsA("Accessory")) then
		continue
	end
	local name = fileName(item)
	if not name then
		if item.Name == "Scene" then
			table.insert(left, item.Name)
		end
		continue
	end
	local target = if layered(name) then "Layered" else route(name)
	if not target then
		continue
	end
	unlinkPackages(item)
	local dest = assets
	for _, part in string.split(target, "/") do
		dest = folder(dest, part)
	end
	if target == "Layered" then
		local accessory = toAccessory(item, name)
		if not accessory then
			table.insert(left, `{item.Name} ({name}: no WrapLayer, import it as layered clothing)`)
			continue
		end
		-- owner 2026-12-13 ("see-through outfits"): a layer's faces are one-sided, so the inside of a wide sleeve or a
		-- skirt showed the sky; both sides drawn (only Studio may set DoubleSided, a game script may not)
		local handle = accessory:FindFirstChild("Handle")
		if handle and handle:IsA("MeshPart") then
			handle.DoubleSided = true
		end
		place(dest, accessory, name)
		if item ~= accessory then
			item:Destroy()
		end
	elseif target == "Weapons" then
		place(dest, weaponPack(item), name)
	elseif target == "Vfx" and not item:IsA("MeshPart") then
		local mesh = effectMesh(item, name)
		if not mesh then
			table.insert(left, item.Name)
			continue
		end
		for _, c in mesh:GetChildren() do
			c:Destroy()
		end
		place(dest, mesh, name)
		item:Destroy()
	else
		stripScripts(item)
		if string.sub(target, 1, 4) == "Kit/" and not item:IsA("MeshPart") then
			-- the marker cube goes; 2026-12-25: the data's sizes count it, so where it reached past the model its place
			-- stays as the attribute `Mark` (Logic/KitMark; Util/KitAssets puts an unseen cube back)
			local cube: BasePart? = nil
			for _, d in item:GetDescendants() do
				if
					d:IsA("BasePart")
					and (string.find(d.Name, "__ref") or (d.Parent and string.find(d.Parent.Name, "__ref")))
				then
					cube = d
				end
			end
			local _, whole = (item :: Model):GetBoundingBox()
			local centre = if cube then cube.Position else nil
			for _, d in item:GetDescendants() do
				if d:IsA("BasePart") and string.match(d.Name, "__%l+$") then
					local holder = d.Parent
					d:Destroy()
					if holder and holder ~= item and holder:IsA("Model") and #holder:GetChildren() == 0 then
						holder:Destroy()
					end
				end
			end
			local own, size = (item :: Model):GetBoundingBox()
			if centre and (whole - size).Magnitude > 0.02 then
				item:SetAttribute("Mark", own:PointToObjectSpace(centre))
			end
		end
		if string.sub(target, 1, 4) == "Kit/" and item:IsA("MeshPart") then
			-- the kit wants a Model around its pieces
			local model = Instance.new("Model")
			item.Parent = model
			item = model
		end
		-- a kit's rigid copies of its layers (`lr_*`, the window previews) are one-sided too (see the layers above)
		for _, d in item:GetDescendants() do
			if d:IsA("MeshPart") and string.sub(d.Name, 1, 3) == "lr_" then
				d.DoubleSided = true
			end
		end
		bothSides(item, name)
		if string.sub(name, 1, 10) == "cave_pack_" then
			-- 2026-12-24 (jaskinie R06): cloths, webs, furs and ferns are single sheets; seen from behind they vanished
			for _, d in item:GetDescendants() do
				local holder = if d:IsA("MeshPart") then d.Parent else nil
				-- the material is the end of the mesh's or its node's name (Util/KitAssets); the game sets it later
				if
					holder
					and d:IsA("MeshPart")
					and (string.find(d.Name, "__Fabric") or string.find(holder.Name, "__Fabric"))
				then
					d.DoubleSided = true
				end
			end
		end
		if target == "BodyB" then
			for _, d in item:GetDescendants() do
				if d:IsA("MeshPart") then
					local part = string.match(d.Name, "^(%a+)_Geo$")
					if part then
						d.Name = part
					end
					if name == "body_b" or name == "body_k" then
						-- the skin cells of the atlas are transparent: the part's Color (the look's skin) shows
						for _, look in d:GetChildren() do
							if look:IsA("SurfaceAppearance") then
								(look :: any).AlphaMode = Enum.AlphaMode.Overlay
							end
						end
					else
						d.DoubleSided = true
					end
				end
			end
		end
		if string.sub(name, 1, 7) == "kb_nag_" then
			if ornamentTextures(item) == 0 then
				warn(`[sort_imports] {name}: its ornament has no texture; import the file again or set its TextureID`)
			end
		end
		if string.sub(name, 1, 7) == "face_b_" then
			-- 2026-12-23: worn like the face kit's pieces (one-sided, no physics); the texture is a half-transparent
			-- painting, the skin, eye or hair colour of the look shows through it
			for _, d in item:GetDescendants() do
				if d:IsA("BasePart") then
					d.CanCollide = false
					d.CanQuery = false
					d.CanTouch = false
					d.Massless = true
					if d:IsA("MeshPart") then
						d.DoubleSided = false
					end
				end
			end
			headTextures(item)
		end
		if KIT_ALPHA[name] then
			for _, d in item:GetDescendants() do
				if d:IsA("SurfaceAppearance") then
					(d :: any).AlphaMode = Enum.AlphaMode.Transparency
				end
			end
		end
		place(dest, item, name)
	end
	moved[target] = moved[target] or {}
	table.insert(moved[target], name)
end
local bodyFolder = assets:FindFirstChild("BodyB")
-- only after an import of the body itself; an error here must not stop the rest of the script (the open undo recording)
for name, from in { body_b = "OutfitsB", body_k = "BodyK" } do
	local body = bodyFolder and bodyFolder:FindFirstChild(name)
	if body and moved.BodyB and table.find(moved.BodyB, name) then
		local ok, count = pcall(fixBodyAttachments, body, from)
		if ok then
			print(`[sort_imports] {name}: {count} accessory attachments placed from Data/{from}`)
		else
			warn(`[sort_imports] {name} attachments not placed: {count}`)
		end
	end
end
-- the packs imported before their meshes joined BOTH_SIDES: no new import needed
local kit = assets:FindFirstChild("Kit")
for _, pack in if kit then kit:GetDescendants() else {} do
	if pack:IsA("Model") and BOTH_SIDES[pack.Name] then
		local changed = bothSides(pack, pack.Name)
		if changed > 0 then
			print(`[sort_imports] {pack.Name}: {changed} meshes now drawn from both sides`)
		end
	end
end
-- the heads imported before the fix above
local faceFolder = assets:FindFirstChild("FaceLooks")
for _, model in if faceFolder then faceFolder:GetChildren() else {} do
	if string.sub(model.Name, 1, 7) == "face_b_" then
		local made = headTextures(model)
		if made > 0 then
			print(`[sort_imports] {model.Name}: {made} textures now let the look's colour through`)
		end
	end
end
local okCuts, dressed, bare = pcall(dressWomanCuts)
if not okCuts then
	warn(`[sort_imports] the woman's cuts not dressed: {dressed}`)
elseif dressed > 0 or #bare > 0 then
	print(`[sort_imports] woman's cuts: {dressed} pieces took the look of the man's`)
	if #bare > 0 then
		warn(`[sort_imports] no look for: {table.concat(bare, ", ")}`)
	end
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
local lines = {}
for target, names in moved do
	table.sort(names)
	table.insert(lines, `{target} {#names}: {table.concat(names, ", ")}`)
end
table.sort(lines)
print(`[sort_imports] moved:\n  {table.concat(lines, "\n  ")}`)
if #left > 0 then
	warn(`[sort_imports] left in Workspace: {table.concat(left, "; ")}`)
end
