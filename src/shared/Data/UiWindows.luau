--!strict
-- S135/S136 "Parchment and iron" (DESIGN §23): every window registered with WindowManager.Register has an entry here
-- and every file under UI/Screens belongs to a window or to SCREENS. `files` are paths under src/client (a folder
-- means every file in it); `surface` is the surface the window or screen draws on:
--   paper  windows, cards and sheets (parchment body, iron frame and title bar; WindowManager passes it to Window)
--   iron   HUD, overlays over the game world and the admin panel (dark iron tiles with a brass edge)
-- `session` is the session that moved it. tests/uitheme.spec checks the registrations, the files and that no legacy
-- token, colour literal or text-size literal is left in any of them.

export type SurfaceName = string -- "paper" | "iron"
export type Entry = { files: { string }, surface: SurfaceName, session: string, why: string? }

local function win(session: string, surface: SurfaceName, files: { string }, why: string?): Entry
	return table.freeze({ files = table.freeze(files), surface = surface, session = session, why = why })
end

local UiWindows = {}

UiWindows.list = table.freeze({
	-- S135
	skills = win("S135", "paper", { "UI/Screens/SkillsWindow" }),
	character = win("S135", "paper", { "UI/Screens/CharacterWindow", "UI/Screens/BackpackPanel.luau" }),
	inventory = win("S135", "paper", { "UI/Screens/BackpackPanel.luau" }),
	menu = win("S135", "paper", { "UI/Screens/GameMenu.luau" }),
	settings = win("S135", "paper", { "UI/Screens/GameMenu.luau" }), -- UI plan phase 3: the settings of the menu
	-- Q-dialogi: one "Rozmowa" window with the quest pane (the "questnpc" window is gone)
	npc = win("S135", "paper", { "UI/Screens/NpcDialog.luau", "UI/Screens/QuestDialog.luau" }),
	shop = win("S135", "paper", { "UI/Screens/ShopWindow.luau" }),
	quests = win("S135", "paper", { "UI/Screens/QuestJournal.luau" }),
	trade = win("S135", "paper", { "UI/Screens/TradeWindow.luau" }),
	mail = win("S135", "paper", { "UI/Screens/MailWindow.luau" }),
	mailCompose = win("S135", "paper", { "UI/Screens/MailCompose.luau" }),
	profile = win("S135", "paper", { "UI/Screens/ProfileWindow.luau" }),
	party = win("S135", "paper", { "UI/Screens/PartyWindow.luau", "UI/Screens/PartyFinder.luau" }),
	-- S136
	deposit = win("S136", "paper", { "UI/Screens/DepositWindow.luau" }),
	blacksmith = win("S136", "paper", { "UI/Screens/BlacksmithWindow" }),
	-- owner 2026-12-15: the Great Forge's crafters (the same module, Mode = the crafter)
	weaponsmith = win("S136", "paper", { "UI/Screens/BlacksmithWindow" }),
	armorer = win("S136", "paper", { "UI/Screens/BlacksmithWindow" }),
	jeweler = win("S136", "paper", { "UI/Screens/BlacksmithWindow" }),
	alchemy = win("S136", "paper", { "UI/Screens/AlchemyWindow.luau" }),
	cauldron = win("S136", "paper", { "UI/Screens/CauldronWindow.luau" }), -- 2026-12-15: the Cauldron of Experiments
	backpacks = win("S136", "paper", { "UI/Screens/BackpackShop.luau" }),
	unbind = win("S136", "paper", { "UI/Screens/UnbindPicker.luau" }),
	huntshop = win("S136", "paper", { "UI/Screens/HuntShopWindow.luau" }),
	wanderer = win("S136", "paper", { "UI/Screens/WanderingMerchantWindow.luau" }), -- S159w
	portalshop = win("S136", "paper", { "UI/Screens/PortalShopWindow.luau" }), -- S160k
	expfreeze = win("S136", "paper", { "UI/Screens/ExpFreezeWindow.luau" }), -- shop audit 2026-12-15 (P3)
	angler = win("S136", "paper", { "UI/Screens/AnglerWindow.luau", "UI/Screens/AnglerOrders.luau" }), -- owner 2026-12-15: the Master Angler
	wagon = win("S136", "paper", { "UI/Screens/WagonWindow.luau" }), -- open world S2: an outpost's wagon (WagonService)
	auction = win("S136", "paper", { "UI/Screens/AuctionWindow" }),
	-- powroty merge 2026-12-15: the one window of the daily / weekly notices (any board, the HUD line, the journal)
	questboard = win("S136", "paper", { "UI/Screens/QuestBoard.luau" }),
	guild = win("S136", "paper", { "UI/Screens/GuildWindow" }),
	guildfound = win("S136", "paper", { "UI/Screens/GuildFound.luau" }),
	map = win("S136", "paper", { "UI/Screens/WorldMap" }),
	areapicker = win("S136", "paper", { "UI/Screens/AreaPicker.luau" }),
	mounts = win("S136", "paper", { "UI/Screens/MountWindow.luau" }),
	rankings = win("S136", "paper", { "UI/Screens/RankingsWindow.luau" }),
	arena = win("S136", "paper", { "UI/Screens/ArenaWindow" }),
	bloodmoon = win("S136", "paper", { "UI/Screens/BloodMoonWindow.luau" }),
	dungeon = win("S136", "paper", { "UI/Screens/DungeonWindow.luau" }),
	login = win("S136", "paper", { "UI/Screens/LoginReward.luau" }),
	lootlog = win("S136", "paper", { "UI/Screens/LootLog.luau" }),
	chatshown = win("audyt-czat", "paper", { "UI/Screens/ChatShown.luau" }), -- 2026-12-15: items shown in the chat
	stonepicker = win("S136", "paper", { "UI/Screens/StonePicker.luau" }),
	premium = win("S136", "paper", { "UI/Screens/PremiumShop" }),
	vip = win("S136", "paper", { "UI/Screens/VipWindow.luau" }),
	wardrobe = win("S136", "paper", {
		"UI/Screens/Wardrobe/init.luau",
		"UI/Screens/Wardrobe/Model.luau",
		"UI/Screens/Wardrobe/Obtain.luau",
		"UI/Screens/Wardrobe/Depts.luau",
		"UI/Screens/Wardrobe/Pills.luau",
		"UI/Screens/Wardrobe/Preview.luau",
		"UI/Screens/Wardrobe/Shelf.luau",
		"UI/Screens/Wardrobe/Picked.luau",
		"UI/Screens/Wardrobe/Sets.luau",
		"UI/Screens/WardrobeTransmog.luau",
		"UI/Components/LookTile.luau",
	}), -- S154: the weapon looks tab
	look = win("S136", "paper", { "UI/Screens/LookWindow.luau" }),
	pet = win("S136", "paper", { "UI/Screens/PetWindow.luau" }), -- owner 2026-12-15: pet levels (PetController)
	fightlog = win("S136", "paper", { "UI/Screens/FightLogWindow.luau" }),
	friends = win("S136", "paper", { "UI/Screens/FriendsWindow.luau" }),
	dev = win("S136", "iron", { "UI/Screens/DevWindow" }, "admin overlay on iron at the right edge"),
	-- S151b
	achievements = win("S151b", "paper", { "UI/Screens/AchievementsWindow" }),
	-- S152b
	season = win("S152b", "paper", { "UI/Screens/SeasonPass.luau" }),
	-- S153
	whatsnew = win("S153", "paper", { "UI/Screens/WhatsNew.luau" }),
} :: { [string]: Entry })

-- S136: screens outside windows (HUD, overlays, full-screen screens, cards) and their surface.
UiWindows.SCREENS = table.freeze({
	["UI/Screens/Hud"] = "iron",
	["UI/Screens/Hud/WorldBossPanel.luau"] = "iron", -- S149b: the world boss panel (also under Hud; named for the list)
	["UI/Screens/Hud/AchievementToast.luau"] = "iron", -- S151: the achievement toast (also under Hud; named for the list)
	["UI/Screens/Hud/SeasonButton.luau"] = "iron", -- S152b: the season pass button (also under Hud; named for the list)
	["UI/Screens/Hud/TutorialHint.luau"] = "iron", -- S155: the tutorial hint (also under Hud; named for the list)
	["UI/Screens/PartyFrames.luau"] = "iron",
	["UI/Screens/Cutscene.luau"] = "iron",
	["UI/Screens/EmoteWheel.luau"] = "iron",
	["UI/Screens/FishingGame.luau"] = "iron",
	["UI/Screens/CatchCard.luau"] = "iron", -- lowienie-R02: the card after a catch
	["UI/Screens/FightCard.luau"] = "iron",
	["UI/Screens/CharacterSelect/init.luau"] = "iron", -- the veil over the world
	["UI/Screens/CharacterSelect/SlotCard.luau"] = "paper",
	["UI/Screens/CharacterSelect/Creator.luau"] = "paper",
	["UI/Screens/CharacterSelect/ClassScene.luau"] = "iron", -- start-R02 kreator: the 3D scene in the creator
	["UI/Screens/BossReward.luau"] = "paper",
	["UI/Screens/LegendReveal.luau"] = "paper",
	["UI/Screens/ArenaOffer.luau"] = "paper",
	["UI/Screens/ReadyCheck.luau"] = "paper",
	["UI/Screens/PlayerMenu.luau"] = "paper",
	["UI/Screens/HudEditor.luau"] = "iron", -- HUD R02: the "Układ HUD" layout mode over the HUD
	["UI/Screens/ChapterCard.luau"] = "paper", -- Q-nagrody: the chapter card (a wooden board over the dimmed screen)
} :: { [string]: SurfaceName })

-- The surface a window draws on (unknown ids: parchment).
function UiWindows.surface(id: string): SurfaceName
	local entry = UiWindows.list[id]
	return if entry then entry.surface else "paper"
end

return UiWindows
