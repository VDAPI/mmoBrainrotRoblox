--!strict
-- S135: what a player's nameplate shows (NameplateController draws it, DESIGN §23). Pure (Lune test
-- tests/nameplate.spec).
--   Nameplate.view(input, cfg?) -> View
--   Nameplate.scale(distance, cfg?) -> number   (W28)
--   Nameplate.monster(input, cfg?) -> MonsterView   (S136, MonsterPlateController; walka-A lighter plates)
--   Nameplate.npc(input) -> NpcView           (S136, NpcController and CompanionController)
-- Name colour role by priority: an enemy (PvP on or a red zone) > your own plate > VIP > plain. The title line only
-- with a known title definition. Beyond cfg.detailDistance (the distance from the camera) only the name stays: no
-- title or HP bar. Your own plate always has the title and never an HP bar (the HUD shows it).
-- powroty/tytuly 2026-12-15: the title's colour is its rarity's (Data/UiPalette.titleRarity through Data/Titles); a
-- legendary one glows (titleGlow) and is drawn "◆ Name ◆" (UI/TitleText.shown).
-- W28 (owner: "too visible, too big, with a frame; just the nick and the title"): no plate, no level line, no VIP
-- badge, no PvP dot; the PvP state is the name colour.
-- Owner 2026-10-21 ("show my level over my head and VIP when owned"): a compact level ("Lv 37") before the name and a
-- small gold VIP tag after it, on every plate (yours too) and at every distance (the name row never thins out).

local Config = require("../Config")

local Nameplate = {}

export type NameRole = "hostile" | "own" | "vip" | "text"

export type Input = {
	isLocal: boolean,
	hostile: boolean,
	vip: boolean,
	titleHex: string?, -- the colour of the title definition, nil without a (known) title
	titleRarity: string?, -- powroty/tytuly 2026-12-15: Data/Titles rarity (a legendary title glows)
	guildTag: string?,
	hurt: boolean, -- HP below full or a recent hit
	distance: number?, -- studs from the camera (nil = near)
	level: number?, -- the model's Level attribute (nil or below 1 = no level label)
}

export type View = {
	nameRole: NameRole,
	guildTag: string?,
	showTitle: boolean,
	titleHex: string?,
	titleGlow: boolean, -- powroty/tytuly 2026-12-15: a legendary title shown (a warm glow around its letters)
	showHp: boolean,
	clickable: boolean, -- the name opens the player menu (S133)
	level: number?, -- whole level shown before the name, nil = none
	showVip: boolean, -- the gold VIP tag after the name
}

export type Cfg = { detailDistance: number }

function Nameplate.view(input: Input, cfg: Cfg?): View
	local detail = (cfg or Config.Nameplate).detailDistance
	local near = input.isLocal or input.distance == nil or (input.distance :: number) <= detail
	local role: NameRole = if input.hostile
		then "hostile"
		elseif input.isLocal then "own"
		elseif input.vip then "vip"
		else "text"
	local tag = if input.guildTag ~= nil and input.guildTag ~= "" then input.guildTag else nil
	local level = input.level
	local shownLevel = if type(level) == "number" and level == level and level >= 1 then math.floor(level) else nil
	return {
		nameRole = role,
		guildTag = tag,
		showTitle = near and input.titleHex ~= nil,
		titleHex = if near then input.titleHex else nil,
		titleGlow = near and input.titleHex ~= nil and input.titleRarity == "legendary",
		showHp = near and input.hurt and not input.isLocal,
		clickable = not input.isLocal,
		level = shownLevel,
		showVip = input.vip,
	}
end

export type ScaleCfg = { scaleNear: number, scaleFar: number, scaleMin: number, scaleStep: number }

-- W28: the size factor of a plate (UIScale) by its distance from the camera: 1 up to scaleNear studs (never larger,
-- so a close camera never gets a huge name), falling linearly to scaleMin at scaleFar and beyond, rounded to
-- scaleStep (the controller sets it only on a change). Unknown distance = 1.
function Nameplate.scale(distance: number?, cfg: ScaleCfg?): number
	local c: ScaleCfg = cfg or Config.Nameplate :: any
	if distance == nil or distance ~= distance or distance <= c.scaleNear then
		return 1
	end
	local t = math.clamp((distance - c.scaleNear) / math.max(c.scaleFar - c.scaleNear, 1), 0, 1)
	local raw = 1 - t * (1 - c.scaleMin)
	local stepped = math.floor(raw / c.scaleStep + 0.5) * c.scaleStep
	return math.clamp(stepped, c.scaleMin, 1)
end

-- S136: monster plates (the same iron style as the players'): the name colour role by variant (an unknown variant reads
-- as normal), "↩" and a faded name while the monster walks home, the "×N" group badge only for a group of two or more,
-- the HP numbers and the wider bar only on the selected target. The size follows Nameplate.scale as the players' do.
export type MonsterRole = "normal" | "elite" | "elite2" | "boss"

export type MonsterInput = {
	variant: string?,
	returning: boolean,
	targeted: boolean,
	groupSize: number?,
	hurt: boolean?, -- walka-A: HP below full
	fighting: boolean?, -- walka-A: fights someone (AggroUserId)
	distance: number?, -- walka-A: studs from the camera (nil = near)
}

export type MonsterView = {
	nameRole: MonsterRole,
	badge: string?, -- ★ / ★★ / 👑 before the name (Nameplate.badge)
	returning: boolean,
	groupSize: number?, -- nil: no badge
	showHpNumbers: boolean,
	wideBar: boolean,
	showBar: boolean, -- walka-A: the HP bar (hurt, fighting or the target)
	showRow: boolean, -- walka-A: the level / group / bar row (far plates are the name alone)
	showProfile: boolean, -- walka-A: the hunting ground icon only on the target
	marker: boolean, -- walka-A: the small arrow over the target's plate
}

local MONSTER_ROLES: { [string]: MonsterRole } =
	{ normal = "normal", elite = "elite", elite2 = "elite2", boss = "boss" }

-- Elites audit 2026-12-15 (one mark everywhere): ★ Elite, ★★ Elite II, 👑 only a boss. The plate, the target frame,
-- the minimap, the world map card and the Elite II banner all read this.
Nameplate.BADGES = table.freeze({ elite = "★", elite2 = "★★", boss = "❖" } :: { [string]: string })

-- 2026-12-24 (no signs where an icon belongs): the same marks as pictures (hudicons names, UI/Components/VariantMark);
-- BADGES stay for the places that are text only and as the pictures' stand-in.
Nameplate.BADGE_ART = table.freeze({
	elite = table.freeze({ "star" }),
	elite2 = table.freeze({ "star", "star" }),
	boss = table.freeze({ "crown" }),
} :: { [string]: { string } })

function Nameplate.badge(variant: string?): string?
	return Nameplate.BADGES[variant or "normal"]
end

-- walka-A (audit walka-cel P4, owner 2026-12-15): lighter plates. The HP bar only on a hurt or fighting monster or the
-- target; beyond cfg.detailDistance from the camera the name alone (the target always keeps its row).
function Nameplate.monster(input: MonsterInput, cfg: Cfg?): MonsterView
	local n = if type(input.groupSize) == "number" then math.floor(input.groupSize) else 1
	local detail = (cfg or Config.Nameplate).detailDistance
	local far = input.distance ~= nil and (input.distance :: number) > detail
	local targeted = input.targeted
	return {
		nameRole = MONSTER_ROLES[input.variant or "normal"] or "normal",
		badge = Nameplate.badge(input.variant),
		returning = input.returning,
		groupSize = if n > 1 then n else nil,
		showHpNumbers = targeted,
		wideBar = targeted,
		showBar = targeted or input.hurt == true or input.fighting == true,
		showRow = targeted or not far,
		showProfile = targeted,
		marker = targeted,
	}
end

-- S136: NPC plates: the service glyph row only for an NPC with an icon (companions have none), the "your companion" tag
-- only on your own companion; names always in the plain iron text role.
export type NpcInput = {
	icon: string?,
	companion: boolean,
	mine: boolean,
}

export type NpcView = {
	showIcon: boolean,
	showTag: boolean,
	nameRole: NameRole,
}

function Nameplate.npc(input: NpcInput): NpcView
	return {
		showIcon = not input.companion and input.icon ~= nil and input.icon ~= "",
		showTag = input.companion and input.mine,
		nameRole = "text",
	}
end

-- Studs from the camera an NPC's plate shows to (NpcController). Owner 2026-10-21 (the city guard's plate stood over
-- the Portal Master's head from the street): a figure without a dialogue (NpcDef.decoration, the gate guards) shows
-- its plate only close by, so it never crowds the plates of the NPCs a player looks for.
Nameplate.NPC_DISTANCE = 70
Nameplate.DECORATION_DISTANCE = 24

function Nameplate.npcDistance(decoration: boolean?): number
	return if decoration == true then Nameplate.DECORATION_DISTANCE else Nameplate.NPC_DISTANCE
end

return Nameplate
