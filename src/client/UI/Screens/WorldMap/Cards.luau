--!strict
-- Contents of the world map cards (S25, DESIGN §23) as DetailCard specs: NPC (3D figure, role, greeting,
-- services, the shop's first items for the player's level, quests at this NPC, distance or route), portal
-- (target map, its levels and zone, the recommended area there), monster area (kinds as rows -> monster
-- sub-card), gathering node / fishing spot, party member and own mark; monsters, caves, dungeons, (S134i) Elite II
-- hideouts and (S149b) the world boss live in
-- WorldMap/CreatureCards, shared helpers in WorldMap/CardKit. Actions: Guide, Walk (same map), Centre,
-- Show map, Profile, Remove.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local AreaProfileText = require(script.Parent.Parent.Parent.AreaProfileText)
local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local CardKit = require(script.Parent.CardKit)
local CityLandmarks = require(ReplicatedStorage.Shared.Logic.CityLandmarks)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CreatureCards = require(script.Parent.CreatureCards)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local DetailCard = require(script.Parent.DetailCard)
local Fish = require(ReplicatedStorage.Shared.Data.Fish)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local ItemValue = require(ReplicatedStorage.Shared.Logic.ItemValue)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapMarks = require(ReplicatedStorage.Shared.Data.MapMarks)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local NavTarget = require(script.Parent.Parent.Parent.NavTarget)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local NpcQuests = require(script.Parent.Parent.Parent.NpcQuests)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Outposts = require(ReplicatedStorage.Shared.Data.Outposts)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local QuestText = require(script.Parent.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local ShopPrice = require(ReplicatedStorage.Shared.Logic.ShopPrice)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local ShopStock = require(ReplicatedStorage.Shared.Logic.ShopStock)
local Shops = require(ReplicatedStorage.Shared.Data.Shops)
local Spawns = require(ReplicatedStorage.Shared.Data.Spawns)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local Wagon = require(ReplicatedStorage.Shared.Logic.Wagon)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

type Spec = DetailCard.Spec
type Section = DetailCard.Section
type Action = DetailCard.Action
type Target = NavTarget.Target

export type Context = CardKit.Context

local Cards = {}

local T = CardKit.T
local SHOP_PREVIEW = 6
local isOpen, mapName, levelsOf, bandColor = CardKit.isOpen, CardKit.mapName, CardKit.levelsOf, CardKit.bandColor
local whereLine, moveActions, centreAction = CardKit.whereLine, CardKit.moveActions, CardKit.centreAction
local kindRow, rarityWord = CardKit.kindRow, CardKit.rarityWord
local ZONE_COLORS = CardKit.ZONE_COLORS

-- Plain signs for a service whose picture (UiArt.serviceIcon) did not load; never a character of the colour emoji font.
local SERVICE_ICONS: { [string]: string } = {
	shop = "$",
	heal = "♡",
	deposit = "¤",
	blacksmith = "┳",
	backpacks = "▣",
	alchemy = "◊",
	guild = "▲",
	auction = "▽",
	mail = "≡",
	quests = "□",
	story = "!",
	vendors = "⇔", -- S95: the dealer points to the class vendors
	huntshop = "↗", -- S134k: the Huntmaster's shop (Hunter's Marks)
	portalshop = "◈", -- S160k: the Portal Master's teleport stones
	expreset = "∞", -- owner 2026-12-08: the Monk of Oblivion
	expfreeze = "∞", -- owner 2026-12-10: the Monk of Oblivion
}

-- The item a shop entry sells (S31: the same instance as the shop window and the price).
local function previewItem(entry: Shops.Entry): Types.ItemInstance
	return ItemValue.entryItem(entry)
end

-- First entries of a shop the character can use now (the newest tiers first in class shops).
local function shopSection(shopId: string, level: number, class: string): Section?
	local shop = Shops.get(shopId)
	if not shop or #shop.entries == 0 then
		return nil -- S95: the dealer only buys and sells back
	end
	local usable: { Shops.Entry } = {}
	local offered: { Shops.Entry } = {}
	for _, entry in ShopStock.at(shop, Clock.now()) do
		if ShopPrice.offered(entry, class) then
			table.insert(offered, entry)
		end
	end
	for _, entry in offered do
		local item = previewItem(entry)
		local need = entry.level or ItemRoll.requiredLevel(item)
		local classOk = ShopPrice.usableBy(entry, class)
		if need <= level and classOk and Items.get(entry.item) then
			table.insert(usable, entry)
		end
	end
	if shop.class then -- S95: class vendors
		table.sort(usable, function(a, b)
			return (a.level or 0) > (b.level or 0)
		end)
	end
	if #usable == 0 then
		for i = 1, math.min(SHOP_PREVIEW, #offered) do
			table.insert(usable, offered[i])
		end
	end
	local discount = State.Get({ "derived", "values", "potionDiscount" }) or 0
	local items: { DetailCard.ItemRow } = {}
	for i = 1, math.min(SHOP_PREVIEW, #usable) do
		local entry = usable[i]
		local item = previewItem(entry)
		table.insert(items, {
			item = item,
			text = ItemText.name(entry.item, nil, entry.el),
			color = ItemText.rarityName(item.rarity, "paper"),
			sub = T("worldmap.card.price", { price = Format.number(ShopPrice.unit(entry, level, discount, shop)) }),
			tooltip = { shop = shop, shopEntry = entry, potionDiscount = discount, merchantOpen = false, hints = false },
		})
	end
	local lines: { DetailCard.Line } = {}
	local more = #usable - #items
	if more > 0 then
		table.insert(lines, { text = T("worldmap.card.shopMore", { n = more }), color = Theme.Paper.TextMuted })
	end
	return { title = T("worldmap.card.shop"), items = items, lines = lines, shop = true }
end

-- Quests at an NPC --------------------------------------------------------------------------------------------

-- S29: the objective rows of a quest the character has taken (the same rows as the tracker and the journal):
-- finished objectives green, "Return to: <NPC>" when complete and handed in elsewhere.
local function objectiveLines(lines: { DetailCard.Line }, quests: any, row: NpcQuests.Row, npcId: string)
	local objectives: { Quests.Objective }, progress: any, turnIn: string
	if row.kind == "contract" then
		-- S99: the active hunting contract (handed in at the board or its scout); S134k: one line per active contract of
		-- the row's mode this NPC gives and takes (at most five; the row's count)
		local shown = 0
		for _, taken in Contracts.activeList(Contracts.stateOf(quests)) do
			local done = Contracts.isTakenComplete(taken)
			local mine = Contracts.isGiver(npcId, taken.contract)
			if mine and (row.mode == "turnIn") == done and row.mode ~= "offer" and shown < 5 then
				shown += 1
				table.insert(lines, {
					text = `   {QuestText.contractObjective(T, taken.contract, taken.entry.progress[1] or 0)}`,
					color = if done then Theme.Paper.Success else Theme.Paper.Text,
				})
			end
		end
		return
	elseif row.kind == "main" then
		local quest = Quests.Main.get(row.id)
		local main = quests.main
		if not quest or type(main) ~= "table" or main.id ~= quest.id then
			return
		end
		objectives, progress, turnIn = quest.objectives, main.progress, quest.turnIn
	else
		local quest = Quests.npcQuest(row.id)
		local entry = SideQuests.activeOf(quests)[row.id]
		if not quest or type(entry) ~= "table" then
			return
		end
		objectives, progress, turnIn = quest.objectives, entry.progress, quest.turnIn
	end
	local list = QuestText.rows(Fusion.peek, objectives, progress, turnIn)
	for _, line in QuestText.richRows(Fusion.peek, list, row.mode == "active", "paper") do
		table.insert(lines, { text = `   {line}`, color = Theme.Paper.Text })
	end
end

-- Rewards of a quest row (S31): shown under its line, except for quests not reachable yet.
local function rewardOf(row: NpcQuests.Row): Quests.Reward?
	if row.kind == "contract" then
		-- S134k: a row of several contracts shows no single reward
		local contract = Quests.Contracts.get(row.id)
		return if contract and (row.count or 1) == 1 then contract.reward else nil
	end
	if row.kind == "main" then
		local quest = Quests.Main.get(row.id)
		return if quest then quest.reward else nil
	end
	local quest = Quests.npcQuest(row.id)
	return if quest then quest.reward else nil
end

-- S99: the title of a quest row (the hunting contract: one key with arguments).
local function rowTitle(row: NpcQuests.Row): string
	if row.kind == "contract" then
		if (row.count or 1) > 1 then
			return T("contract.titleMany", { n = row.count }) -- S134k
		end
		local contract = Quests.Contracts.get(row.id)
		return if contract then QuestText.contractTitle(T, contract) else row.id
	end
	return T(`quest.{row.id}.title`)
end

-- One section per quest (its line, objectives and rewards); the first one carries the "Quests" title.
local function questSections(npcId: string, level: number): { Section }
	local quests = State.Get({ "character", "quests" })
	local sections: { Section } = {}
	if type(quests) ~= "table" then
		return sections
	end
	local lines: { DetailCard.Line } = {}
	local function flush(rewards: { DetailCard.RewardRow }?)
		if #lines > 0 then
			table.insert(sections, {
				title = if #sections == 0 then T("worldmap.card.quests") else nil,
				lines = lines,
				rewards = rewards,
			})
			lines = {}
		end
	end
	-- S27: story and side quests of this NPC (UI/NpcQuests, the same list as the NPC dialog).
	local KEYS = {
		turnIn = "worldmap.card.questTurnIn",
		offer = "worldmap.card.questNew",
		active = "worldmap.card.questActive",
	}
	-- owner 2026-12-27: the quests to come are one line ("Later (4)"), the card lists what is there now
	local later, from = 0, nil :: number?
	for _, row in NpcQuests.rows(quests, level, npcId) do
		-- S98: the quest's category in front of its title (quest.tab.<category>); S99: one title function per kind
		local title = `{T(`quest.tab.{row.category}`)} · {rowTitle(row)}`
		if row.mode == "later" then
			later += 1
			from = from or NpcQuests.minLevel(row)
		else
			local strong = row.mode ~= "active"
			table.insert(lines, {
				text = T(KEYS[row.mode], { title = title }),
				color = if strong then Theme.Paper.Heading else Theme.Paper.TextMuted,
				bold = strong,
			})
			if row.mode ~= "offer" then
				objectiveLines(lines, quests, row, npcId)
			end
			local reward = rewardOf(row)
			flush(if reward then { { id = row.id, reward = reward } } else nil)
		end
	end
	if later > 0 then
		local text = T("quest.later.title", { n = later })
		table.insert(lines, {
			text = if from and from > level then `{text} · {T("quest.fromLevel", { level = from })}` else text,
			color = Theme.Paper.TextMuted,
		})
	end
	if npcId == NpcMarks.BOARD and type(quests.daily) == "table" then
		-- powroty: "Daily contracts: 1 of 3 left", and the chest / a contract waiting for room
		local ready, left = Dailies.waiting(quests.daily, Quests.Daily.PER_DAY)
		table.insert(lines, {
			text = T("worldmap.card.daily", { left = left, total = Quests.Daily.PER_DAY }),
			color = Theme.Paper.Text,
		})
		if ready > 0 then
			table.insert(lines, {
				text = T("worldmap.card.dailyReady", { n = ready }),
				color = Theme.Paper.Heading,
				bold = true,
			})
		end
	end
	-- S98: the weekly contracts with the week's boss contract
	local weekly = if npcId == NpcMarks.BOARD then quests.weekly else nil
	if type(weekly) == "table" then
		local ready, left = QuestLogic.weeklyOpen(weekly)
		local total = Quests.Weekly.PER_WEEK + (if type(weekly.boss) == "table" then 1 else 0)
		table.insert(lines, {
			text = T("worldmap.card.weekly", { left = left, total = total }),
			color = Theme.Paper.Text,
		})
		if ready > 0 then
			table.insert(lines, {
				text = T("worldmap.card.weeklyReady", { n = ready }),
				color = Theme.Paper.Heading,
				bold = true,
			})
		end
	end
	flush(nil)
	return sections
end

-- Cards ----------------------------------------------------------------------------------------------------

function Cards.npc(ctx: Context, npcId: string): Spec?
	local def = Npcs.get(npcId)
	-- S104: no card for an NPC the character does not see yet (NpcDef.showFrom)
	if not def or NpcMarkState.isHidden(npcId) then
		return nil
	end
	local map = Maps.get(def.map)
	local intro: { DetailCard.Line } = {
		{ text = `„{T(def.greetingKey)}”`, color = Theme.Paper.TextMuted, italic = true },
		whereLine(ctx, def.map, def.position.x, def.position.z),
	}
	local sections: { Section } = { { lines = intro } }
	local chips: { DetailCard.Chip } = {}
	for _, service in def.services do
		table.insert(chips, {
			icon = SERVICE_ICONS[service] or "•",
			art = UiArt.serviceIcon(service),
			text = T(`npc.service.{service}`),
		})
	end
	if #chips > 0 then
		table.insert(sections, { title = T("worldmap.card.services"), chips = chips })
	end
	for _, section in questSections(def.id, ctx.level) do
		table.insert(sections, section)
	end
	if def.shop and table.find(def.services, "shop") then
		local shop = shopSection(def.shop, ctx.level, ctx.class)
		if shop then
			table.insert(sections, shop)
		end
	end
	local target: Target = {
		map = def.map,
		x = def.position.x,
		z = def.position.z,
		npc = def.id,
		kind = "npc",
		id = def.id,
		labelKey = def.nameKey,
	}
	return {
		icon = def.icon,
		art = UiArt.serviceOfNpc(def), -- S119
		title = T(def.nameKey),
		subtitle = `{T(`npc.{def.id}.role`)} · {mapName(def.map)}`,
		subtitleColor = Theme.Paper.Heading,
		accent = if map then ZONE_COLORS[map.zone] else nil,
		preview = if def.body == "board"
			then {
				kind = "glyph",
				id = def.id,
				glyph = def.icon,
				art = UiArt.serviceOfNpc(def),
				color = Theme.Paper.Text,
			}
			else { kind = "npc", id = def.id, glyph = def.icon, art = UiArt.serviceOfNpc(def) },
		sections = sections,
		actions = moveActions(ctx, target, { centreAction(ctx, def.map, def.position.x, def.position.z) }),
	}
end

function Cards.portal(ctx: Context, portalId: string): Spec?
	local portal = Portals.get(portalId)
	local target = portal and Maps.get(portal.target)
	if not portal or not target then
		return nil
	end
	local open = isOpen(target.id)
	local lines: { DetailCard.Line } = {}
	if open then
		if target.id ~= "city" then
			table.insert(lines, {
				text = T("worldmap.card.levels", { min = target.minLevel, max = target.maxLevel }),
				color = bandColor({ target.minLevel, target.maxLevel }, ctx.level),
				bold = true,
			})
		end
		table.insert(lines, { text = T(`zone.{target.zone}`), color = ZONE_COLORS[target.zone] })
		local best = if Areas.byMap[target.id] then AreaAdvice.best(ctx.level, target.id) else nil
		if best then
			table.insert(lines, {
				text = T("worldmap.card.recommended", {
					name = T(best.nameKey),
					min = best.lv[1],
					max = best.lv[2],
				}),
				color = bandColor(best.lv, ctx.level),
			})
		end
		table.insert(lines, whereLine(ctx, portal.map, portal.x, portal.z))
	else
		table.insert(lines, { text = T("worldmap.soon"), color = Theme.Paper.TextMuted, bold = true })
	end
	local walkTarget: Target = {
		map = portal.map,
		x = portal.x,
		z = portal.z,
		kind = "portal",
		id = portal.id,
		labelKey = target.nameKey,
	}
	local actions: { Action } = if open
		then moveActions(ctx, walkTarget, {
			{
				text = T("worldmap.action.showMap"),
				onClick = function()
					ctx.showMap(target.id)
				end,
			},
		})
		else {}
	return {
		icon = "◎",
		iconColor = Theme.readable(UiPalette.map.portal, "paper", 3),
		art = UiArt.mapIcon("portal"), -- S119
		title = T(target.nameKey),
		subtitle = if open then `{T("worldmap.card.portalTo")} · {levelsOf(target)}` else T("worldmap.soon"),
		accent = if open then ZONE_COLORS[target.zone] else Theme.Paper.Rule,
		grey = not open,
		sections = { { lines = lines } },
		actions = actions,
	}
end

-- Owner 2026-12-17: an important city building: its name, who works inside (a click opens their card), the
-- distance, "Idź do" (to its door).
function Cards.building(ctx: Context, id: string): Spec?
	local landmark = CityLandmarks.get(id)
	if not landmark then
		return nil
	end
	local color = Theme.readable(UiPalette.map.catBuilding, "paper", 3)
	local rows: { DetailCard.Row } = {}
	for _, npcId in landmark.npcs do
		local def = Npcs.get(npcId)
		if def and not NpcMarkState.isHidden(npcId) then
			table.insert(rows, {
				text = T(def.nameKey),
				sub = T(`npc.{def.id}.role`),
				icon = def.icon,
				art = UiArt.serviceOfNpc(def),
				onClick = function()
					ctx.open("npc", npcId)
				end,
			})
		end
	end
	local sections: { Section } = {
		{ lines = { whereLine(ctx, CityLandmarks.MAP, landmark.x, landmark.z) } },
		if #rows > 0
			then { title = T("worldmap.building.inside"), rows = rows }
			else { lines = { { text = T("worldmap.building.empty"), color = Theme.Paper.TextMuted } } },
	}
	local target: Target = {
		map = CityLandmarks.MAP,
		x = landmark.doorX,
		z = landmark.doorZ,
		kind = "building",
		id = landmark.id,
		labelKey = landmark.nameKey,
	}
	return {
		icon = MapMarkers.byId.building.glyph,
		art = landmark.art,
		iconColor = color,
		title = T(landmark.nameKey),
		subtitle = `{T("worldmap.cat.building")} · {mapName(CityLandmarks.MAP)}`,
		accent = color,
		sections = sections,
		actions = moveActions(ctx, target, { centreAction(ctx, CityLandmarks.MAP, landmark.x, landmark.z) }),
	}
end

-- Map thread (audit R01 teleporty P7): an outpost with a wagon: its name, whether its wagon runs for the character or
-- which wagoner's quest opens it, the distance or route, "Idź do" (to its wagoner).
function Cards.outpost(ctx: Context, outpostId: string): Spec?
	local outpost = Outposts.byId[outpostId]
	if not outpost then
		return nil
	end
	local open = Wagon.unlocked(outpost, State.Get({ "character", "quests" }))
	local color = Theme.readable(UiPalette.map.catTravel, "paper", 3)
	local lines: { DetailCard.Line } = {
		if open
			then { text = T("wagon.map.open"), color = Theme.Paper.Success, bold = true }
			else {
				text = T("wagon.quest", { quest = T(`quest.{outpost.quest}.title`) }),
				color = Theme.Paper.Warning,
				bold = true,
			},
		whereLine(ctx, outpost.map, outpost.spot.x, outpost.spot.z),
	}
	local target: Target = {
		map = outpost.map,
		x = outpost.spot.x,
		z = outpost.spot.z,
		npc = outpost.npc,
		kind = "outpost",
		id = outpost.id,
		labelKey = outpost.nameKey,
	}
	return {
		icon = MapMarkers.byId.outpost.glyph,
		art = MapSymbol.art("outpost"),
		iconColor = color,
		title = T(outpost.nameKey),
		subtitle = `{T("worldmap.cat.outpost")} · {mapName(outpost.map)}`,
		accent = if open then color else Theme.Paper.Rule,
		sections = { { lines = lines } },
		actions = moveActions(ctx, target, { centreAction(ctx, outpost.map, outpost.spot.x, outpost.spot.z) }),
	}
end

-- S3 (audit R01 mapa-okno P9): a pass of the open world: where it leads, its level (a warning while the character is
-- under it), "Centre" on the higher region's side.
local function passOf(id: string): WorldMapView.Pass?
	for _, pass in WorldMapView.passes() do
		if pass.id == id then
			return pass
		end
	end
	return nil
end

function Cards.pass(ctx: Context, passId: string): Spec?
	local pass = passOf(passId)
	local to = pass and Maps.get(pass.to)
	if not pass or not to then
		return nil
	end
	local locked = WorldMapView.locked(pass, ctx.level)
	local color = Theme.readable(UiPalette.map.catCave, "paper", 3)
	local lines: { DetailCard.Line } = {
		{ text = T("worldmap.pass.leads", { from = mapName(pass.from), to = mapName(pass.to) }) },
		if locked
			then { text = T("worldmap.pass.low", { level = pass.level }), color = Theme.Paper.Warning, bold = true }
			else {
				text = T("worldmap.card.levels", { min = to.minLevel, max = to.maxLevel }),
				color = bandColor({ to.minLevel, to.maxLevel }, ctx.level),
				bold = true,
			},
	}
	local x, z = pass.x - to.offset.x, pass.z - to.offset.z
	return {
		icon = MapMarkers.byId.pass.glyph,
		art = MapSymbol.art("pass"),
		iconColor = color,
		title = T(`worldmap.pass.{pass.id}`),
		subtitle = `{T("worldmap.cat.pass")} · {T("worldmap.pass.from", { level = pass.level })}`,
		accent = if locked then Theme.Paper.Warning else color,
		sections = { { lines = lines } },
		actions = { centreAction(ctx, to.id, x, z) },
	}
end

function Cards.area(ctx: Context, mapId: string, areaId: string): Spec?
	local data = Areas.byMap[mapId]
	local area: Areas.Area? = nil
	for _, candidate in (if data then data.areas else {}) :: { Areas.Area } do
		if candidate.id == areaId then
			area = candidate
		end
	end
	if not area then
		return nil
	end
	local found = area :: Areas.Area
	local rows: { DetailCard.Row } = {}
	for _, kind in found.kinds do
		table.insert(rows, kindRow(ctx, kind, found.lv, "normal", `area:{mapId}:{found.id}`))
	end
	local groups = 0
	for _, spawner in (Spawns.byMap[mapId] or {}) :: { Spawns.Spawner } do
		if spawner.areaId == found.id then
			groups += 1
		end
	end
	local lines: { DetailCard.Line } = {
		{ text = T("worldmap.groups", { n = groups }), color = Theme.Paper.TextMuted },
	}
	-- S33: the hunting ground profile and its multipliers. Owner 2026-11-10 ("zbyt szczegółowe opisy"): one line,
	-- "⚡ Szybki exp · EXP ×1 · przedmioty ×0,6 · złoto ×0,7", and no sentence under it (the area picker keeps the
	-- profile's description behind its (i)).
	local profile = AreaProfiles.get(found.profile)
	if profile then
		local peek = Fusion.peek :: any
		table.insert(lines, 1, {
			text = `<b>{T(profile.nameKey)}</b> · {AreaProfileText.mults(peek, profile)}`,
			art = UiArt.profile(profile.id),
			color = AreaProfileText.color(profile),
		})
	end
	if found.party then
		table.insert(lines, 1, {
			text = T("worldmap.place.party", { min = found.party.min, max = found.party.max }),
			art = UiArt.mark("skull"),
			color = Theme.Paper.Danger,
			bold = true,
		})
	end
	if AreaAdvice.isRecommended(found, ctx.level) then
		table.insert(lines, 1, { text = T("worldmap.card.forYou"), color = Theme.Paper.Heading, bold = true })
	end
	-- S99: the hunting ground of the active hunting contract; S134k: every active contract here, one line each (the
	-- kind and the progress; "Guide" below leads to the ground)
	local here: { Contracts.Taken } = {}
	for _, taken in Contracts.activeList(Contracts.stateOf(State.Get({ "character", "quests" }))) do
		if taken.contract.area == found.id then
			table.insert(here, taken)
		end
	end
	for i = #here, 1, -1 do
		local taken = here[i]
		local objective = taken.contract.objectives[1]
		table.insert(lines, 1, {
			text = T("worldmap.card.contractHere", {
				monster = QuestText.contractMonster(T, taken.contract),
				have = math.min(taken.entry.progress[1] or 0, objective.n),
				n = objective.n,
			}),
			color = if Contracts.isTakenComplete(taken) then Theme.Paper.Success else Theme.Paper.Heading,
			bold = true,
		})
	end
	local x, z = AreaAdvice.centre(found)
	table.insert(lines, whereLine(ctx, mapId, x, z))
	local color = bandColor(found.lv, ctx.level)
	local target: Target = { map = mapId, x = x, z = z, kind = "area", id = found.id, labelKey = found.nameKey }
	return {
		icon = MapMarkers.byId.exp.glyph,
		iconColor = color,
		-- S119: the hunting ground profile's tile, else the area silhouette.
		art = if found.profile then UiArt.profile(found.profile) else UiArt.mapIcon("area"),
		title = T(found.nameKey),
		subtitle = T("worldmap.card.levels", { min = found.lv[1], max = found.lv[2] }),
		subtitleColor = color,
		accent = color,
		sections = { { title = T("worldmap.card.monsters"), rows = rows }, { lines = lines } },
		actions = moveActions(ctx, target, { centreAction(ctx, mapId, x, z) }),
	}
end

-- "often / rarely / very rarely" instead of percentages (DESIGN shows no drop chances).
function Cards.node(ctx: Context, mapId: string, kindId: string, x: number, z: number): Spec?
	local kind = GatherNodes.get(kindId)
	if not kind then
		return nil
	end
	local lines: { DetailCard.Line } = {
		{ text = T(`gather.category.{kind.category}`), color = Theme.Paper.Heading, bold = true },
		{ text = T("worldmap.card.nodeLevel", { level = kind.level }), color = Theme.Paper.TextMuted },
	}
	if kind.tool then
		local owned = false
		for _, item in State.Get({ "character", "inventory" }) or {} do
			if type(item) == "table" and item.id == kind.tool then
				owned = true
			end
		end
		table.insert(lines, {
			text = T("worldmap.card.tool", { tool = ItemText.name(kind.tool) }),
			color = if owned then Theme.Paper.Success else Theme.Paper.Warning,
		})
	end
	table.insert(lines, whereLine(ctx, mapId, x, z))
	local loot: { DetailCard.Line } = {}
	if kind.spot then
		local spot = Fish.get(kind.spot)
		local total = 0
		for _, fish in (if spot then spot.fish else {}) :: { Fish.FishEntry } do
			total += fish.weight
		end
		for _, fish in (if spot then spot.fish else {}) :: { Fish.FishEntry } do
			table.insert(loot, {
				text = `• {ItemText.name(fish.id)} — {rarityWord(fish.weight / math.max(1, total))}`,
				color = ItemText.rarityName(fish.rarity, "paper"),
			})
		end
	else
		for _, entry in kind.loot do
			if Items.get(entry.id) then
				table.insert(loot, { text = `• {ItemText.name(entry.id)} — {rarityWord(entry.chance)}` })
			end
		end
	end
	local target: Target = { map = mapId, x = x, z = z, kind = "node", id = kindId, labelKey = kind.nameKey }
	return {
		icon = if kind.category == "fishing" then "≈" elseif kind.category == "herb" then "♧" else "⌒",
		iconColor = Theme.readable(kind.look.color, "paper", 3),
		art = UiArt.mapIcon(
			if kind.category == "fishing" then "fishing" elseif kind.category == "herb" then "herb" else "vein"
		), -- S119
		title = T(kind.nameKey),
		subtitle = mapName(mapId),
		accent = Theme.readable(kind.look.color, "paper", 3),
		sections = { { lines = lines }, { title = T("worldmap.card.gives"), lines = loot } },
		actions = moveActions(ctx, target, { centreAction(ctx, mapId, x, z) }),
	}
end

function Cards.party(ctx: Context, userId: number): Spec?
	local party = State.Get({ "party" })
	if type(party) ~= "table" then
		return nil
	end
	for _, member in party.members do
		if member.id == userId then
			local map = Maps.get(member.map or "")
			local class = Classes.get(member.class)
			local lines: { DetailCard.Line } = {
				{
					text = T("worldmap.card.member", {
						class = if class then T(class.nameKey) else member.class,
						level = member.level,
					}),
					color = if class then Theme.readable(class.color, "paper") else Theme.Paper.Text,
					bold = true,
				},
				{
					text = T("worldmap.card.memberHp", {
						hp = Format.number(member.hp),
						maxHp = Format.number(member.maxHp),
						mana = Format.number(member.mana or 0),
						maxMana = Format.number(member.maxMana or 0),
					}),
					color = Theme.Paper.Text,
				},
			}
			if map then
				table.insert(lines, whereLine(ctx, map.id, member.x - map.offset.x, member.z - map.offset.z))
			end
			local actions: { Action } = {}
			if map then
				table.insert(actions, {
					text = T("nav.goTo"),
					primary = true,
					onClick = function()
						ctx.walk({
							map = map.id,
							x = member.x - map.offset.x,
							z = member.z - map.offset.z,
							kind = "party",
							id = tostring(userId),
							label = member.name,
							follow = userId,
						})
					end,
				})
			end
			table.insert(actions, {
				text = T("worldmap.action.profile"),
				onClick = function()
					ctx.openProfile(userId)
				end,
			})
			return {
				icon = if class then class.icon else "●",
				iconColor = Theme.Paper.Link,
				art = if class then UiArt.classEmblem(class.id) else UiArt.mapIcon("party"), -- S119
				title = member.name,
				subtitle = if map then mapName(map.id) else "",
				accent = Theme.Paper.Link,
				sections = { { lines = lines } },
				actions = actions,
			}
		end
	end
	return nil
end

-- Automatic name of an own mark: the nearest NPC within 60 studs, else the monster area, else the map.
function Cards.markName(mark: Types.MapMark): string
	local best, bestDistance = nil :: Npcs.NpcDef?, 60
	for _, npc in Npcs.list do
		if npc.map == mark.map and not npc.decoration and not NpcMarkState.isHidden(npc.id) then
			local d = math.sqrt((npc.position.x - mark.x) ^ 2 + (npc.position.z - mark.z) ^ 2)
			if d < bestDistance then
				best, bestDistance = npc, d
			end
		end
	end
	if best then
		return T("worldmap.mark.near", { name = T(best.nameKey) })
	end
	local area = Areas.areaAt(mark.map, mark.x, mark.z)
	if area then
		return T(area.nameKey)
	end
	return mapName(mark.map)
end

function Cards.mark(ctx: Context, index: number): Spec?
	local marks = State.Get({ "character", "mapMarks" })
	local mark = if type(marks) == "table" then marks[index] else nil
	if type(mark) ~= "table" then
		return nil
	end
	local icon = MapMarks.get(mark.icon)
	local name = Cards.markName(mark)
	local target: Target = { map = mark.map, x = mark.x, z = mark.z, kind = "mark", id = tostring(index), label = name }
	return {
		icon = if icon then icon.glyph else "▲",
		iconColor = if icon then Theme.readable(icon.color, "paper", 3) else Theme.Paper.Heading,
		art = if icon then UiArt.mark(icon.id) else nil, -- S119
		title = name,
		subtitle = `{if icon then T(icon.nameKey) else ""} · {mapName(mark.map)}`,
		accent = if icon then Theme.readable(icon.color, "paper", 3) else nil,
		sections = { { lines = { whereLine(ctx, mark.map, mark.x, mark.z) } } },
		actions = moveActions(ctx, target, {
			{
				text = T("worldmap.action.remove"),
				danger = true,
				onClick = function()
					ctx.removeMark(index)
				end,
			},
		}),
	}
end

-- Card spec for a kind, or nil when the thing does not exist (any more).
function Cards.build(ctx: Context, kind: string, id: string, extra: any?): Spec?
	if kind == "npc" then
		return Cards.npc(ctx, id)
	elseif kind == "portal" then
		return Cards.portal(ctx, id)
	elseif kind == "outpost" then
		return Cards.outpost(ctx, id)
	elseif kind == "building" then
		return Cards.building(ctx, id) -- owner 2026-12-17
	elseif kind == "pass" then
		return Cards.pass(ctx, id) -- S3
	elseif kind == "area" then
		local options = type(extra) == "table" and extra or {}
		return Cards.area(ctx, options.map or "", id)
	elseif kind == "monster" then
		return CreatureCards.monster(ctx, id, extra)
	elseif kind == "cave" then
		return CreatureCards.cave(ctx, id)
	elseif kind == "dungeon" then
		return CreatureCards.dungeon(ctx, id)
	elseif kind == "lair" then
		return CreatureCards.lair(ctx, id) -- S134i
	elseif kind == "worldboss" then
		return CreatureCards.worldBoss(ctx) -- S149b
	elseif kind == "boss" then
		local boss = Bosses.get(id)
		return if boss then CreatureCards.dungeon(ctx, boss.region) else nil
	elseif kind == "node" then
		local options = type(extra) == "table" and extra or {}
		return Cards.node(ctx, options.map or "", id, options.x or 0, options.z or 0)
	elseif kind == "party" then
		return Cards.party(ctx, tonumber(id) or 0)
	elseif kind == "mark" then
		return Cards.mark(ctx, tonumber(id) or 0)
	end
	return nil
end

-- One line under the cursor (PC hover): name and the most useful fact.
function Cards.hint(kind: string, id: string, level: number, extra: any?): (string, string?)
	if kind == "npc" then
		local def = Npcs.get(id)
		return if def then T(def.nameKey) else id, if def then T(`npc.{def.id}.role`) else nil
	elseif kind == "portal" then
		local portal = Portals.get(id)
		local target = portal and Maps.get(portal.target)
		if target then
			return T(target.nameKey), if isOpen(target.id) then levelsOf(target) else T("worldmap.soon")
		end
	elseif kind == "outpost" then
		local outpost = Outposts.byId[id]
		if outpost then
			local open = Wagon.unlocked(outpost, State.Get({ "character", "quests" }))
			return T(outpost.nameKey), T(if open then "wagon.map.open" else "wagon.row.closed")
		end
	elseif kind == "pass" then
		local pass = passOf(id)
		if pass then
			return T(`worldmap.pass.{pass.id}`),
				T(if WorldMapView.locked(pass, level) then "worldmap.pass.locked" else "worldmap.pass.from", {
					level = pass.level,
				})
		end
	elseif kind == "building" then
		local landmark = CityLandmarks.get(id) -- owner 2026-12-17
		if landmark then
			return T(landmark.nameKey), T("worldmap.cat.building")
		end
	elseif kind == "cave" then
		local cave = Areas.caves.get(id)
		if cave then
			return T(cave.nameKey), `{cave.levels[1]}–{cave.levels[2]} · {T("zone.red")}`
		end
	elseif kind == "lair" then
		-- S134i: name, levels and the Elite II (never whether it lives)
		local lair = Areas.lairById(id)
		local def = lair and Monsters.get(lair.elite2)
		if lair then
			return T(lair.nameKey),
				`{lair.lv[1]}–{lair.lv[2]} · {if def then T(def.nameKeys.elite2) else lair.elite2}`
		end
	elseif kind == "worldboss" then
		-- S149b: the boss and its barrow, the next start in the player's own time or the fight's HP
		local card = WorldBoss.cardOf(State.Get({ "worldBoss" }), { level = level, now = Clock.now() })
		local stateText = if card.state == "fights"
			then T("worldboss.map.hp", { pct = math.floor((card.hp or 1) * 100 + 0.5) })
			elseif card.state == "wakes" then T("worldboss.map.soon", {
				time = Time.format(Time.remaining(card.at or 0, Clock.now())),
			})
			elseif card.state == "sleeps" then T(
				"worldboss.map.next",
				{ time = ClockText.withDay(card.at or 0, Clock.now(), T) }
			)
			else T(if card.state == "slain" then "worldboss.card.slain" else "worldboss.card.left")
		return T(card.nameKey), `{T(card.placeKey)} · {stateText}`
	elseif kind == "dungeon" then
		local boss = Bosses.forRegion(id)
		if boss then
			return T(boss.nameKey), T("worldmap.card.required", { level = BossScaling.requiredLevel(boss.level) })
		end
	elseif kind == "node" then
		local node = GatherNodes.get(id)
		if node then
			return T(node.nameKey), T(`gather.category.{node.category}`)
		end
	elseif kind == "area" then
		local options = type(extra) == "table" and extra or {}
		local data = Areas.byMap[options.map or ""]
		for _, area in (if data then data.areas else {}) :: { Areas.Area } do
			if area.id == id then
				local names = {}
				for _, k in area.kinds do
					local def = Monsters.get(k)
					table.insert(names, if def then T(def.nameKeys.normal) else k)
				end
				local party = area.party
				local title = `{T(area.nameKey)} · {area.lv[1]}–{area.lv[2]}`
				if party then
					title ..= ` · {T("worldmap.place.party", { min = party.min, max = party.max })}`
				end
				return title, table.concat(names, ", ")
			end
		end
	end
	local _ = level
	return id, nil
end

return Cards
