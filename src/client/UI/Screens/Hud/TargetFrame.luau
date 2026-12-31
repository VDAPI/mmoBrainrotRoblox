--!strict
-- Target frame (DESIGN §23). Polls the selected model ten times per second.
-- S157 (Logic/LevelLock): a monster over the player's level cap is greyed out with "max Lv N".
-- Owner 2026-11-10 (UI plan package A): the frame stands at the zone map's target place; while the dungeon's boss bar
-- shows, an add or a player as the target stands under the bar (Logic/HudZones `addFrame`); a phone's player menu is a
-- 44 px "⋯" right of the frame and its effect icons stand in their own place (Logic/PhoneHud), in the frame while the
-- dungeon's boss strip stands at M's top.
-- HUD R02 hud.cel (P1, P2, P5, P6; owner question 13): one shape for every target, its size the place's (PC's
-- 300 x 66 right of the portrait in the top left corner, owner 2026-12-16, the low 280 x 38 add frame under the boss bar, the band's 420 x 92 on a tablet, a
-- phone's 220 x 92), the rows from Logic/TargetHud.frame:
--   medallion  the boss portrait / class emblem (UiArt) or the name's initial in a ring in the rank's colour (iron,
--              gold with a glow for an Elite, gold with a purple gem for an Elite II, orange for a boss, red for a
--              player we may attack, grey over the level cap), the level on a plaque on its rim (a low frame writes
--              "Lv N" after the name)
--   name row   the name in the rank's colour, a player's guild tag and class muted after it, the distance (red) only
--              past the longest basic attack, the rank's plaque (ELITE, ELITE II, BOSS, PVP) or "max Lv N"
--   HP bar     the numbers left, the share right (a player: the share only), the pale ghost of a loss, blue while
--              the target is shielded
--   cast line  the target's running cast (Components/CastLine "avoid", from Vfx/BossCastBar) under the bar; a low
--              frame lays it over its name row
-- A dungeon boss has its bar at the top (Components/BossBar), so no frame for it; a world boss gets the boss frame. A
-- player target's menu: "Actions" under the frame (PC, HudZones `targetActions`), right of it (tablet), the "⋯" (phone),
-- and a right click on the frame (PC), opening by the frame. The frame is the HUD layout's element "target".
-- walka-A (audit walka-cel P5, P6), merged: the distance shows past the class's own basic attack reach, and a
-- monster's own target ("⚔ You" / "⚔ <name>") stands on the cast row while nothing is cast.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local BossCastBar = require(script.Parent.Parent.Parent.Parent.Vfx.BossCastBar)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local CastLine = require(script.Parent.Parent.Parent.Components.CastLine)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Combat = require(ReplicatedStorage.Shared.Data.Combat)
local Device = require(script.Parent.Parent.Parent.Device)
local EffectIcons = require(script.Parent.EffectIcons)
local EliteInfo = require(ReplicatedStorage.Shared.Logic.EliteInfo)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconLabel = require(script.Parent.Parent.Parent.Components.IconLabel)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local Scale = require(script.Parent.Parent.Parent.Scale)
local LevelLock = require(ReplicatedStorage.Shared.Logic.LevelLock)
local Medallion = require(script.Parent.Parent.Parent.Components.Medallion)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local State = require(script.Parent.Parent.Parent.State)
local TargetHud = require(ReplicatedStorage.Shared.Logic.TargetHud)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TopBandState = require(script.Parent.Parent.Parent.TopBandState)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VariantMark = require(script.Parent.Parent.Parent.Components.VariantMark)

local Children = Fusion.Children
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>

local PHONE_TARGET = assert(PhoneHud.place("target"))
local PHONE_ACTIONS = assert(PhoneHud.place("targetActions"))
local PHONE_EFFECTS = assert(PhoneHud.place("targetEffects"))

local boss = State.Value({ "boss" }) -- DungeonController's boss bar (a phone: the strip at M's top)

-- HUD R02 efekty (audit P6): the target's effect rows (Hud/EffectIcons with Target): my bad effects first and big with
-- an amber bar over them, everyone else's small and dimmed, the target's good ones last; the seconds only in the last
-- 10 s on the icon, so a row is as tall as its icons. PC's row (Logic/HudZones.FRAME_PC: 34 tall, 196 wide)
-- takes TARGET_ICON / TARGET_SMALL, a tablet's TABLET_ICON; a phone's own place (36 tall) PHONE_ICON / PHONE_SMALL.
local TARGET_ICON = 28
local TARGET_SMALL = 22
local TABLET_ICON = 26 -- a tablet's band row (HudZones.TARGET effects 236 x 40, tests/hudzones)
local PHONE_ICON = 30
local PHONE_SMALL = 24
local TAG_H = 16
local MARK = 15 -- the rank's picture before the name
local AGGRO_ICON = 16
local AGGRO_LOW = 14 -- the swords of a low frame, at the end of its name row
local TAG_PAD = 5
local GAP = 6

export type Props = {
	Target: Fusion.Value<Model?>,
	-- Opens the player menu (S133: whisper, letter, trade, duel, party, guild, profile, friends, ignore, follow) for another
	-- player's character; the "Actions" button by the frame makes it reachable by touch (S15; the "⋯" until S133).
	OnPlayerMenu: ((player: Player, at: Vector2) -> ())?,
}

type Info = {
	monsterId: string?,
	nameKey: string?, -- monsters: localization key
	name: string?, -- players: character name
	classKey: string?,
	classId: string?,
	guild: string?,
	bossId: string?, -- a boss's portrait
	family: string?, -- R02 ikony: monsters: Data/Families id, the crest hudicons/crest_<family> (the initial until loaded)
	variant: string,
	strong: boolean?, -- a strengthened monster of a party hunting ground
	level: number,
	hp: number,
	maxHp: number,
	isPlayer: boolean,
	hostile: boolean,
	shielded: boolean,
	distance: number,
	cap: number?, -- S157: the highest level that may fight it (nil = no cap)
	locked: boolean, -- S157: the local player is over the cap
	inRange: boolean, -- walka-A: within our basic attack's reach
	aggro: string?, -- walka-A: who the monster fights ("" = us), nil = nobody
}

-- S136: the monster plate colours (Data/UiPalette.plate, >= 4.5:1 on the HUD tile)
local NAME_COLORS: { [string]: Color3 } = {
	normal = Theme.Plate.Normal,
	elite = Theme.Plate.Elite,
	elite2 = Theme.Plate.Elite2,
	boss = Theme.Plate.Boss,
	pvp = Theme.Plate.Normal,
	locked = Theme.Iron.TextMuted,
}
-- R02: the ring and the frame's rim by rank
local RING_COLORS: { [string]: Color3 } = {
	normal = Theme.Brass.Line,
	elite = Theme.Brass.Bright,
	elite2 = Theme.Brass.Bright,
	boss = Theme.Plate.Boss,
	pvp = Theme.Iron.Danger,
	locked = Theme.Iron.TextMuted,
}
local TAG_COLORS: { [string]: Color3 } = {
	elite = Theme.Plate.Elite,
	elite2 = Theme.Plate.Elite2,
	boss = Theme.Plate.Boss,
	pvp = Theme.Iron.Danger,
}

-- Attribute values are untyped; the server writes them, so read them as `any`.
local function attr(model: Model?, name: string): any
	return if model then model:GetAttribute(name) else nil
end

local function stringAttr(model: Model?, name: string): string?
	local value = attr(model, name)
	return if type(value) == "string" then value else nil
end

local function inParty(userId: number): boolean
	local party = State.Get({ "party" })
	if type(party) ~= "table" or type(party.members) ~= "table" then
		return false
	end
	for _, member in party.members do
		if type(member) == "table" and member.id == userId then
			return true
		end
	end
	return false
end

-- Another player we may attack now (the red rim): PvpRules.hostile from the attributes every character carries (the
-- same facts as TargetController's; an arena match's sides are the match panel's, not the frame's).
local function hostile(model: Model): boolean
	local other = Players:GetPlayerFromCharacter(model)
	local mine = Players.LocalPlayer.Character
	if not other or model == mine then
		return false
	end
	local guild = State.Get({ "guild" })
	local myTag = if type(guild) == "table" then guild.tag else nil
	local settings = if type(guild) == "table" then guild.settings else nil
	return PvpRules.hostile({
		zone = stringAttr(model, "PvpZone"),
		myZone = stringAttr(mine, "PvpZone"),
		pvpEnabled = attr(model, "PvpEnabled") == true,
		myPvp = attr(mine, "PvpEnabled") == true,
		sameParty = inParty(other.UserId),
		sameGuild = type(myTag) == "string" and attr(model, "GuildTag") == myTag,
		guildProtection = not (type(settings) == "table" and settings.guildPvpProtection == false),
		myDuel = stringAttr(mine, "DuelId"),
		duel = stringAttr(model, "DuelId"),
	})
end

-- walka-A: our basic attack's reach (as TargetController.attackRange) plus the body radius and the server's slack.
local function reach(model: Model): number
	local derived = State.Get({ "derived" })
	local class = Classes.get(State.Get({ "character", "class" }) or "")
	local ranged = if derived and derived.weapon
		then derived.weapon.ranged
		elseif class then class.basicAttack.ranged
		else false
	local root = model:FindFirstChild("HumanoidRootPart")
	local radius = if root and root:IsA("BasePart") then math.max(root.Size.X, root.Size.Z) / 2 else 1
	return (if ranged then Combat.rangedRange else Combat.meleeRange) + radius + Combat.rangeTolerance
end

-- walka-A: who a monster fights: "" = the local player, a character name, nil = nobody (or someone gone).
local function aggroOf(model: Model): string?
	local id = attr(model, "AggroUserId")
	if type(id) ~= "number" then
		return nil
	end
	if id == Players.LocalPlayer.UserId then
		return ""
	end
	local other = Players:GetPlayerByUserId(id)
	local character = other and other.Character
	local name = if character then character:GetAttribute("CharName") else nil
	return if type(name) == "string" then name elseif other then other.DisplayName else nil
end

local function read(model: Model): Info?
	if model.Parent == nil then
		return nil
	end
	local me = Players.LocalPlayer.Character
	local myRoot = me and me:FindFirstChild("HumanoidRootPart") :: BasePart?
	local distance = if myRoot then (model:GetPivot().Position - myRoot.Position).Magnitude else 0
	local flatDistance = if myRoot
		then Vector3.new(
			model:GetPivot().Position.X - myRoot.Position.X,
			0,
			model:GetPivot().Position.Z - myRoot.Position.Z
		).Magnitude
		else 0
	local monsterId = attr(model, "MonsterId")
	if type(monsterId) == "string" then
		local def = Monsters.get(monsterId)
		local variant = attr(model, "Variant") or "normal"
		local cap = attr(model, "CapLevel")
		local capped: number? = if type(cap) == "number" then cap else nil
		local myLevel = State.Get({ "character", "level" })
		return {
			monsterId = monsterId,
			nameKey = attr(model, "NameKey") or (if def then def.nameKeys[variant] or def.nameKeys.normal else nil),
			bossId = if variant == "boss" and Bosses.get(monsterId) then monsterId else nil,
			family = if def then def.family :: string else nil,
			variant = variant,
			strong = VariantMark.strong(model),
			level = attr(model, "Level") or 1,
			hp = attr(model, "Hp") or 0,
			maxHp = attr(model, "MaxHp") or 1,
			isPlayer = false,
			hostile = false,
			shielded = attr(model, "Shielded") == true,
			distance = distance,
			cap = capped,
			locked = type(myLevel) == "number" and LevelLock.over(myLevel, capped),
			inRange = flatDistance <= reach(model),
			aggro = aggroOf(model),
		}
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local class = Classes.get(attr(model, "ClassId") or "")
	return {
		name = attr(model, "CharName") or model.Name,
		classKey = if class then class.nameKey else nil,
		classId = if class then class.id :: string else nil,
		guild = stringAttr(model, "GuildTag"),
		variant = "normal",
		level = attr(model, "Level") or 1,
		hp = if humanoid then math.max(0, humanoid.Health) else 0,
		maxHp = if humanoid then math.max(1, humanoid.MaxHealth) else 100,
		isPlayer = true,
		hostile = hostile(model),
		shielded = false,
		distance = distance,
		cap = nil,
		locked = false,
		inRange = flatDistance <= reach(model),
		aggro = nil,
	}
end

-- Whether two readings draw the same frame (the distance counts only across the far line, and to the metre past it),
-- so a standing target sets nothing ten times a second.
local function same(a: Info?, b: Info?): boolean
	if a == nil or b == nil then
		return a == b
	end
	for key, value in a :: any do
		if key ~= "distance" and (b :: any)[key] ~= value then
			return false
		end
	end
	for key in b :: any do
		if (a :: any)[key] == nil then
			return false
		end
	end
	-- walka-A (merged): "out of reach" is the class's basic attack reach (inRange, compared above)
	return a.inRange or math.floor(a.distance) == math.floor(b.distance)
end

local function escape(text: string): string
	return (string.gsub(string.gsub(string.gsub(text, "&", "&amp;"), "<", "&lt;"), ">", "&gt;"))
end

-- The first character of a name (UTF-8), the medallion's crest letter until a picture exists.
local function initial(name: string): string
	return string.match(name, "^[%z\1-\127\194-\244][\128-\191]*") or ""
end

-- Elites audit 2026-12-15 (P5): the lines of "More ▸" under the frame (Logic/EliteInfo); nothing more on top.
local function moreLines(use: Fusion.Use, i: Info): { string }
	local e = i.monsterId and EliteInfo.of(i.monsterId, i.variant, i.level, i.cap)
	if not e then
		return {}
	end
	local lines: { string } = {}
	local names: { string } = {}
	for _, id in e.abilities do
		table.insert(names, Text.get(use, `ability.{id}.name`))
	end
	if #names > 0 then
		table.insert(lines, Text.get(use, "target.more.blows", { list = table.concat(names, ", ") }))
	end
	local loot: { string } = {}
	for _, key in e.slots do
		table.insert(loot, Text.get(use, key))
	end
	local rarity = Rarities.get(e.rarity)
	if rarity then
		table.insert(loot, Text.get(use, "target.more.upTo", { rarity = Text.get(use, rarity.nameKey) }))
	end
	if e.rarePct > 0 then
		table.insert(loot, Text.get(use, "target.more.rare", { pct = e.rarePct }))
	end
	table.insert(lines, Text.get(use, "target.more.loot", { list = table.concat(loot, " · ") }))
	if e.stunMul then
		table.insert(lines, Text.get(use, "target.more.stuns"))
	end
	table.insert(lines, Text.get(use, "target.more.lock", { max = e.hitsUpTo }))
	return lines
end

local function TargetFrame(scope: Scope, props: Props): Instance
	local info = scope:Value(nil :: Info?)
	local cast = scope:Value(nil :: any)
	local expanded = scope:Value(false) -- P5: "More ▸" opened (kept for the next Elite)
	local isElite = scope:Computed(function(use): boolean
		local i = use(info)
		return i ~= nil and not i.isPlayer and EliteInfo.has(i.variant)
	end)
	local elapsed = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			elapsed += dt
			if elapsed < 0.1 then
				return
			end
			elapsed = 0
			local model = peek(props.Target)
			local now = if model then read(model) else nil
			if not same(now, peek(info)) then
				info:set(now)
			end
			local running = BossCastBar.castOf(model)
			if running ~= peek(cast) then
				cast:set(running)
			end
		end)
	)

	local rank = scope:Computed(function(use): TargetHud.Rank
		local i = use(info)
		if not i then
			return "normal"
		end
		return TargetHud.rank(i.variant, i.isPlayer, i.hostile, i.locked)
	end)
	local compact = scope:Computed(function(use): boolean
		return use(PhoneLayout.Compact) == true
	end)
	-- a phone under the dungeon's boss strip: one low line (Logic/PhoneHud.BOSS), its effect icons under it
	local strip = scope:Computed(function(use): boolean
		return use(compact) and type(use(boss)) == "table"
	end)
	-- the place on PC and a tablet: the add frame under the boss bar, else the target's
	local zoneRect = scope:Computed(function(use): any
		local zones = use(HudSlots.Zones)
		return zones.addFrame or zones.target
	end)
	-- owner 2026-12-16 after testing R02 ("very small"): beside the portrait on PC the frame is drawn at its FRAME_PC
	-- size under a UIScale of the corner's scale (Logic/HudZones.frameScale), so its text grows with it
	local boost = scope:Computed(function(use): number
		local zones = use(HudSlots.Zones)
		if use(compact) or zones.topLeft ~= true or zones.addFrame ~= nil then
			return 1
		end
		return HudZones.frameScale((use(Scale.HudSize) :: Vector2).X, false)
	end)
	local placed = PhoneLayout.Size(
		scope,
		"target",
		scope:Computed(function(use): UDim2
			local r = use(zoneRect)
			if not r then
				return UDim2.fromOffset(HudZones.FRAME_PC.target.w, HudZones.FRAME_PC.target.h)
			end
			local k = use(boost)
			return UDim2.fromOffset((r.right - r.left) / k, (r.bottom - r.top) / k)
		end)
	)
	-- a phone: a monster's frame takes the room of the "⋯" a player's has beside it
	local size = scope:Computed(function(use): UDim2
		local own: UDim2 = use(placed)
		if not use(compact) then
			return own
		end
		local i = use(info)
		local w = own.X.Offset
		if i == nil or not i.isPlayer then
			local hud: Vector2 = use(Scale.HudSize)
			local left, _, right = PhoneHud.mZone(hud.X, hud.Y)
			-- round 7: under the boss strip it is as wide as the strip
			w = if use(strip) then right - left else math.clamp(right - left, w, PhoneHud.MONSTER_WIDTH)
		end
		return UDim2.fromOffset(w, if use(strip) then PhoneHud.BOSS.target else own.Y.Offset)
	end)
	-- the frame with a one-line name: what the name's own measures read (`layout` follows them, below)
	local plain = scope:Computed(function(use): TargetHud.FrameLayout
		local s: UDim2 = use(size)
		return TargetHud.frame(s.X.Offset, s.Y.Offset)
	end)
	local layout: Fusion.Computed<TargetHud.FrameLayout>
	local function at(part: string): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local b = (use(layout) :: any)[part] :: TargetHud.Box
			return UDim2.fromOffset(b.x, b.y)
		end)
	end
	local function sized(part: string): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local b = (use(layout) :: any)[part] :: TargetHud.Box
			return UDim2.fromOffset(b.w, b.h)
		end)
	end
	-- a zone place relative to the frame's corner (PC and a tablet), nil when the zone map has none
	local function relative(name: string): Fusion.Computed<any>
		return scope:Computed(function(use): any
			local zones = use(HudSlots.Zones) :: any
			local r = use(zoneRect)
			local place = zones[name]
			if not r or not place then
				return nil
			end
			-- in the frame's own (unscaled) pixels
			local k = use(boost)
			return {
				x = (place.left - r.left) / k,
				y = (place.top - r.top) / k,
				w = (place.right - place.left) / k,
				h = (place.bottom - place.top) / k,
			}
		end)
	end
	local effectsPlace = relative("targetEffects")
	local actionsPlace = relative("targetActions")

	local nameText = scope:Computed(function(use): string
		local i = use(info)
		if not i then
			return ""
		end
		return if i.nameKey then Text.get(use, i.nameKey) else (i.name or "?")
	end)
	-- elites audit 2026-12-15: one mark everywhere (one star / two stars / the boss's crown), pictures since 2026-12-24
	local variant = scope:Computed(function(use): string?
		local i = use(info)
		return if i then i.variant else nil
	end)
	local strong = scope:Computed(function(use): boolean
		local i = use(info)
		return i ~= nil and i.strong == true
	end)
	local markW = scope:Computed(function(use): number
		return VariantMark.width(use(variant), false, MARK, use(strong))
	end)
	-- the muted part after the name: a player's guild and class
	local suffix = scope:Computed(function(use): string
		local i = use(info)
		if not i then
			return ""
		end
		local parts = {}
		if i.guild then
			table.insert(parts, `[{i.guild}]`)
		end
		if i.classKey then
			table.insert(parts, Text.get(use, i.classKey))
		end
		return table.concat(parts, " · ")
	end)
	local fullTag = scope:Computed(function(use): string
		local i = use(info)
		if i and i.locked and i.cap then
			return Text.get(use, "hud.target.cap", { max = i.cap })
		end
		local key = TargetHud.tagKey(use(rank) :: TargetHud.Rank)
		return if key then Text.get(use, key) else ""
	end)
	local function tagWidth(use: Fusion.Use, t: string): number
		return if t == "" then 0 else TextMeasure.width(use, t, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 2 * TAG_PAD
	end
	local farText = scope:Computed(function(use): string
		local i = use(info)
		-- walka-A (merged): shown past our own basic attack's reach (melee or ranged), not only past the longest one
		if not i or i.inRange or use(props.Target) == Players.LocalPlayer.Character then
			return ""
		end
		return Text.get(use, "combat.distance", { distance = math.floor(i.distance) })
	end)
	local farW = scope:Computed(function(use): number
		local t = use(farText)
		return if t == "" then 0 else TextMeasure.width(use, t, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 4
	end)
	-- round 4: a low frame has no cast row, so the swords of a monster that fights us stand on its name row (round 7:
	-- not in the one row under a phone's boss strip, where the name needs the room)
	local aggroLowW = scope:Computed(function(use): number
		local i = use(info)
		return if use(plain).low and not use(strip) and i ~= nil and i.aggro == "" then AGGRO_LOW + GAP else 0
	end)
	local nameSize = scope:Computed(function(use): number
		return if use(plain).low then Theme.TextSize.Caption else Theme.TextSize.Small
	end)
	-- the name row's room beside the mark and the distance
	local nameRoom = scope:Computed(function(use): number
		local far = use(farW)
		return use(plain).name.w - use(markW) - use(aggroLowW) - (if far > 0 then far + GAP else 0)
	end)
	-- UI review 2: ELITE / ELITE II give way to a name that needs the room (the stars and the frame's colour say it)
	local tagText = scope:Computed(function(use): string
		local tag = use(fullTag)
		local r = use(rank)
		if r ~= "elite" and r ~= "elite2" then
			return tag
		end
		local need = TextMeasure.width(use, use(nameText), Theme.Fonts.Display, use(nameSize))
		return if need + GAP + tagWidth(use, tag) > use(nameRoom) then "" else tag
	end)
	local tagW = scope:Computed(function(use): number
		return tagWidth(use, use(tagText))
	end)
	-- UI review 2: a monster's name that does not fit one line at Caption takes a second one where the frame has the room
	layout = scope:Computed(function(use): TargetHud.FrameLayout
		local s: UDim2 = use(size)
		local long = use(suffix) == ""
			and not use(compact)
			and TextMeasure.width(use, use(nameText), Theme.Fonts.Display, Theme.TextSize.Caption) > use(nameRoom)
		return TargetHud.frame(s.X.Offset, s.Y.Offset, long)
	end)
	local twoLines = scope:Computed(function(use): boolean
		return not use(plain).low and use(layout).name.h > TargetHud.NAME_H
	end)
	-- on one line it shrinks as far as Tiny before it is cut
	local fittedSize = scope:Computed(function(use): number
		if use(twoLines) then
			return Theme.TextSize.Caption
		end
		if use(suffix) ~= "" and not (use(plain).low or use(compact)) then
			return use(nameSize)
		end
		local tag = use(tagW)
		local room = use(nameRoom) - (if tag > 0 then tag + GAP else 0)
		return TextMeasure.fitSize(use, use(nameText), Theme.Fonts.Display, use(nameSize), Theme.TextSize.Tiny, room)
	end)
	local ring = scope:Computed(function(use): Color3
		return RING_COLORS[use(rank)] or Theme.Brass.Line
	end)
	local aggroText = scope:Computed(function(use): string
		local i = use(info)
		local aggro = if i then i.aggro else nil
		if aggro == nil then
			return ""
		end
		return if aggro == "" then Text.get(use, "target.aggro.you") else aggro
	end)
	-- elites audit P5: "More ▸" of an Elite: the left end of the cast row (Logic/TargetHud.more), so not while it casts,
	-- nor where the frame has no such row free: low under the boss bar, a phone's under the boss strip (its icons)
	local moreText = scope:Computed(function(use): string
		return Text.get(use, if use(expanded) then "target.less" else "target.more")
	end)
	local hasMore = scope:Computed(function(use): boolean
		return use(isElite) and not use(layout).low
	end)
	-- UI review 2, round 2: a phone has no "More" on the frame, a tap on the frame itself opens the lines
	local moreShown = scope:Computed(function(use): boolean
		return use(hasMore) and not use(compact)
	end)
	local moreBox = scope:Computed(function(use): TargetHud.Box
		local text = TextMeasure.width(use, use(moreText), Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
		return TargetHud.more(use(layout), if use(moreShown) then math.ceil(text) else 0)
	end)
	-- a low frame's cast line lies over its name row
	local nameRow = scope:Computed(function(use): boolean
		return not (use(layout).low and use(cast) ~= nil)
	end)

	local isOtherPlayer = scope:Computed(function(use): boolean
		local i = use(info)
		local model = use(props.Target)
		return props.OnPlayerMenu ~= nil
			and i ~= nil
			and i.isPlayer
			and model ~= nil
			and model ~= Players.LocalPlayer.Character
	end)

	local root: Frame? = nil
	local function openMenu()
		local model = peek(props.Target)
		local player = model and Players:GetPlayerFromCharacter(model)
		local open = props.OnPlayerMenu
		if player and open and root then
			-- the menu lives in an unscaled ScreenGui: it opens at the frame (PlayerMenu keeps it on the screen)
			local corner = root.AbsolutePosition
			open(player, Vector2.new(corner.X, corner.Y - 8))
		end
	end

	local ownPosition = PhoneLayout.Position(
		scope,
		"target",
		scope:Computed(function(use): UDim2
			local r = use(zoneRect)
			return if r then UDim2.fromOffset(r.left, r.top) else UDim2.new()
		end)
	)
	local frame = scope:New("Frame")({
		Name = "TargetFrame",
		-- W29: narrower, right of the portrait on a phone in landscape (Logic/PhoneHud)
		AnchorPoint = PhoneLayout.Anchor(scope, "target", Vector2.zero),
		Position = scope:Computed(function(use): UDim2
			local own: UDim2 = use(ownPosition)
			if not use(strip) then
				return own
			end
			return own + UDim2.fromOffset(0, PhoneHud.BOSS.h + PhoneHud.BOSS.gap)
		end),
		Size = size,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		-- A dungeon boss has its own bar at the top of the screen (Components/BossBar), so no second frame for it.
		Visible = scope:Computed(function(use): boolean
			local i = use(info)
			if i == nil then
				return false
			end
			return not (i.variant == "boss" and type(use(boss)) == "table")
		end),
		[Children] = {
			scope:New("UIScale")({ Scale = boost }),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					local r = use(rank)
					return if r == "normal" or r == "locked" then Theme.Stroke.Thin else Theme.Stroke.Normal
				end),
				-- under the boss strip a quiet dark rim: the boss comes first
				Color = scope:Computed(function(use): Color3
					return if use(strip) then Theme.Iron.Sunken else use(ring)
				end),
			}),
			-- the lit top edge of the iron
			scope:New("Frame")({
				Name = "Edge",
				Position = UDim2.fromOffset(6, 1),
				Size = UDim2.new(1, -12, 0, 1),
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Brass.Light,
				BackgroundTransparency = 0.5,
			}),
			-- PC: a right click on the frame opens a player target's menu (the frame takes no other click)
			scope:New("TextButton")({
				Name = "Hit",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = "",
				Visible = scope:Computed(function(use): boolean
					return use(isOtherPlayer) and not use(compact)
				end),
				[Fusion.OnEvent("MouseButton2Click")] = openMenu,
			}),
			Medallion(scope, {
				Name = "Portrait",
				Position = at("medal"),
				Size = scope:Computed(function(use): number
					return use(layout).medal.w
				end),
				Ring = ring,
				Thickness = Theme.Stroke.Normal,
				Key = scope:Computed(function(use): string?
					local i = use(info)
					if not i then
						return nil
					end
					if i.bossId then
						return UiArt.boss(i.bossId)
					end
					if i.classId then
						return UiArt.classEmblem(i.classId)
					end
					return if i.family then UiArt.hudIcon(`crest_{i.family}`) else nil
				end),
				Glyph = scope:Computed(function(use): string
					return initial(use(nameText))
				end),
				Level = scope:Computed(function(use): string?
					local i = use(info)
					local l = use(layout)
					return if i and (l.plaque or l.low) and l.level == nil then tostring(i.level) else nil
				end),
				Gem = scope:Computed(function(use): Color3?
					return if use(rank) == "elite2" then Theme.Plate.Elite2 else nil
				end),
				Glow = scope:Computed(function(use): Color3?
					local r = use(rank)
					return if r == "elite" or r == "elite2" or r == "boss" then Theme.Glow.Lamp else nil
				end),
				ZIndex = 2,
			}),
			scope:New("TextLabel")({
				Name = "Name",
				Position = at("name"),
				Size = scope:Computed(function(use): UDim2
					local b = use(layout).name
					local tag, far = use(tagW), use(farW)
					local gaps = (if tag > 0 then GAP else 0) + (if far > 0 then GAP else 0)
					return UDim2.fromOffset(math.max(0, b.w - tag - far - gaps - use(aggroLowW)), b.h)
				end),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local name = escape(use(nameText))
					local rest = use(suffix)
					if rest == "" then
						return name
					end
					-- a low frame's (and a phone's) guild and class give way to a name that needs the room
					local need = TextMeasure.width(use, use(nameText), Theme.Fonts.Display, use(fittedSize))
						+ TextMeasure.width(use, ` {rest}`, Theme.Fonts.Display, Theme.TextSize.Tiny)
					if (use(plain).low or use(compact)) and need > use(nameRoom) then
						return name
					end
					local muted = Theme.hex(Theme.Iron.TextMuted)
					return `{name} <font color="{muted}" size="{Theme.TextSize.Tiny}">{escape(rest)}</font>`
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = fittedSize,
				TextWrapped = twoLines,
				TextColor3 = scope:Computed(function(use): Color3
					return NAME_COLORS[use(rank)] or Theme.Iron.Text
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Visible = nameRow,
				ZIndex = 2,
				[Children] = {
					scope:New("UIPadding")({
						PaddingLeft = scope:Computed(function(use): UDim
							return UDim.new(0, use(markW))
						end),
					}),
					VariantMark(scope, {
						Variant = variant,
						Strong = strong,
						Side = MARK,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(0, -use(markW), 0.5, 0)
						end),
						ZIndex = 2,
					}),
				},
			}),
			-- a phone's line under the boss strip: the level inside the row (the medallion's plaque hung under it)
			scope:New("TextLabel")({
				Name = "LineLevel",
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).level
					return if b then UDim2.fromOffset(b.x, b.y) else UDim2.new()
				end),
				Size = scope:Computed(function(use): UDim2
					local b = use(layout).level
					return if b then UDim2.fromOffset(b.w, b.h) else UDim2.new()
				end),
				Visible = scope:Computed(function(use): boolean
					return use(layout).level ~= nil
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local i = use(info)
					return if i then tostring(i.level) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 2,
			}),
			-- the rank's plaque (or "max Lv N" muted), right on the name row
			scope:New("TextLabel")({
				Name = "Rank",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).name
					return UDim2.fromOffset(b.x + b.w - use(aggroLowW), b.y + b.h / 2)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(tagW), TAG_H)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(tagText) ~= "" and use(nameRow)
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(rank) == "locked" then 1 else 0
				end),
				Text = tagText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = scope:Computed(function(use): Color3
					return TAG_COLORS[use(rank)] or Theme.Iron.TextMuted
				end),
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Transparency = scope:Computed(function(use): number
							return if use(rank) == "locked" then 1 else 0
						end),
						Color = scope:Computed(function(use): Color3
							return TAG_COLORS[use(rank)] or Theme.Iron.TextMuted
						end),
					}),
				},
			}),
			-- the distance, only while the target is out of reach
			scope:New("TextLabel")({
				Name = "Distance",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).name
					local tag = use(tagW)
					local right = b.x + b.w - use(aggroLowW) - tag
					return UDim2.fromOffset(right - (if tag > 0 then GAP else 0), b.y + b.h / 2)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(farW), TAG_H)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(farText) ~= "" and use(nameRow)
				end),
				BackgroundTransparency = 1,
				Text = farText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Danger,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 2,
			}),
			-- the HP bar, built again for each target (the ghost of a loss never spans two targets)
			scope:Computed(function(use, s: Scope): Instance?
				local model = use(props.Target)
				if not model then
					return nil
				end
				return s:New("Frame")({
					Name = "Health",
					Position = at("bar"),
					Size = sized("bar"),
					BackgroundTransparency = 1,
					ZIndex = 2,
					[Children] = {
						Bar(s, {
							Name = "Hp",
							Size = UDim2.fromScale(1, 1),
							Value = s:Computed(function(use2): number
								local i = use2(info)
								return if i then i.hp else 0
							end),
							Max = s:Computed(function(use2): number
								local i = use2(info)
								return if i then i.maxHp else 1
							end),
							Ghost = true,
							Color = s:Computed(function(use2): Color3
								local i = use2(info)
								if i and i.locked then
									return Theme.Iron.TextMuted
								end
								return if i and i.shielded then Theme.Resource.Shield else Theme.Resource.Hp
							end),
							ShowNumbers = false,
						}),
						s:New("TextLabel")({
							Name = "Numbers",
							Position = UDim2.fromOffset(6, 0),
							Size = UDim2.new(1, -60, 1, 0),
							BackgroundTransparency = 1,
							Text = s:Computed(function(use2): string
								local i = use2(info)
								-- under the boss strip the share alone
								if not i or i.isPlayer or use2(strip) then
									return ""
								end
								return `{Format.number(math.ceil(i.hp))} / {Format.number(math.floor(i.maxHp))}`
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Tiny,
							TextColor3 = Theme.Iron.Text,
							TextStrokeColor3 = Theme.Iron.Surface,
							TextStrokeTransparency = 0.3,
							TextXAlignment = Enum.TextXAlignment.Left,
							ZIndex = 5,
						}),
						s:New("TextLabel")({
							Name = "Percent",
							AnchorPoint = Vector2.new(1, 0),
							-- on the bar, or after it (a phone's line under the boss strip)
							Position = s:Computed(function(use2): UDim2
								local after = use2(layout).share
								return UDim2.new(1, if after then after.w else -6, 0, 0)
							end),
							Size = UDim2.new(0, 50, 1, 0),
							BackgroundTransparency = 1,
							Text = s:Computed(function(use2): string
								local i = use2(info)
								if not i then
									return ""
								end
								local share = math.clamp(i.hp / math.max(1, i.maxHp), 0, 1)
								return `{if share > 0 then math.max(1, math.floor(share * 100 + 0.5)) else 0}%`
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Tiny,
							TextColor3 = Theme.Iron.Text,
							TextStrokeColor3 = Theme.Iron.Surface,
							TextStrokeTransparency = 0.3,
							TextXAlignment = Enum.TextXAlignment.Right,
							ZIndex = 5,
						}),
					},
				})
			end) :: any,
			CastLine(scope, {
				Name = "Cast",
				Cast = cast,
				Position = at("cast"),
				Size = sized("cast"),
				ZIndex = 3,
			}),
			-- walka-A (audit walka-cel P6, merged): who the monster fights, on the cast row while nothing is cast:
			-- the swords and "You" (red: it hits you) or the name (a phone: the swords alone)
			scope:New("Frame")({
				Name = "Aggro",
				Position = at("cast"),
				Size = sized("cast"),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					local i = use(info)
					return i ~= nil and i.aggro ~= nil and use(cast) == nil and not use(layout).low
				end),
				ZIndex = 3,
				[Children] = IconLabel(scope, {
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.fromScale(1, 0.5),
					Key = UiArt.hudIcon("attack"),
					Glyph = "×",
					Icon = AGGRO_ICON,
					Gap = 3,
					Text = aggroText,
					-- as wide as the name, at most the row beside "More" (a longer one ends in "…")
					Size = scope:Computed(function(use): UDim2
						local text = TextMeasure.width(use, use(aggroText), Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
						return UDim2.fromOffset(
							math.min(AGGRO_ICON + 3 + text, TargetHud.aggroMax(use(layout), use(moreBox))),
							AGGRO_ICON
						)
					end),
					Font = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					Color = scope:Computed(function(use): Color3
						local i = use(info)
						return if i and i.aggro == "" then Theme.Iron.Danger else Theme.Iron.Text
					end),
					ZIndex = 3,
				}),
			}),
			ArtIcon(scope, {
				Name = "AggroLow",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).name
					return UDim2.fromOffset(b.x + b.w, b.y + b.h / 2)
				end),
				Size = UDim2.fromOffset(AGGRO_LOW, AGGRO_LOW),
				Key = UiArt.hudIcon("attack"),
				Glyph = "×",
				GlyphColor = Theme.Iron.Danger,
				Tint = Theme.Iron.Danger,
				Visible = scope:Computed(function(use): boolean
					return use(aggroLowW) > 0 and use(nameRow)
				end),
				ZIndex = 3,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
			}),
			-- the player menu: "Actions" over the frame (PC) or right of it (tablet), the "⋯" (phone)
			scope:New("TextButton")({
				Name = "PlayerMenu",
				Position = scope:Computed(function(use): UDim2
					if use(compact) then
						return UDim2.fromOffset(PHONE_ACTIONS.x - PHONE_TARGET.x, PHONE_ACTIONS.y - PHONE_TARGET.y)
					end
					local p = use(actionsPlace)
					return if p then UDim2.fromOffset(p.x, p.y) else UDim2.new()
				end),
				Size = scope:Computed(function(use): UDim2
					if use(compact) then
						return UDim2.fromOffset(PHONE_ACTIONS.w, PHONE_ACTIONS.h)
					end
					local p = use(actionsPlace)
					return if p then UDim2.fromOffset(p.w, p.h) else UDim2.new()
				end),
				-- S136: styled as a secondary iron button
				BackgroundColor3 = Theme.Iron.Raised,
				BackgroundTransparency = Theme.HudAlpha,
				Text = PhoneLayout.Pick(scope, "⋯", Text.T(scope, "social.actions")),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Text,
				Visible = scope:Computed(function(use): boolean
					return use(isOtherPlayer) and (use(compact) or use(actionsPlace) ~= nil)
				end),
				[Fusion.OnEvent("Activated")] = openMenu,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Line,
						Thickness = Theme.Stroke.Thin,
					}),
				},
			}),
			-- PC: under the frame (its effect row beside the 'Actions' button, owner 2026-12-16), PC's icon sizes
			EffectIcons(scope, {
				Model = props.Target,
				Position = scope:Computed(function(use): UDim2
					local p = use(effectsPlace)
					return if p then UDim2.fromOffset(p.x, p.y) else UDim2.new()
				end),
				Size = TARGET_ICON,
				Good = TARGET_SMALL,
				Width = HudZones.FRAME_PC.targetEffectsW,
				Target = true,
				Visible = scope:Computed(function(use): boolean
					local p = use(effectsPlace)
					return not use(compact) and p ~= nil and use(HudSlots.Zones).topLeft == true
				end),
			}),
			-- elites audit 2026-12-15 (P5): "More ▸" on an Elite's cast row, its panel under the frame; the text stands on
			-- the row, a finger's button reaches up over the bar
			scope:New("TextButton")({
				Name = "More",
				AnchorPoint = Vector2.new(0, 1),
				Position = scope:Computed(function(use): UDim2
					local b = use(moreBox)
					return UDim2.fromOffset(b.x, b.y + b.h)
				end),
				Size = scope:Computed(function(use): UDim2
					local b = use(moreBox)
					return if use(Device.Touch)
						then UDim2.fromOffset(math.max(b.w, Theme.Size.MinTouch), Theme.Size.MinTouch)
						else UDim2.fromOffset(b.w, b.h)
				end),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(moreShown) and use(cast) == nil
				end),
				Text = moreText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Brass.Bright,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Bottom,
				ZIndex = 3,
				[Fusion.OnEvent("Activated")] = function()
					expanded:set(not Fusion.peek(expanded))
				end,
			}),
			scope:New("TextButton")({
				Name = "MoreTap",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = "",
				Visible = scope:Computed(function(use): boolean
					return use(hasMore) and use(compact)
				end),
				ZIndex = 6,
				[Fusion.OnEvent("Activated")] = function()
					expanded:set(not Fusion.peek(expanded))
				end,
			}),
			scope:New("Frame")({
				Name = "MorePanel",
				Position = UDim2.new(0, -Theme.Padding.Medium, 1, 44),
				Size = UDim2.new(1, 2 * Theme.Padding.Medium, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Visible = scope:Computed(function(use): boolean
					return use(hasMore) and use(expanded)
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					scope:New("TextLabel")({
						Name = "Lines",
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local i = use(info)
							return if i and use(expanded) then table.concat(moreLines(use, i), "\n") else ""
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextYAlignment = Enum.TextYAlignment.Top,
					}),
				},
			}),
			-- a tablet: under the frame (the band's row)
			EffectIcons(scope, {
				Model = props.Target,
				Position = scope:Computed(function(use): UDim2
					local p = use(effectsPlace)
					return if p then UDim2.fromOffset(p.x, p.y) else UDim2.new()
				end),
				Size = TABLET_ICON,
				Good = TARGET_SMALL,
				Width = scope:Computed(function(use): number
					local p = use(effectsPlace)
					return if p then p.w else HudZones.FRAME_PC.targetEffectsW
				end),
				Target = true,
				Visible = scope:Computed(function(use): boolean
					local p = use(effectsPlace)
					return not use(compact) and p ~= nil and use(HudSlots.Zones).topLeft ~= true
				end),
			}),
			-- a phone: in its own place, under the boss strip right under the target's low line
			EffectIcons(scope, {
				Model = props.Target,
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(
						PHONE_EFFECTS.x - PHONE_TARGET.x,
						if use(strip) then PhoneHud.BOSS.target + 2 else PHONE_EFFECTS.y - PHONE_TARGET.y
					)
				end),
				Size = PHONE_ICON,
				Good = PHONE_SMALL,
				Width = PHONE_EFFECTS.w,
				Target = true,
				Visible = compact,
			}),
		},
	}) :: Frame
	root = frame
	HudSlots.bind(scope, "target", frame)
	scope:Observer(info):onBind(function()
		TopBandState.Target:set(peek(info) ~= nil)
	end)
	return frame
end

return TargetFrame
