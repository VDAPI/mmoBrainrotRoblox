--!strict
-- S119: interface pictures. The generated registry (Data/UiArt) only holds keys the game can ask for, its cells and
-- files are consistent with art/ui and the id file (Data/UiArtSheets), the key functions of Logic/UiArt, the glyph
-- fallback, painted map frames, and every ArtIcon in the client keeps today's glyph (`Glyph = ...`).
local fs = require("@lune/fs")

local AchData = require("../src/shared/Data/Achievements")
local Families = require("../src/shared/Data/Families")
local Npcs = require("../src/shared/Data/Npcs")
local PathData = require("../src/shared/Data/Paths")
local Registry = require("../src/shared/Data/UiArt")
local StarterOutfits = require("../src/shared/Data/StarterOutfits")
local LookTiles = require("../src/shared/Data/LookTiles")
local LookTilesK = require("../src/shared/Data/LookTilesK")
local Sheets = require("../src/shared/Data/UiArtSheets")
local T = require("./Test")
local UiArt = require("../src/shared/Logic/UiArt")
local UiArtKeys = require("../src/shared/Logic/UiArtKeys")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local CATEGORY_OF_ATLAS: { [string]: { [string]: boolean } } = {
	skills = { skills = true },
	status = { status = true },
	emblems = { emblems = true },
	hud = { hud = true },
	map = { map = true },
	shop = { shop = true },
	hudicons = { hudicons = true }, -- HUD R02 (F0c)
}
local SINGLE_CATEGORIES: { [string]: { w: number, h: number } } = {
	portrait = { w = 512, h = 768 },
	boss = { w = 512, h = 512 },
	dungeon = { w = 1024, h = 512 },
	painted = { w = 1024, h = 1024 },
	loading = { w = 1280, h = 720 }, -- HUD R02 (F0c)
}
-- HUD R02 (F0c): the drawn HUD files get their Data/UiArtSheets rows with the integration (WPISY f0c), so a missing
-- row is allowed for them (the UI draws in code until an id is there).
local HUD_ATLASES: { [string]: boolean } = { hudicons = true, hudframes = true, hudfx = true }
local function isHudFile(file: string): boolean
	for atlas in HUD_ATLASES do
		for _, f in Registry.ATLASES[atlas] or {} do
			if f == file then
				return true
			end
		end
	end
	return string.sub(file, 1, 9) == "loading__"
end

-- Width and height of a PNG (IHDR) or a baseline / progressive JPEG (SOF0..SOF2), nil for anything else.
local function imageSize(path: string): (number?, number?)
	local data = fs.readFile(path)
	if string.sub(data, 1, 8) == "\137PNG\r\n\26\n" and string.sub(data, 13, 16) == "IHDR" then
		return string.unpack(">I4I4", data, 17)
	end
	if string.byte(data, 1) ~= 0xFF or string.byte(data, 2) ~= 0xD8 then
		return nil, nil
	end
	local i = 3
	while i < #data do
		if string.byte(data, i) ~= 0xFF then
			return nil, nil
		end
		local marker = string.byte(data, i + 1)
		local len = string.unpack(">I2", data, i + 2)
		if marker >= 0xC0 and marker <= 0xC2 then
			local h, w = string.unpack(">I2I2", data, i + 5)
			return w, h
		end
		i += 2 + len
	end
	return nil, nil
end

local function pathOf(file: string): string
	return if string.sub(file, -4) == ".jpg" then `art/ui/single/{file}` else `art/ui/{file}`
end

T.describe("UiArt registry (S119)", function()
	T.it("every key is a key the game asks for, in the category of its atlas or single kind", function()
		local all = UiArtKeys.all()
		for key, cell in Registry.ICONS do
			local cat = all[key]
			T.expect(cat ~= nil and CATEGORY_OF_ATLAS[cell.atlas] ~= nil and CATEGORY_OF_ATLAS[cell.atlas][cat] == true)
				.toBe(true)
		end
		for key, single in Registry.SINGLES do
			local cat = all[key]
			local size = if cat then SINGLE_CATEGORIES[cat] else nil
			if not size then
				error(`{key}: not a single picture key of the game`)
			end
			T.expect(single.w).toBe(size.w)
			T.expect(single.h).toBe(size.h)
		end
	end)

	T.it("effect keys come from effect.<kind> texts in both languages", function()
		local ids = UiArtKeys.ids()
		T.expect(#ids.effects > 20).toBe(true)
		for _, kind in ids.effects do
			T.expect(type((pl :: any)[`effect.{kind}`])).toBe("string")
			T.expect(type((en :: any)[`effect.{kind}`])).toBe("string")
		end
		T.expect(table.find(ids.effects, "withValue")).toBeNil()
	end)

	T.it("cells sit on the grid of their sheet without overlaps", function()
		local used: { [string]: string } = {}
		for key, cell in Registry.ICONS do
			T.expect(cell.x % Registry.CELL).toBe(0)
			T.expect(cell.y % Registry.CELL).toBe(0)
			T.expect(cell.x >= 0 and cell.x <= 1024 - Registry.CELL and cell.y >= 0 and cell.y <= 1024 - Registry.CELL)
				.toBe(true)
			local files = Registry.ATLASES[cell.atlas]
			T.expect(files ~= nil and files[cell.s] ~= nil).toBe(true)
			local slot = `{cell.atlas}:{cell.s}:{cell.x}:{cell.y}`
			if used[slot] then
				error(`{key} and {used[slot]} share {slot}`)
			end
			used[slot] = key
		end
	end)

	T.it("every file has an id row (empty or rbxassetid) and exists in art/ui with its size", function()
		local files: { [string]: boolean } = {}
		for _, list in Registry.ATLASES do
			for _, file in list do
				files[file] = true
				T.expect(Sheets[file] ~= nil or isHudFile(file)).toBe(true)
				local w, h = imageSize(pathOf(file))
				T.expect(w).toBe(1024)
				T.expect(h).toBe(1024)
			end
		end
		for key, single in Registry.SINGLES do
			files[single.file] = true
			T.expect(Sheets[single.file] ~= nil or isHudFile(single.file)).toBe(true)
			local w, h = imageSize(pathOf(single.file))
			if w ~= single.w or h ~= single.h then
				error(`{key}: {pathOf(single.file)} is {w}x{h}, registry {single.w}x{single.h}`)
			end
		end
		for _, sheets in { LookTiles.SHEETS, LookTilesK.SHEETS, StarterOutfits.SHEETS, StarterOutfits.WOMEN_SHEETS } do
			for _, file in sheets do
				files[file] = true
			end
		end
		for file, id in Sheets do
			T.expect(files[file]).toBe(true)
			T.expect(id == "" or string.match(id, "^rbxassetid://%d+$") ~= nil).toBe(true)
		end
	end)
end)

T.describe("HUD R02 sheets (F0c)", function()
	T.it("every region is a game key on its own sheet, inside it, without overlaps, slice inside the piece", function()
		local all = UiArtKeys.all()
		local byFile: { [string]: { { key: string, r: UiArt.Region } } } = {}
		for key, r in Registry.REGIONS do
			local atlas = string.match(key, "^(%w+)/") or ""
			if all[key] ~= atlas or not HUD_ATLASES[atlas] then
				error(`{key}: not a HUD R02 region key ({all[key]})`)
			end
			T.expect(table.find(Registry.ATLASES[atlas] or {}, r.file) ~= nil).toBe(true)
			T.expect(r.x >= 0 and r.y >= 0 and r.w > 0 and r.h > 0 and r.x + r.w <= 1024 and r.y + r.h <= 1024)
				.toBe(true)
			local sl = r.slice
			if sl then
				T.expect(#sl).toBe(4)
				T.expect(
					sl[1] >= 0 and sl[1] <= sl[3] and sl[3] <= r.w and sl[2] >= 0 and sl[2] <= sl[4] and sl[4] <= r.h
				)
					.toBe(true)
			end
			local list = byFile[r.file] or {}
			byFile[r.file] = list
			for _, other in list do
				local o = other.r
				if r.x < o.x + o.w and o.x < r.x + r.w and r.y < o.y + o.h and o.y < r.y + r.h then
					error(`{key} overlaps {other.key}`)
				end
			end
			table.insert(list, { key = key, r = r })
		end
	end)

	T.it("every name of UiArt.HUD has its picture and every picture its name", function()
		local want: { [string]: boolean } = {}
		for _, n in UiArt.HUD.icons do
			want[UiArt.hudIcon(n)] = true
			T.expect(UiArt.atlasOf(UiArt.hudIcon(n))).toBe("hudicons")
		end
		for _, n in UiArt.HUD.frames do
			want[UiArt.hudFrame(n)] = true
		end
		for _, n in UiArt.HUD.fx do
			want[UiArt.hudFx(n)] = true
		end
		for _, n in UiArt.HUD.loading do
			want[UiArt.loading(n)] = true
			T.expect(UiArt.fileOf(UiArt.loading(n))).toBe(`loading__{n}.jpg`)
		end
		for key in want do
			T.expect({ key, UiArt.fileOf(key) ~= nil }).toEqual({ key, true })
		end
		for key, cell in Registry.ICONS do
			if cell.atlas == "hudicons" then
				T.expect({ key, want[key] == true }).toEqual({ key, true })
			end
		end
		for key in Registry.REGIONS do
			T.expect({ key, want[key] == true }).toEqual({ key, true })
		end
		T.expect(Registry.REGIONS["hudframes/window"].slice).toEqual({ 72, 72, 184, 184 })
		-- R02 ikony: what the HUD asks for by name (panel medallions, family crests: Data/Families)
		for _, kind in { "boss", "event", "moon", "tourney", "arena", "timers", "quests" } do
			T.expect({ kind, UiArt.fileOf(UiArt.hudIcon(`md_{kind}`)) ~= nil }).toEqual({ kind, true })
		end
		for _, family in Families.ids do
			T.expect({ family, UiArt.fileOf(UiArt.hudIcon(`crest_{family}`)) ~= nil }).toEqual({ family, true })
		end
	end)

	T.it("draws as before while the sheets have no id", function()
		local up = { ["ui_hudicons_01.png"] = "rbxassetid://11", ["ui_hudframes_01.png"] = "rbxassetid://12" }
		T.expect(UiArt.menu("map", {})).toBe("hud/menu_map")
		T.expect(UiArt.menu("map", { ["ui_hudicons_01.png"] = "" })).toBe("hud/menu_map")
		T.expect(UiArt.menu("map", up)).toBe("hudicons/map")
		T.expect(UiArt.menu("mounts", up)).toBe("hudicons/mount")
		T.expect(UiArt.menu("nothing", up)).toBe("hud/menu_nothing") -- no HUD R02 icon
		-- R02 ikony: the second icon sheet, and the gear button ("menu") keeps the gear
		T.expect(UiArt.fileOf("hudicons/walk")).toBe("ui_hudicons_02.png")
		T.expect(UiArt.menu("whatsnew", up)).toBe("hud/menu_whatsnew") -- its sheet 2 has no id
		T.expect(UiArt.menu("whatsnew", { ["ui_hudicons_02.png"] = "rbxassetid://13" })).toBe("hudicons/whatsnew")
		T.expect(UiArt.menu("menu", up)).toBe("hudicons/settings")
		T.expect(UiArt.tinted("hudicons/map")).toBe(false)
		T.expect(UiArt.STYLE.hudicons.tint).toBe(false)
		local id, region = UiArt.regionArt("hudframes/window", {})
		T.expect(id).toBeNil()
		T.expect(region).toBeNil()
		id, region = UiArt.regionArt("hudframes/window", up)
		T.expect(id).toBe("rbxassetid://12")
		T.expect(region and region.w).toBe(256)
		T.expect((UiArt.regionArt("hudfx/rays", up))).toBeNil()
		T.expect(UiArt.region("hud/pvp")).toBeNil()
		T.expect(UiArt.fileOf("hudfx/rays")).toBe("ui_hudfx_01.png")
	end)
end)

T.describe("Logic/UiArt keys (S119)", function()
	T.it("builds the key of every category", function()
		T.expect(UiArt.skill("charge")).toBe("umiejetnosci/skill_charge")
		T.expect(UiArt.effect("stun")).toBe("efekty/effect_stun")
		T.expect(UiArt.element("fire")).toBe("zywioly/element_fire")
		T.expect(UiArt.profile("exp")).toBe("profile/profile_exp")
		T.expect(UiArt.guildSkill("luck")).toBe("gildia/guild_luck")
		T.expect(UiArt.classEmblem("Warrior")).toBe("klasy/class_warrior")
		T.expect(UiArt.classPortrait("Cleric")).toBe("klasy/portrait_cleric")
		T.expect(UiArt.title("wanderer")).toBe("tytuly/title_wanderer")
		T.expect(UiArt.menu("map", {})).toBe("hud/menu_map")
		T.expect(UiArt.hud("pvp")).toBe("hud/pvp")
		T.expect(UiArt.slot("ring2")).toBe("hud/slot_ring")
		T.expect(UiArt.slot("helmet")).toBe("hud/slot_helmet")
		T.expect(UiArt.mapIcon("node", "bush")).toBe("mapa/map_herb")
		T.expect(UiArt.mapIcon("node", "fishing")).toBe("mapa/map_fishing")
		T.expect(UiArt.mapIcon("node", nil)).toBe("mapa/map_vein")
		T.expect(UiArt.mapIcon("portal")).toBe("mapa/map_portal")
		T.expect(UiArt.mapIcon("lair")).toBe("mapa/map_lair") -- S134i: Elite II hideouts
		T.expect(UiArt.mapIcon("worldboss")).toBe("mapa/map_worldboss") -- S149b: the world boss and its barrow
		T.expect(table.find(UiArt.FIXED.map, "worldboss") ~= nil).toBe(true)
		T.expect(UiArt.service("shop")).toBe("mapa/service_shop")
		T.expect(UiArt.mark("flag")).toBe("mapa/mark_flag")
		T.expect(UiArt.map("meadows")).toBe("mapy/meadows")
		T.expect(UiArt.shop("vip")).toBe("sklep/pass_vip")
		T.expect(UiArt.shop("shards_100")).toBe("sklep/shards_100")
		T.expect(UiArt.shop("respawn")).toBe("sklep/respawn")
		T.expect(UiArt.cosmetic("pet_fox")).toBe("kosmetyki/pet_fox")
		T.expect(UiArt.boss("grimrok")).toBe("bossowie/boss_grimrok")
		T.expect(UiArt.dungeon("azgor")).toBe("lochy/dungeon_azgor")
		-- S151b: every achievement category has its fixed hud key (glyph until the picture)
		T.expect(UiArt.achCategory("combat")).toBe("hud/ach_combat")
		for _, cat in AchData.CATEGORIES do
			T.expect({ cat, table.find(UiArt.FIXED.hud, `ach_{cat}`) ~= nil }).toEqual({ cat, true })
		end
	end)

	T.it("tree 2.0 node and head keys (Ikony drzewek R01)", function()
		T.expect(UiArt.treeNode("guardian_wall")).toBe("drzewka/node_guardian_wall")
		T.expect(UiArt.treeHead("Warrior", "guardian")).toBe("drzewka/dir_Warrior_guardian")
		-- a branch: the long form first, the short one only when the registry has just that one
		T.expect(UiArt.treeHead("Cleric", "healer", "spring", {})).toBe("drzewka/dir_Cleric_healer_spring")
		T.expect(UiArt.treeHead("Warrior", "guardian", "bastion", { ["drzewka/dir_Warrior_bastion"] = true }))
			.toBe("drzewka/dir_Warrior_bastion")
		T.expect(UiArt.treeHead("Cleric", "healer", "spring", {
			["drzewka/dir_Cleric_healer_spring"] = true,
			["drzewka/dir_Cleric_spring"] = true,
		})).toBe("drzewka/dir_Cleric_healer_spring")
		-- every non-skill node and every direction / branch head is a key of the skills category
		local ids = UiArtKeys.ids()
		local all = UiArtKeys.all()
		T.expect(#ids.treeNodes > 100).toBe(true)
		for _, path in PathData.list do
			T.expect(all[UiArt.treeHead(path.class, path.id)]).toBe("skills")
			for _, branch in path.branches or {} do
				T.expect(all[UiArt.treeHead(path.class, path.id, branch.id, {})]).toBe("skills")
				T.expect(all[`drzewka/dir_{path.class}_{branch.id}`]).toBe("skills")
			end
			for _, row in path.rows do
				for _, node in row.nodes do
					T.expect(all[UiArt.treeNode(node.id)]).toBe(if node.kind == "skill" then nil else "skills")
				end
			end
		end
	end)

	T.it("an NPC's icon is its first service besides talk, else the plain NPC", function()
		T.expect(UiArt.serviceOfNpc({ services = { "talk", "mounts" } })).toBe("mapa/service_mounts")
		T.expect(UiArt.serviceOfNpc({ services = { "shop", "heal" } })).toBe("mapa/service_shop")
		T.expect(UiArt.serviceOfNpc({ services = { "story" } })).toBe("mapa/service_story")
		T.expect(UiArt.serviceOfNpc({ services = { "talk" } })).toBe("mapa/map_npc")
		T.expect(UiArt.serviceOfNpc({ services = {} })).toBe("mapa/map_npc")
		for _, npc in Npcs.list do
			-- a picture of the registry, or a HUD icon whose drawing is on the way
			local key = UiArt.serviceOfNpc(npc)
			local hud = string.match(key, "^hudicons/(.+)$")
			local known = UiArt.cell(key) ~= nil or (hud ~= nil and table.find(UiArt.HUD.icons, hud) ~= nil)
			T.expect({ npc.id, known }).toEqual({ npc.id, true })
		end
	end)

	T.it("the menu ids match the HUD bar and the game menu's tiles of ScreenController", function()
		local source = fs.readFile("src/client/Controllers/ScreenController.luau")
		local block = string.match(source, "local MENU: [^\n]*\n(.-)\n}") or ""
		local found = {}
		for id in string.gmatch(block, '%f[%w]id = "([%w_]+)"') do
			table.insert(found, id)
		end
		-- UI plan phase 1: the windows that left the bar keep their pictures on the game menu's tiles
		local tiles = string.match(source, "local TILE_DEFS: [^\n]*\n(.-)\n}") or ""
		for id in string.gmatch(tiles, 'UiArt%.menu%("([%w_]+)"%)') do
			table.insert(found, id)
		end
		table.sort(found)
		local menus = table.clone(UiArt.MENUS)
		table.sort(menus)
		T.expect(found).toEqual(menus)
	end)

	T.it("falls back to glyphs without a cell or an id", function()
		T.expect(UiArt.idOf("ui_skills_01.png", {})).toBeNil()
		T.expect(UiArt.idOf("ui_skills_01.png", { ["ui_skills_01.png"] = "" })).toBeNil()
		T.expect(UiArt.idOf("x.png", { ["x.png"] = "rbxassetid://5" })).toBe("rbxassetid://5")
		T.expect(UiArt.cell("umiejetnosci/skill_doesNotExist")).toBeNil()
		T.expect(UiArt.fileOf("umiejetnosci/skill_doesNotExist")).toBeNil()
		T.expect(UiArt.STYLE.hud.tint).toBe(true)
		T.expect(UiArt.STYLE.map.tint).toBe(true)
		T.expect(UiArt.STYLE.skills.tint).toBe(false)
		T.expect(UiArt.tinted("umiejetnosci/skill_doesNotExist")).toBe(false)
		for key in Registry.ICONS do
			T.expect(UiArt.fileOf(key) ~= nil).toBe(true)
		end
	end)

	T.it("every painted map has a frame around the sketch centre", function()
		for key in Registry.SINGLES do
			local mapId = string.match(key, "^mapy/(.+)$")
			if mapId and mapId ~= "world" then
				local frame = UiArt.mapFrame(mapId)
				if not frame then
					error(`{key}: no MAP_FRAMES entry`)
				end
				T.expect(frame.size > 0).toBe(true)
				T.expect(frame.x0 < 0 and frame.x0 + frame.size > 0).toBe(true)
				T.expect(frame.z0 < 0 and frame.z0 + frame.size > 0).toBe(true)
			end
		end
	end)
end)

T.describe("ArtIcon fallback (S119)", function()
	T.it("every ArtIcon(...) call in the client gives its glyph", function()
		local missing = {}
		local function scan(dir: string)
			for _, name in fs.readDir(dir) do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					scan(path)
				elseif string.sub(name, -6) == ".luau" and name ~= "ArtIcon.luau" then
					local source = fs.readFile(path)
					local pos = 1
					while true do
						local s, e = string.find(source, "%f[%w%.]ArtIcon%(", pos)
						if not s then
							break
						end
						-- The props table of the call: up to the matching ")" of a balanced scan.
						local depth, i = 1, e + 1
						while depth > 0 and i <= #source do
							local c = string.sub(source, i, i)
							if c == "(" then
								depth += 1
							elseif c == ")" then
								depth -= 1
							end
							i += 1
						end
						local call = string.sub(source, e, i)
						if not string.find(call, "Glyph%s*=") then
							local line = select(2, string.gsub(string.sub(source, 1, s), "\n", "")) + 1
							table.insert(missing, `{path}:{line}`)
						end
						pos = i
					end
				end
			end
		end
		scan("src/client")
		if #missing > 0 then
			error(`ArtIcon without Glyph: {table.concat(missing, ", ")}`)
		end
	end)
end)

-- Uploaded pictures: the bytes each Data/UiArtSheets id was made from (sha256 of art/ui/<file> or art/ui/single/<file>,
-- first 16 hex). 2026-12-16: ui_hudicons_01.png was redrawn in the repo after its upload, so the game cut the wrong
-- icons out of the old picture (the backpack showed the mail). A picture changed without a new id, or an id changed
-- without its picture, fails here. After an upload add the file with its new id and hash (the message prints them).
local UPLOADED: { [string]: { id: string, sha: string } } = {
	["ui_shop_16.png"] = { id = "rbxassetid://86319568900641", sha = "c865213167ad0168" },
	["ui_shop_15.png"] = { id = "rbxassetid://133597516366409", sha = "7c347ae7883bead4" },
	["ui_status_02.png"] = { id = "rbxassetid://108983529824976", sha = "de853ad03546a7d9" },
	["ui_shop_12.png"] = { id = "rbxassetid://92924989546331", sha = "fe05569f43ad6e1c" },
	["ui_shop_13.png"] = { id = "rbxassetid://124958586765894", sha = "fc2c46ae5e1061c7" },
	["ui_shop_14.png"] = { id = "rbxassetid://75702081320136", sha = "9881e3bef323593d" },
	["ui_map_02.png"] = { id = "rbxassetid://111388835024993", sha = "7db5da1137f5bbff" },
	["ui_hudicons_05.png"] = { id = "rbxassetid://109936963476298", sha = "fc32de0000fcea2a" },
	["ui_hud_02.png"] = { id = "rbxassetid://129866818239883", sha = "a4f07b362c820514" },
	["ui_emblems_04.png"] = { id = "rbxassetid://73791082402275", sha = "f9e0f12bdc49c90f" },
	["ui_emblems_03.png"] = { id = "rbxassetid://87625825241497", sha = "dd00f7aa208a4ded" },
	["ui_emblems_02.png"] = { id = "rbxassetid://93135300591744", sha = "fc4ca33c408b43de" },
	["ui_shop_11.png"] = { id = "rbxassetid://81630889634225", sha = "7e05e13ee98f33f9" },
	["bossowie__boss_azgor.jpg"] = { id = "rbxassetid://100153793287241", sha = "12090dc5e9fe86ec" },
	["bossowie__boss_grimrok.jpg"] = { id = "rbxassetid://138736369141057", sha = "62fdf7c34a6cbb57" },
	["bossowie__boss_hrimvald.jpg"] = { id = "rbxassetid://118607443420867", sha = "7672b89782dee0bc" },
	["bossowie__boss_morvane.jpg"] = { id = "rbxassetid://92273319961219", sha = "9d04548def23158c" },
	["bossowie__boss_vaelgrath.jpg"] = { id = "rbxassetid://83143604621579", sha = "b4d485d13f113f4f" },
	["klasy__portrait_cleric.jpg"] = { id = "rbxassetid://135065757764109", sha = "45a8feaa9fe95224" },
	["klasy__portrait_hunter.jpg"] = { id = "rbxassetid://118313261387277", sha = "a0900f2ebba2dc5e" },
	["klasy__portrait_mage.jpg"] = { id = "rbxassetid://78971674861142", sha = "772104d714fd93bb" },
	["klasy__portrait_warrior.jpg"] = { id = "rbxassetid://96120305489469", sha = "0befe94776520db8" },
	["loading__brama.jpg"] = { id = "rbxassetid://97918699324644", sha = "3c0ecf26ea106ffd" },
	["lochy__dungeon_azgor.jpg"] = { id = "rbxassetid://134673841190467", sha = "9cf8fd8a6c9484c7" },
	["lochy__dungeon_grimrok.jpg"] = { id = "rbxassetid://86999168750043", sha = "099e333ddf0dfb9e" },
	["lochy__dungeon_morvane.jpg"] = { id = "rbxassetid://77918825474039", sha = "0ad673179be99c1e" },
	["lochy__dungeon_vaelgrath.jpg"] = { id = "rbxassetid://105603693494876", sha = "9ec07f92f9d911e3" },
	["mapy__arena_pit.jpg"] = { id = "rbxassetid://97521652426339", sha = "3d8da6e3c23a9577" },
	["mapy__ashen.jpg"] = { id = "rbxassetid://138057196678984", sha = "9a0450d15027a474" },
	["mapy__ashen_cave.jpg"] = { id = "rbxassetid://102189904685594", sha = "365cb496c44b9dfd" },
	["mapy__ashen_lair.jpg"] = { id = "rbxassetid://104769158946046", sha = "5f03f83ad04a12a8" },
	["mapy__ashen_mine.jpg"] = { id = "rbxassetid://91576037948832", sha = "7db2a2514ab61a4e" },
	["mapy__city.jpg"] = { id = "rbxassetid://130949218484226", sha = "4486bf4f466aa527" },
	["mapy__dungeon_ashen.jpg"] = { id = "rbxassetid://114366978676996", sha = "9cc5ab387de0750b" },
	["mapy__dungeon_duskwood.jpg"] = { id = "rbxassetid://132968937757645", sha = "c95f5a5b6c9fe9fa" },
	["mapy__dungeon_frostpeak.jpg"] = { id = "rbxassetid://74238748829457", sha = "38a2db80396c08ed" },
	["mapy__dungeon_meadows.jpg"] = { id = "rbxassetid://94553777021120", sha = "10d745a8427aa561" },
	["mapy__duskwood.jpg"] = { id = "rbxassetid://122392318697050", sha = "2424ae3f6695578b" },
	["mapy__duskwood_barrow.jpg"] = { id = "rbxassetid://97790830030950", sha = "cd6e29a059d1f824" },
	["mapy__duskwood_cave.jpg"] = { id = "rbxassetid://128461891170932", sha = "4659eec796111556" },
	["mapy__duskwood_den.jpg"] = { id = "rbxassetid://113289933282249", sha = "4f7ad64eed287517" },
	["mapy__frostpeak.jpg"] = { id = "rbxassetid://127769049573683", sha = "7244d2005f349581" },
	["mapy__frostpeak_cave.jpg"] = { id = "rbxassetid://84849908769927", sha = "875c0869215b27b1" },
	["mapy__frostpeak_grotto.jpg"] = { id = "rbxassetid://104952424767862", sha = "bccb850a840f198d" },
	["mapy__frostpeak_hold.jpg"] = { id = "rbxassetid://113395002291733", sha = "a2e8edffb33e87ab" },
	["mapy__meadows.jpg"] = { id = "rbxassetid://106094466557915", sha = "39b84fba8ca7d766" },
	["mapy__meadows_burrow.jpg"] = { id = "rbxassetid://131413782067837", sha = "3b305a08598421b4" },
	["mapy__meadows_cave.jpg"] = { id = "rbxassetid://121931935229021", sha = "ba8b3e580f0d4696" },
	["mapy__meadows_hideout.jpg"] = { id = "rbxassetid://87753835054247", sha = "fefaf30203c419e2" },
	["mapy__world.jpg"] = { id = "rbxassetid://133422293801927", sha = "3e6fb17f8932710a" },
	["ui_emblems_01.png"] = { id = "rbxassetid://73292832044352", sha = "acb6664f0ac91bd9" },
	["ui_hud_01.png"] = { id = "rbxassetid://124807085258695", sha = "7f90d3a9abd59647" },
	["ui_hudframes_01.png"] = { id = "rbxassetid://98270846821672", sha = "68f75afc7d95d2f0" },
	["ui_hudfx_01.png"] = { id = "rbxassetid://97569263475267", sha = "861aaf4989c5fa15" },
	["ui_hudicons_01.png"] = { id = "rbxassetid://134268953929071", sha = "aab4bc204372e6b1" },
	["ui_hudicons_02.png"] = { id = "rbxassetid://131648177307947", sha = "2baeeaf538f5cc0b" },
	["ui_hudicons_03.png"] = { id = "rbxassetid://94921479089517", sha = "090babb81222ebca" },
	["ui_hudicons_04.png"] = { id = "rbxassetid://128175093477794", sha = "6e82707fe69b88e9" },
	["ui_looks_01.png"] = { id = "rbxassetid://106973246518508", sha = "cfaddc37fea9b926" },
	["ui_looks_02.png"] = { id = "rbxassetid://92766818159535", sha = "f923b609bae83918" },
	["ui_looks_03.png"] = { id = "rbxassetid://109722720897760", sha = "e299a6da2c725f91" },
	["ui_starters_01.png"] = { id = "rbxassetid://110096187298174", sha = "832f87a7664c5f03" },
	["ui_starters_02.png"] = { id = "rbxassetid://76669121048336", sha = "5b1732c43254b65e" },
	["ui_looks_k_01.png"] = { id = "rbxassetid://78514258353646", sha = "e6e7bcc9ee16c693" },
	["ui_looks_k_02.png"] = { id = "rbxassetid://93845171460644", sha = "db11b857152e73b9" },
	["ui_starters_k_01.png"] = { id = "rbxassetid://115923827307781", sha = "f862ad7e4653dfb2" },
	["ui_starters_k_02.png"] = { id = "rbxassetid://118555590124551", sha = "20f7da0e97ebb232" },
	["ui_map_01.png"] = { id = "rbxassetid://112960563468152", sha = "b492a673666fe6de" },
	["ui_shop_01.png"] = { id = "rbxassetid://83352094070325", sha = "eb443cfcd51f9e6b" },
	["ui_shop_02.png"] = { id = "rbxassetid://98399049279845", sha = "4bfa8d825e29946e" },
	["ui_shop_03.png"] = { id = "rbxassetid://106433066557598", sha = "a3a708d3f75bc463" },
	["ui_shop_04.png"] = { id = "rbxassetid://125179096569458", sha = "bbc6a498e5212b7b" },
	["ui_shop_05.png"] = { id = "rbxassetid://111623774106242", sha = "ec0459ce03b3fae6" },
	-- 2026-12-23: uploaded from the laptop (6be65eb90)
	["ui_shop_06.png"] = { id = "rbxassetid://115829845610322", sha = "ee9653a329f499b4" },
	["ui_shop_07.png"] = { id = "rbxassetid://70871770857405", sha = "12cac286e58367f5" },
	["ui_shop_08.png"] = { id = "rbxassetid://124550880513271", sha = "6768f7e466f542b0" },
	["ui_shop_09.png"] = { id = "rbxassetid://118795682586240", sha = "3954cd082136e3b5" },
	["ui_shop_10.png"] = { id = "rbxassetid://120252646668585", sha = "174afe5f18bc78cc" },
	["ui_skills_01.png"] = { id = "rbxassetid://97977865825095", sha = "b5e672c9e7aaa054" },
	["ui_skills_02.png"] = { id = "rbxassetid://90358026375915", sha = "22cc479ba55ae2b0" },
	["ui_skills_03.png"] = { id = "rbxassetid://97587368096000", sha = "cc67d76a3a54b2e7" },
	["ui_skills_04.png"] = { id = "rbxassetid://104680338136273", sha = "5b70c82c00c7f559" },
	["ui_skills_05.png"] = { id = "rbxassetid://111616780033574", sha = "7e3d0d00ff46aafc" },
	["ui_skills_06.png"] = { id = "rbxassetid://93035678718123", sha = "17423d0fd9fe6b92" },
	["ui_skills_07.png"] = { id = "rbxassetid://102916994069613", sha = "aa71b8f9e932b276" },
	["ui_skills_08.png"] = { id = "rbxassetid://101933736337458", sha = "f532bf06000aba8f" },
	["ui_skills_09.png"] = { id = "rbxassetid://127211284658885", sha = "c83a96b6cc28ed5a" },
	["ui_skills_10.png"] = { id = "rbxassetid://131068993865128", sha = "fde15024fc5c8394" },
	["ui_status_01.png"] = { id = "rbxassetid://120339597298804", sha = "1c02800e6dee8a7c" },
}

T.describe("uploaded pictures match their ids", function()
	local serde = require("@lune/serde")
	local function pathOf(file: string): string?
		for _, p in { `art/ui/{file}`, `art/ui/single/{file}` } do
			if fs.isFile(p) then
				return p
			end
		end
		return nil
	end
	T.it("every file with an id has the bytes it was uploaded with", function()
		local bad = {}
		for file, id in Sheets do
			if id == "" then
				continue
			end
			local path = pathOf(file)
			local sha = if path then string.sub(serde.hash("sha256", fs.readFile(path)), 1, 16) else "missing"
			local pin = UPLOADED[file]
			if not pin or pin.id ~= id or pin.sha ~= sha then
				table.insert(
					bad,
					`{file} (id {id}, file sha {sha}, pinned {if pin then `{pin.id} / {pin.sha}` else "nothing"})`
				)
			end
		end
		for file in UPLOADED do
			if (Sheets :: { [string]: string })[file] == nil or Sheets[file] == "" then
				table.insert(bad, `{file}: pinned, but Data/UiArtSheets has no id`)
			end
		end
		table.sort(bad)
		if #bad > 0 then
			error(
				"arkusz zmieniony, a id nie (albo odwrotnie) — wgraj ponownie i wpisz nowe id w Data/UiArtSheets, "
					.. "potem id i sha w UPLOADED (tests/uiart.spec.luau): "
					.. table.concat(bad, "; ")
			)
		end
	end)
end)
