--!strict
-- Asset ids of the interface pictures (S119): one row per file of art/ui (atlases ui_<atlas>_<NN>.png and the single
-- pictures single/<folder>__<name>.jpg), key = file name. Filled in after the upload (MCP upload_image or the owner's
-- Bulk Import, docs/ANIMACJE.md "Grafiki interfejsu (S119)"). tools/icons/import_ui.py writes "" for every new or
-- changed file and keeps the other rows; an empty id = not uploaded yet, so the UI keeps its glyphs for that file.

local SHEETS: { [string]: string } = {
	["bossowie__boss_azgor.jpg"] = "rbxassetid://100153793287241",
	["bossowie__boss_grimrok.jpg"] = "rbxassetid://138736369141057",
	["bossowie__boss_hrimvald.jpg"] = "rbxassetid://118607443420867",
	["bossowie__boss_morvane.jpg"] = "rbxassetid://92273319961219",
	["bossowie__boss_vaelgrath.jpg"] = "rbxassetid://83143604621579",
	["klasy__portrait_cleric.jpg"] = "rbxassetid://135065757764109",
	["klasy__portrait_hunter.jpg"] = "rbxassetid://118313261387277",
	["klasy__portrait_mage.jpg"] = "rbxassetid://78971674861142",
	["klasy__portrait_warrior.jpg"] = "rbxassetid://96120305489469",
	["loading__brama.jpg"] = "", -- HUD R02 F0c: to upload
	["lochy__dungeon_azgor.jpg"] = "rbxassetid://134673841190467",
	["lochy__dungeon_grimrok.jpg"] = "rbxassetid://86999168750043",
	["lochy__dungeon_morvane.jpg"] = "rbxassetid://77918825474039",
	["lochy__dungeon_vaelgrath.jpg"] = "rbxassetid://105603693494876",
	["mapy__arena_pit.jpg"] = "rbxassetid://97521652426339",
	["mapy__ashen.jpg"] = "rbxassetid://138057196678984",
	["mapy__ashen_cave.jpg"] = "rbxassetid://102189904685594",
	["mapy__ashen_lair.jpg"] = "rbxassetid://104769158946046",
	["mapy__ashen_mine.jpg"] = "rbxassetid://91576037948832",
	["mapy__city.jpg"] = "rbxassetid://130949218484226",
	["mapy__dungeon_ashen.jpg"] = "rbxassetid://114366978676996",
	["mapy__dungeon_duskwood.jpg"] = "rbxassetid://132968937757645",
	["mapy__dungeon_frostpeak.jpg"] = "rbxassetid://74238748829457",
	["mapy__dungeon_meadows.jpg"] = "rbxassetid://94553777021120",
	["mapy__duskwood.jpg"] = "rbxassetid://122392318697050",
	["mapy__duskwood_barrow.jpg"] = "rbxassetid://97790830030950",
	["mapy__duskwood_cave.jpg"] = "rbxassetid://128461891170932",
	["mapy__duskwood_den.jpg"] = "rbxassetid://113289933282249",
	["mapy__frostpeak.jpg"] = "rbxassetid://127769049573683",
	["mapy__frostpeak_cave.jpg"] = "rbxassetid://84849908769927",
	["mapy__frostpeak_grotto.jpg"] = "rbxassetid://104952424767862",
	["mapy__frostpeak_hold.jpg"] = "rbxassetid://113395002291733",
	["mapy__meadows.jpg"] = "rbxassetid://106094466557915",
	["mapy__meadows_burrow.jpg"] = "rbxassetid://131413782067837",
	["mapy__meadows_cave.jpg"] = "rbxassetid://121931935229021",
	["mapy__meadows_hideout.jpg"] = "rbxassetid://87753835054247",
	["mapy__world.jpg"] = "rbxassetid://133422293801927",
	["ui_emblems_01.png"] = "rbxassetid://73292832044352",
	["ui_hud_01.png"] = "rbxassetid://124807085258695",
	["ui_hudframes_01.png"] = "", -- HUD R02 F0c: to upload
	["ui_hudfx_01.png"] = "", -- HUD R02 F0c: to upload
	["ui_hudicons_01.png"] = "", -- HUD R02 ikony: to upload
	["ui_hudicons_02.png"] = "", -- HUD R02 ikony: to upload
	["ui_map_01.png"] = "rbxassetid://112960563468152",
	["ui_shop_01.png"] = "rbxassetid://83352094070325",
	["ui_shop_02.png"] = "rbxassetid://98399049279845",
	["ui_shop_03.png"] = "rbxassetid://106433066557598",
	["ui_shop_04.png"] = "rbxassetid://125179096569458",
	["ui_shop_05.png"] = "rbxassetid://111623774106242",
	["ui_skills_01.png"] = "rbxassetid://92037923766416",
	["ui_skills_02.png"] = "rbxassetid://94809828590778",
	["ui_skills_03.png"] = "rbxassetid://112194165460068",
	["ui_status_01.png"] = "rbxassetid://120339597298804",
}

return table.freeze(SHEETS)
