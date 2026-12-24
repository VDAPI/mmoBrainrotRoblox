--!strict
-- Monster, cave and dungeon cards of the world map (S25): a monster in three variants with a 3D preview, its
-- levels, HP and attack in the middle of the range, element, where it lives and interesting loot (no
-- percentages) and the best rarity the variant can drop (S30; S134h: an Elite II its own kinds of items); a
-- cave with its kinds, elites, its two Elite IIs (each with its loot; the player's own timer, 3D) and rooms; a boss
-- dungeon with the boss in 3D, the required level, today's runs ("Dziś: 1/3") with the time to the UTC reset, the
-- current personal Legendary / Mythic chances (growing with the pity counters), the party rule and the boss's named
-- mythic items (item tooltips). S134i: an Elite II hideout (its Elite II with its loot and abilities, guards, nodes).
-- S149b: the world boss (its barrow, its state now, who it is for, the blows to know, the loot without percentages).
-- 2026-10-21 (owner: too many descriptions): the world boss's hours and the dungeon's party rule are one short line
-- each, the full sentence behind the card's "i" (DetailCard `info`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local AreaSpawns = require(ReplicatedStorage.Shared.Logic.AreaSpawns)
local CaveRooms = require(ReplicatedStorage.Shared.Logic.CaveRooms)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local Config = require(ReplicatedStorage.Shared.Config)
local DetailCard = require(script.Parent.DetailCard)
local FinderNav = require(script.Parent.Parent.Parent.FinderNav)
local PartyFinder = require(ReplicatedStorage.Shared.Logic.PartyFinder)
local Elements = require(ReplicatedStorage.Shared.Data.Elements)
local Families = require(ReplicatedStorage.Shared.Data.Families)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local GroupLuck = require(script.Parent.Parent.Parent.GroupLuck)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LevelLock = require(ReplicatedStorage.Shared.Logic.LevelLock)
local Loot = require(ReplicatedStorage.Shared.Logic.Loot)
local LootTables = require(ReplicatedStorage.Shared.Data.LootTables)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local MonsterStats = require(ReplicatedStorage.Shared.Logic.MonsterStats)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local CardKit = require(script.Parent.CardKit)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

type Spec = DetailCard.Spec
type Section = DetailCard.Section
type Action = DetailCard.Action
type Context = CardKit.Context

local CreatureCards = {}

local T = CardKit.T
local mapName, bandColor, whereLine, moveActions =
	CardKit.mapName, CardKit.bandColor, CardKit.whereLine, CardKit.moveActions
local kindRow, rarityWord = CardKit.kindRow, CardKit.rarityWord
local LAIR_COLOR = Theme.readable(UiPalette.map.lair, "paper", 3) -- S134i: the hideout's skull (WorldMap/Canvas)
local WORLD_BOSS_COLOR = Theme.readable(UiPalette.map.worldBoss, "paper", 3) -- S149b: the boss's crown

-- S134h: "Loot: Helmet, Gloves" of an Elite II kind (its own slot groups, Data/LootTables.ELITE2_SLOTS); nil for a kind
-- outside the table (the Elite IIs of events drop every group).
local function elite2Loot(kind: string): string?
	if not LootTables.ELITE2_SLOTS[kind] then
		return nil
	end
	local names: { string } = {}
	for _, group in LootTables.elite2Groups(kind) do
		table.insert(names, T(LootTables.slotKey(group)))
	end
	return T("worldmap.elite2Loot", { slots = table.concat(names, ", ") })
end

local function homes(kind: string): { string }
	local out = {}
	for _, mapId in { "meadows", "duskwood", "ashen", "frostpeak", "coast" } do
		for _, area in AreaAdvice.sorted(mapId) do
			if table.find(area.kinds, kind) then
				table.insert(out, `{T(area.nameKey)} ({mapName(mapId)}) {area.lv[1]}–{area.lv[2]}`)
			end
		end
	end
	for _, cave in Areas.caves.list do
		local where: { string } = {}
		if table.find(cave.normal, kind) then
			table.insert(where, T("variant.normal"))
		end
		if table.find(cave.elites, kind) then
			table.insert(where, T("variant.elite"))
		end
		if table.find(cave.elite2, kind) then
			table.insert(where, T("variant.elite2"))
		end
		if #where > 0 then
			table.insert(out, `{T(cave.nameKey)} ({table.concat(where, ", ")})`)
		end
	end
	-- S134i: the Elite II hideouts (the Elite II in the middle, the guards around)
	for _, mapId in { "meadows", "duskwood", "ashen", "frostpeak", "coast" } do
		local data = Areas.byMap[mapId]
		for _, lair in (if data then data.lairs or {} else {}) :: { Areas.Lair } do
			local where: { string } = {}
			if table.find(lair.guards, kind) then
				table.insert(where, T("variant.normal"))
			end
			if lair.elite2 == kind then
				table.insert(where, T("variant.elite2"))
			end
			if #where > 0 then
				table.insert(
					out,
					`{T(
						"worldmap.lairWhere",
						{ name = T(lair.nameKey), map = mapName(mapId), min = lair.lv[1], max = lair.lv[2] }
					)} ({table.concat(where, ", ")})`
				)
			end
		end
	end
	return out
end

-- S119: a boss card shows the boss portrait (loaded when the card is built) when the owner made one, else the boss
-- silhouette of the map atlas.
local function bossArt(bossId: string): string
	local key = UiArt.boss(bossId)
	if UiArt.single(key) then
		UiArtState.ensureKey(key)
		return key
	end
	return UiArt.mapIcon("boss")
end

-- Audit 2026-12-15 (party finder P1): "Find a party" opens the board with this target.
local function finderAction(kind: string, id: string): Action
	return {
		text = T("finder.lookFor"),
		onClick = function()
			FinderNav.open(kind, id)
		end,
	}
end

function CreatureCards.monster(ctx: Context, kind: string, extra: any?): Spec?
	local def = Monsters.get(kind)
	if not def then
		return nil
	end
	local options = type(extra) == "table" and extra or {}
	local variant: string = options.variant or "normal"
	if not def.elites then
		variant = "normal"
	end
	local lv: { number } = options.lv or { def.levels.min, def.levels.max }
	local mid = math.floor((lv[1] + lv[2]) / 2 + 0.5)
	local stats = MonsterStats.compute(def :: any, mid, variant :: any)
	local color = bandColor({ lv[1], lv[2] }, ctx.level)
	local sections: { Section } = {}
	if def.elites then
		table.insert(sections, {
			choice = {
				options = {
					{ id = "normal", text = T("variant.normal") },
					{ id = "elite", text = T("variant.elite") },
					{ id = "elite2", text = T("variant.elite2") },
				},
				selected = variant,
				onSelect = function(id: string)
					local copy = table.clone(options)
					copy.variant = id
					ctx.open("monster", kind, copy)
				end,
			},
		})
	end
	local statLines: { DetailCard.Line } = {
		{
			text = T("worldmap.card.monsterStats", {
				level = stats.level,
				hp = Format.number(stats.maxHp),
				atk = Format.number(math.floor(stats.attack + 0.5)),
			}),
			color = Theme.Paper.Text,
			bold = true,
		},
		{
			text = T(if def.attack == "ranged" then "worldmap.card.ranged" else "worldmap.card.melee"),
			color = Theme.Paper.TextMuted,
		},
		-- S66: the family (S67 lines "Strong against ...") and the defence trait.
		{
			text = T("worldmap.card.family", { family = T("family." .. def.family) }),
			color = Theme.Paper.TextMuted,
		},
	}
	local trait = if def.defence then Families.defence(def.family, def.defence) else nil
	if def.defence and trait then
		local mul = if def.defence == "warded" then trait.mresMul or 1 else trait.defMul or 1
		table.insert(statLines, {
			text = T(
				"monsterDefence." .. def.defence .. ".line",
				{ pct = math.floor((mul - 1) * 100 + 0.5), dodge = trait.dodge or 0 }
			),
			color = Theme.Paper.Text,
		})
	end
	if def.element then
		table.insert(statLines, {
			text = T("worldmap.card.element", { element = T(Elements.nameKey(def.element)) }),
			color = if Elements.COLORS[def.element]
				then Theme.readable(Elements.COLORS[def.element], "paper")
				else Theme.Paper.Text,
			art = UiArt.element(def.element), -- S119
		})
	end
	if def.passive then
		table.insert(statLines, { text = T("worldmap.card.passive"), color = Theme.Paper.Success })
	end
	table.insert(sections, { lines = statLines })
	local where: { DetailCard.Line } = {}
	for _, line in homes(kind) do
		table.insert(where, { text = `• {line}` })
	end
	if #where > 0 then
		table.insert(sections, { title = T("worldmap.card.where"), lines = where })
	end
	-- Interesting loot: the best rarity of the variant (S30 source cap), materials of its table (and the
	-- variant's).
	local cap = Rarities.get(Rarities.cap[variant] or Rarities.UNIQUE)
	local loot: { DetailCard.Line } = {
		{
			text = T("worldmap.card.rarityCap", { rarity = T(cap.nameKey) }),
			color = ItemText.rarityName(cap.id, "paper"),
			bold = true,
		},
	}
	-- S134h: an Elite II drops only its own kinds of items
	local own = if variant == "elite2" then elite2Loot(kind) else nil
	if own then
		table.insert(loot, { text = own, color = Theme.Paper.Heading })
	end
	local tableDef = LootTables.get(def.lootTable)
	if tableDef then
		local drops = table.clone(tableDef.materials)
		for _, drop in (tableDef.variantMaterials[variant] or {}) :: { LootTables.MaterialDrop } do
			table.insert(drops, drop)
		end
		local seen: { [string]: boolean } = {}
		for _, drop in drops do
			if not seen[drop.id] and Items.get(drop.id) then
				seen[drop.id] = true
				table.insert(loot, {
					text = `• {ItemText.name(drop.id)} · {rarityWord(drop.chance)}`,
				})
			end
		end
	end
	if #loot > 0 then
		table.insert(sections, { title = T("worldmap.card.loot"), lines = loot })
	end
	-- Guide to where we came from (an area or a cave), else to its home.
	local actions: { Action } = {}
	local from: string? = options.from
	local mapId, x, z
	if from then
		local kindOf, a, b = string.match(from, "^(%a+):([%w_]+):?([%w_]*)$")
		if kindOf == "area" and a and b then
			local data = Areas.byMap[a]
			for _, area in (if data then data.areas else {}) :: { Areas.Area } do
				if area.id == b then
					mapId = a
					x, z = AreaAdvice.centre(area)
				end
			end
		elseif kindOf == "cave" and a then
			local entrance = Areas.entranceOf(a)
			local cave = Areas.caves.get(a)
			if entrance and cave then
				mapId, x, z = cave.region, entrance.x, entrance.z
			end
		elseif kindOf == "lair" and a then -- S134i
			local lair, home = Areas.lairById(a)
			if lair and home then
				mapId, x, z = home, lair.x, lair.z
			end
		end
	end
	if not mapId then
		local area, home = AreaAdvice.forKind(kind, ctx.level)
		if area and home then
			mapId = home
			x, z = AreaAdvice.centre(area)
		end
	end
	if mapId and x and z then
		actions = moveActions(ctx, {
			map = mapId,
			x = x,
			z = z,
			kind = "monster",
			id = kind,
			labelKey = def.nameKeys.normal,
		})
	end
	return {
		-- elites audit 2026-12-15 (one mark everywhere): ★ Elite (gold), ★★ Elite II (purple); 👑 is only a boss's
		icon = Nameplate.badge(variant) or "◆",
		iconColor = if variant == "normal"
			then color
			else Theme.readable(
				if variant == "elite2" then UiPalette.plate.elite2 else UiPalette.plate.elite,
				"paper"
			),
		-- S119; 2026-12-24: an Elite II shows the Elite's head in its own purple (`iconColor`)
		art = UiArt.mapIcon(if variant == "normal" then "monster" else "elite"),
		title = T((def.nameKeys :: any)[variant] or def.nameKeys.normal),
		subtitle = T("worldmap.card.levels", { min = lv[1], max = lv[2] }),
		subtitleColor = color,
		accent = color,
		back = ctx.back,
		preview = { kind = "monster", id = kind, variant = variant, glyph = "◆" },
		sections = sections,
		actions = actions,
	}
end

function CreatureCards.cave(ctx: Context, caveId: string): Spec?
	local cave = Areas.caves.get(caveId)
	local map = Maps.get(caveId)
	if not cave or not map then
		return nil
	end
	local from = `cave:{caveId}`
	local normal: { DetailCard.Row } = {}
	for _, kind in cave.normal do
		table.insert(normal, kindRow(ctx, kind, cave.levels, "normal", from))
	end
	local elites: { DetailCard.Row } = {}
	for _, kind in cave.elites do
		table.insert(elites, kindRow(ctx, kind, cave.levels, "elite", from))
	end
	local elite2: { DetailCard.Row } = {}
	-- S134h: two Elite IIs, each with its own loot; audit 2026-12-15 (P1): and its fixed room (★★, never whether it
	-- lives): A (the first kind) in the deepest room, B in the room farthest from it (Logic/AreaSpawns.elite2Rooms).
	local roomOf: { string } = {}
	local a, b = AreaSpawns.elite2Rooms(cave)
	for _, room in CaveRooms.list(cave) do
		if room.x == a.x and room.z == a.z then
			roomOf[1] = T(room.nameKey)
		elseif b and room.x == b.x and room.z == b.z then
			roomOf[2] = T(room.nameKey)
		end
	end
	for i, kind in cave.elite2 do
		local row = kindRow(ctx, kind, cave.levels, "elite2", from)
		local loot = elite2Loot(kind)
		row.sub = if roomOf[i] and loot then T("worldmap.elite2Room", { room = roomOf[i], loot = loot }) else loot
		table.insert(elite2, row)
	end
	local info: { DetailCard.Line } = {}
	local now = workspace:GetServerTimeNow()
	for _, timer in State.Get({ "character", "e2timers" }) or {} do
		if timer.map == cave.id and timer.job == game.JobId then
			local state = if now < timer.from
				then T("e2timer.window", {
					min = math.ceil((timer.from - now) / 60),
					max = math.ceil((timer.to - now) / 60),
				})
				else T("e2timer.any")
			table.insert(info, {
				text = state,
				color = Theme.readable(UiPalette.map.elite2, "paper"),
				art = UiArt.hudIcon("st_wait"),
			})
		end
	end
	local entrance = Areas.entranceOf(caveId)
	local sections: { Section } = {
		{ title = T("worldmap.card.monsters"), rows = normal },
		{ title = T("worldmap.elites"), rows = elites },
		{ title = T("worldmap.elite2"), rows = elite2, lines = info },
	}
	local actions: { Action } = {}
	if entrance then
		table.insert(sections, 1, { lines = { whereLine(ctx, cave.region, entrance.x, entrance.z) } })
		actions = moveActions(ctx, {
			map = cave.region,
			x = entrance.x,
			z = entrance.z,
			kind = "cave",
			id = cave.id,
			labelKey = cave.nameKey,
		})
	end
	if ctx.here ~= cave.id then
		table.insert(actions, {
			text = T("worldmap.action.showMap"),
			onClick = function()
				ctx.showMap(cave.id)
			end,
		})
	end
	local color = bandColor(cave.levels, ctx.level)
	return {
		icon = "∩",
		iconColor = Theme.Paper.Danger,
		art = UiArt.mapIcon("cave"), -- S119
		title = T(cave.nameKey),
		subtitle = `{T("worldmap.card.levels", { min = cave.levels[1], max = cave.levels[2] })} · {T("zone.red")}`,
		subtitleColor = color,
		accent = Theme.Paper.Danger,
		back = ctx.back,
		preview = if cave.elite2[1]
			then { kind = "monster", id = cave.elite2[1], variant = "elite2", glyph = "★★" }
			else nil,
		sections = sections,
		actions = actions,
	}
end

-- S134i: an Elite II hideout of a region map (Data/Areas lairs): its levels, the Elite II in the middle (name, level,
-- abilities, "Loot: ..."), the guards, the gathering nodes, the way there. Only data: never whether the Elite II lives
-- (its return is quiet; the player's own timer stays on the HUD).
function CreatureCards.lair(ctx: Context, lairId: string): Spec?
	local lair, mapId = Areas.lairById(lairId)
	if not lair or not mapId then
		return nil
	end
	local from = `lair:{lair.id}`
	local def = Monsters.get(lair.elite2)
	local boss = kindRow(ctx, lair.elite2, lair.lv, "elite2", from)
	boss.sub = elite2Loot(lair.elite2)
	local abilities: { string } = {}
	if def and def.ability then
		table.insert(abilities, T(`ability.{def.ability}.name`))
	end
	for _, ability in { "crush", "pounce" } do
		table.insert(abilities, T(`ability.{ability}.name`))
	end
	local guards: { DetailCard.Row } = {}
	for _, kind in lair.guards do
		table.insert(guards, kindRow(ctx, kind, lair.lv, "normal", from))
	end
	local nodes: { DetailCard.Line } = {}
	for _, kind in lair.nodes do
		local node = GatherNodes.get(kind)
		if node then
			table.insert(nodes, { text = `• {T(node.nameKey)}` })
		end
	end
	local sections: { Section } = {
		{ lines = { whereLine(ctx, mapId, lair.x, lair.z) } },
		{
			title = T("worldmap.lairElite2"),
			rows = { boss },
			lines = {
				{
					text = T("worldmap.lairAbilities", { list = table.concat(abilities, ", ") }),
					color = Theme.Paper.Text,
				},
				{ text = T("worldmap.lairQuiet"), color = Theme.Paper.TextMuted },
			},
		},
		{ title = T("worldmap.lairGuards"), rows = guards },
	}
	if #nodes > 0 then
		table.insert(sections, { title = T("worldmap.lairNodes"), lines = nodes })
	end
	local actions = moveActions(ctx, {
		map = mapId,
		x = lair.x,
		z = lair.z,
		kind = "lair",
		id = lair.id,
		labelKey = lair.nameKey,
	})
	if ctx.here ~= mapId then
		table.insert(actions, {
			text = T("worldmap.action.showMap"),
			onClick = function()
				ctx.showMap(mapId)
			end,
		})
	end
	table.insert(actions, finderAction("elite2", `{mapId}:{lair.id}_elite2`))
	local color = bandColor(lair.lv, ctx.level)
	return {
		icon = "❖",
		iconColor = LAIR_COLOR,
		art = UiArt.mapIcon("lair"),
		title = T(lair.nameKey),
		subtitle = `{T("worldmap.lair")} · {T("worldmap.card.levels", { min = lair.lv[1], max = lair.lv[2] })} · {mapName(
			mapId
		)}`,
		subtitleColor = color,
		accent = LAIR_COLOR,
		back = ctx.back,
		preview = { kind = "monster", id = lair.elite2, variant = "elite2", glyph = "★★" },
		sections = sections,
		actions = actions,
	}
end

-- S149b: one line of a card (a typed constructor: luau-lsp rejects mixed literals in a union).
local function ln(text: string, color: Color3, bold: boolean?): DetailCard.Line
	return { text = text, color = color, bold = bold }
end

-- S149b: the world boss (Logic/WorldBoss.cardOf on the state branch `worldBoss`): the barrow and the way there, the
-- state now ("asleep, next at 14:00", "wakes in 7:42", "fighting: HP 63 %", "slain"), how often it wakes, who it is
-- for (10-20 players, the reward level in red when the player is below it), the blows to know (dodges and the shared,
-- brand and channel mechanics) and the loot without percentages (the rarities of the one item, the materials, once per
-- occurrence per account; "already claimed" for this occurrence). Guide leads to the barrow from any map.
-- Audit lochy R01: P4 his own items for the viewer's class with the luck ("Luck 12/30") under the state, the blows
-- folded under their title; P1 "Join the fight" while another server gathers more players (WorldBossJoin).
-- Audit lochy R01 round 2: P7 the five threats besides the blows (icon + three words, the details under the card's
-- "i"); P5 a character under the items' level reads that the seal comes in their place.
function CreatureCards.worldBoss(ctx: Context): Spec?
	local now = Clock.now()
	local pity = State.Get({ "character", "worldBossPity" })
	local card = WorldBoss.cardOf(
		State.Get({ "worldBoss" }),
		{ level = ctx.level, now = now, class = ctx.class, pity = if type(pity) == "number" then pity else 0 }
	)
	local stateLine: DetailCard.Line
	if card.state == "sleeps" then
		stateLine = ln(T("worldboss.card.sleeps", { time = ClockText.hhmm(card.at or now) }), Theme.Paper.Text, true)
	elseif card.state == "wakes" then
		stateLine = ln(
			T("worldboss.card.wakes", { time = Time.format(Time.remaining(card.at or now, now)) }),
			Theme.Paper.Warning,
			true
		)
	elseif card.state == "fights" then
		stateLine = ln(
			T("worldboss.card.fights", {
				pct = math.floor((card.hp or 1) * 100 + 0.5),
				time = Time.format(Time.remaining(card.at or now, now)),
			}),
			Theme.Paper.Danger,
			true
		)
	else
		stateLine = ln(
			T(if card.state == "slain" then "worldboss.card.slain" else "worldboss.card.left"),
			Theme.Paper.TextMuted,
			true
		)
	end
	local who: { DetailCard.Line } = {
		ln(T("worldboss.card.players", { min = card.players[1], max = card.players[2] }), Theme.Paper.Text),
		if card.belowLevel
			then ln(T("worldboss.card.below", { level = card.minLevel }), Theme.Paper.Danger, true)
			else ln(T("worldboss.card.minLevel", { level = card.minLevel }), Theme.Paper.Text),
	}
	local blows: { DetailCard.Line } = {}
	for _, attack in card.attacks do
		table.insert(blows, ln(`• {T(attack.nameKey)}: {T(`worldboss.card.kind.{attack.kind}`)}`, Theme.Paper.Text))
	end
	-- audit lochy R01 P7: the five threats besides the blows, an icon and three words each (details under the "i")
	local threatInfo: { string } = {}
	for _, threat in card.threats do
		table.insert(blows, {
			text = `{T(threat.nameKey)}: {T(threat.shortKey)}`,
			color = Theme.Paper.Text,
			art = threat.art,
		})
		table.insert(threatInfo, `{T(threat.nameKey)}: {T(threat.infoKey)}`)
	end
	local rarityNames: { string } = {}
	for _, rarity in card.rarities do
		table.insert(rarityNames, T(Rarities.get(rarity).nameKey))
	end
	local materialNames: { string } = {}
	for _, id in card.materials do
		local item = Items.get(id)
		table.insert(materialNames, if item and item.nameKey then T(item.nameKey) else id)
	end
	-- P4: his items for this class, the luck and (two of them) the no-duplicate rule
	local named: { DetailCard.ItemRow } = {}
	for i, id in card.named do
		if Items.get(id) then
			local item = ItemRoll.makeStack(id, 1, `mapcard:hrimvald:{i}`)
			table.insert(
				named,
				{ item = item, text = ItemText.name(id), color = ItemText.rarityName(item.rarity, "paper") }
			)
		end
	end
	local namedLines: { DetailCard.Line } = {
		ln(T("worldboss.card.luck", { n = card.luck, max = card.pityAt }), Theme.Paper.Heading, true),
	}
	if #card.named > 1 then
		table.insert(namedLines, ln(T("worldboss.card.noDup"), Theme.Paper.TextMuted))
	end
	-- audit lochy R01 P5: under the items' level the seal comes in their place
	if card.sealed then
		table.insert(namedLines, ln(T("worldboss.card.seal", { level = card.namedLevel }), Theme.Paper.Text))
	end
	local loot: { DetailCard.Line } = {
		ln(T("worldboss.card.item", { rarities = table.concat(rarityNames, ", ") }), Theme.Paper.Text),
		ln(T("worldboss.card.materials", { list = table.concat(materialNames, ", ") }), Theme.Paper.Text),
		if card.claimed
			then ln(T("worldboss.card.claimed"), Theme.Paper.Warning, true)
			else ln(T("worldboss.card.once"), Theme.Paper.TextMuted),
	}
	local top: { DetailCard.Line } = {
		ln(T(card.placeKey), Theme.Paper.Heading, true),
		whereLine(ctx, card.map, card.x, card.z),
		stateLine,
	}
	if card.gather then
		table.insert(top, ln(T("worldboss.card.gather", { n = card.gather }), Theme.Paper.Success, true))
	end
	table.insert(
		top,
		ln(
			T("worldboss.card.every.short", { times = WorldBoss.timesText(), weekend = WorldBoss.timesText(true) }),
			Theme.Paper.TextMuted
		)
	)
	local sections: { Section } = {
		{ lines = top },
		{ lines = who },
	}
	if #named > 0 then
		table.insert(sections, { title = T("worldboss.card.named"), lines = namedLines, items = named })
	end
	table.insert(sections, { title = T("worldboss.card.loot"), lines = loot })
	-- the blows folded under their title (the card's "more")
	table.insert(sections, { title = T("worldboss.card.mechanics"), lines = blows, shop = true })
	local target = {
		map = card.map,
		x = card.x,
		z = card.z,
		kind = "worldboss",
		id = WorldBoss.spot().id,
		labelKey = card.placeKey,
	}
	local actions = moveActions(ctx, target)
	if card.gather then
		-- P1: to the server where more players gather (the server checks everything again); Guide steps back
		actions[1].primary = false
		table.insert(actions, 1, {
			text = T("worldboss.join.button"),
			primary = true,
			onClick = function()
				task.spawn(function()
					local ok, key = Net.Invoke("WorldBossJoin")
					if ok and key then
						-- this server gathers the most: to the barrow
						Toast.push(T(key), "info", 3)
						ctx.guide(target)
					elseif ok then
						Toast.push(T("worldboss.join.going"), "info", 3)
					else
						Toast.push(T(key or "error.internal"), "error")
					end
				end)
			end,
		})
	end
	if ctx.here ~= card.map then
		table.insert(actions, {
			text = T("worldmap.action.showMap"),
			onClick = function()
				ctx.showMap(card.map)
			end,
		})
	end
	local wbTarget = PartyFinder.worldBossTarget(State.Get({ "worldBoss" }))
	if wbTarget then
		table.insert(actions, finderAction("worldboss", wbTarget.id))
	end
	return {
		icon = "◈",
		iconColor = WORLD_BOSS_COLOR,
		art = UiArt.mapIcon("worldboss"),
		title = T(card.nameKey),
		subtitle = T("worldboss.card.subtitle", { level = card.level, map = mapName(card.map) }),
		subtitleColor = Theme.Paper.Text,
		accent = WORLD_BOSS_COLOR,
		back = ctx.back,
		preview = { kind = "boss", id = card.boss, glyph = "◈", color = WORLD_BOSS_COLOR },
		sections = sections,
		actions = actions,
		info = `{T("worldboss.card.every", { times = WorldBoss.timesText(), weekend = WorldBoss.timesText(true) })}\n\n{table.concat(
			threatInfo,
			"\n"
		)}`,
	}
end

function CreatureCards.dungeon(ctx: Context, region: string): Spec?
	local boss = Bosses.forRegion(region)
	local gate = Portals.get(`dungeon_{region}`)
	if not boss or not gate then
		return nil
	end
	local required = BossScaling.requiredLevel(boss.level)
	local now = Clock.now()
	local runs = State.Get({ "character", "bossRuns" })
	local done = BossScaling.runsToday(if type(runs) == "table" then runs else nil, boss.id, now)
	local limit = Config.Boss.dailyRuns
	-- S60: with the group's Fortune (the same function as the roll).
	local luck = GroupLuck.now()
	-- audit lochy-R01 (P2): the character's bad-luck counter of this boss
	local pity = Loot.pityOf(State.Get({ "character", "bossPity" }), boss.id)
	local chances = Loot.bossChances(
		boss.id,
		BossScaling.killsToday(if type(runs) == "table" then runs else nil, boss.id, now),
		luck,
		pity
	)
	local lines: { DetailCard.Line } = {
		{
			text = T("worldmap.card.required", { level = required }),
			color = if ctx.level >= required then Theme.Paper.Success else Theme.Paper.Danger,
			bold = true,
		},
		{
			-- S157 (Logic/LevelLock): above this level the boss is out of reach
			text = T("worldmap.card.maxLevel", { level = LevelLock.maxLevel(boss.level) }),
			color = if LevelLock.over(ctx.level, LevelLock.maxLevel(boss.level))
				then Theme.Paper.Danger
				else Theme.Paper.Success,
			bold = true,
		},
		{
			-- audit lochy-R01 P7: "Attempts today 1/3", after the last one "next attempt tomorrow"
			text = T(if done >= limit then "worldmap.card.runsDone" else "worldmap.card.runsToday", {
				n = done,
				limit = limit,
			}),
			color = if done >= limit then Theme.Paper.Warning else Theme.Paper.Success,
		},
		{
			text = T("worldmap.card.bossChances", {
				leg = math.floor(chances.legendary * 100 + 0.5),
				myth = math.floor(chances.mythic * 100 + 0.5),
			}),
			color = Theme.readable(
				Theme.hex(Rarities.get(Rarities.MYTHIC).color:Lerp(Rarities.get(Rarities.LEGENDARY).color, 0.5)),
				"paper"
			),
			bold = true,
		},
		{
			text = T("worldmap.card.pity", { n = pity.leg, max = Loot.pityGoal(boss.id).leg }),
			color = Theme.Paper.Text,
		},
	}
	local luckLine = GroupLuck.line(nil, luck)
	if luckLine then
		table.insert(lines, { text = luckLine, color = Theme.Paper.Heading })
	end
	table.insert(lines, {
		text = T("worldmap.card.group.short"), -- audit lochy-R01 P3: "For 2-5 players, best 3"
		color = Theme.Paper.TextMuted,
	})
	table.insert(lines, whereLine(ctx, gate.map, gate.x, gate.z))
	local items: { DetailCard.ItemRow } = {}
	local bossTable = LootTables.bosses[boss.id]
	for i, unique in (if bossTable then bossTable.named else {}) :: { string } do
		local def = Items.get(unique)
		if def then
			local item = ItemRoll.makeStack(unique, 1, `mapcard:unique:{i}`)
			table.insert(items, {
				item = item,
				text = ItemText.name(unique),
				color = ItemText.rarityName(item.rarity, "paper"),
			})
		end
	end
	-- audit lochy-R01 (P4): the boss's named Legendary weapons, ✓ at the ones this character has seen drop
	local legends: { DetailCard.ItemRow } = {}
	local seen = State.Get({ "character", "ach", "bd", boss.id })
	for i, id in LootTables.bossLegends(boss.id) do
		local item = ItemRoll.makeStack(id, 1, `mapcard:legend:{i}`)
		item.rarity = Rarities.LEGENDARY
		local got = type(seen) == "table" and seen[id] == true
		table.insert(legends, {
			item = item,
			text = (if got then "✓ " else "") .. ItemText.name(id),
			color = ItemText.rarityName(Rarities.LEGENDARY, "paper"),
		})
	end
	local sections: { Section } = { { lines = lines } }
	if #legends > 0 then
		table.insert(sections, { title = T("worldmap.card.legends"), items = legends })
	end
	if #items > 0 then
		table.insert(sections, { title = T("worldmap.card.uniques"), items = items })
	end
	local actions = moveActions(ctx, {
		map = gate.map,
		x = gate.x,
		z = gate.z,
		kind = "dungeon",
		id = region,
		labelKey = boss.nameKey,
	})
	if ctx.here ~= gate.map then
		table.insert(actions, {
			text = T("worldmap.action.showMap"),
			onClick = function()
				ctx.showMap(gate.map)
			end,
		})
	end
	table.insert(actions, finderAction("boss", region))
	return {
		icon = "∅",
		iconColor = Theme.Paper.Danger,
		art = bossArt(boss.id), -- S119
		title = T(boss.nameKey),
		subtitle = `{T(`map.dungeon_{region}.name`)} · {T("worldmap.card.bossLevel", { level = boss.level })}`,
		subtitleColor = Theme.Paper.Danger,
		accent = Theme.Paper.Danger,
		preview = { kind = "boss", id = boss.id, glyph = "∅", color = Theme.Paper.Danger },
		sections = sections,
		actions = actions,
		info = T("worldmap.card.group", { n = limit }), -- Config.Boss.dailyRuns, like the short line
	}
end

return CreatureCards
