--!strict
-- Server-wide announcement banner (DESIGN §5.5 legendary drops): golden text, one at a time. Announcement.push(text,
-- style?, seconds?) anywhere. S30: style "mythic" (a mythic drop) is red, bigger, stays longer and pulses with a
-- rotating frame.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the banner goes
-- through UI/Notify (Logic/NoticeQueue): the banner's place in the band under the target (owner question 2), 5 s, a
-- mythic one 8 s, a world boss's 15 s in red even when an alert takes its place for a moment; another server's news
-- waits up to 30 s in combat, then drops (owner question 5); with a window open it stands over the window or under its
-- title bar (question UI 8). Announcements stay banner-only (owner decision). This file keeps the banner's look.
-- Review 2026-11-10: the text is drawn at UI/Notify.bannerTextSize, the size Notify measures its height at (a phone's
-- banner was measured at Small and drawn at Body, and lost its second line), and a phone's cuts at its end.
-- HUD R02 komunikaty P1 (the VOICE volume): a ribbon with pointed ends (drawn: a plate with rim rules over two turned
-- squares) about 85% of the old plate, a round medallion at its
-- left with a drawn gem (gold; red for a mythic drop, the Blood Moon and a world boss) instead of the text's leading
-- signs (⚜ ❖ and the globe of another server's news are colour emoji on some devices: they are cut off the text, and
-- another server's news gets a ring round its medallion).
-- 2026-12-24: the medallion shows what the news is about (artOf: the boss, the moon, luck, the forge ...); the drawn
-- gem stands there only for a key without a picture or while the pictures are off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local SoftRequire = require(script.Parent.Parent.SoftRequire)
local Theme = require(script.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
-- Studio check 2026-10-31 (UI/SoftRequire): the controllers that announce require this, so the new message door is
-- soft here; without it (not synced yet) the banners show nothing instead of taking those controllers down.
local Notify = SoftRequire(
	function()
		return require(script.Parent.Parent.Notify)
	end,
	{
		push = function(_spec: any): any
			return nil
		end,
		bannerTone = function(_key: string): string
			return "legendary"
		end,
		bannerTextSize = function(_tone: string?, phone: boolean): number
			return if phone then Theme.TextSize.Small else Theme.TextSize.Large + 2
		end,
	} :: any,
	"UI/Notify"
)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
-- UI/Notify.Live (a soft require carries no types)
type Live = { id: number, count: Fusion.Value<number>, phone: boolean, close: () -> (), relayout: () -> () }

local Announcement = {}

export type Style = "legendary" | "mythic"

local LEGENDARY = Rarities.get(Rarities.LEGENDARY)
local MYTHIC = Rarities.get(Rarities.MYTHIC)

local function sequence(c1: Color3, c2: Color3): ColorSequence
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, c1),
		ColorSequenceKeypoint.new(0.5, c2),
		ColorSequenceKeypoint.new(1, c1),
	})
end

-- S135: colours from Data/UiPalette.announce
local BACKDROP = {
	legendary = sequence(Theme.Announce.LegendaryGlow, Theme.Announce.LegendaryBase),
	mythic = sequence(Theme.Announce.MythicGlow, Theme.Announce.MythicBase),
	event = sequence(Theme.Announce.EventGlow, Theme.Announce.EventBase), -- audit R01 P4: world events, steel blue
}
local MYTHIC_TEXT = Theme.Announce.MythicText
local MYTHIC_COLORS = MYTHIC.frame.gradient or { MYTHIC.color, MYTHIC.color }
local FRAME = {
	legendary = sequence(LEGENDARY.color, LEGENDARY.color),
	mythic = sequence(MYTHIC_COLORS[1], MYTHIC_COLORS[2]),
	event = sequence(Theme.Announce.EventFrame, Theme.Announce.EventFrame),
}

-- HUD R02: the signs the server's texts lead with (loot.announceMythic*: ❖), cut off the drawn line: the medallion
-- stands for them. R02b (2026-12-16): the texts lost their colour emoji (⚜, another server's globe); a cross-server
-- line is known by its key (Options.crossServer), so `global` stays false here.
local LEADS = { "❖" }
function Announcement.plain(text: string): (string, boolean)
	local out = text
	local global = false
	local changed = true
	while changed do
		changed = false
		out = string.gsub(out, "^%s+", "")
		for _, lead in LEADS do
			if string.sub(out, 1, #lead) == lead then
				out = string.sub(out, #lead + 1)
				changed = true
			end
		end
	end
	return out, global
end

-- The medallion's picture by the start of the announcement's key (the first match); other loot is a star.
local ART: { { key: string, icon: string } } = {
	{ key = "worldboss.", icon = "md_boss" },
	{ key = "announce.boss", icon = "md_boss" },
	{ key = "bounty.", icon = "target" },
	{ key = "bloodmoon.", icon = "bloodmoon" },
	{ key = "event.", icon = "md_event" },
	{ key = "wanderer.", icon = "wagon" },
	{ key = "loot.announceLuck", icon = "luck" },
	{ key = "loot.announceMount", icon = "mount" },
	{ key = "loot.", icon = "star" },
	{ key = "announce.crafted", icon = "craft" },
	{ key = "announce.upgrade", icon = "upgrade" },
	{ key = "cauldron.", icon = "alchemy" },
	{ key = "leaderboard.", icon = "rankings" },
	{ key = "tourney.", icon = "md_tourney" },
	{ key = "arena.", icon = "arena" },
	{ key = "duel.", icon = "pvp" },
	{ key = "ach.", icon = "achievements" },
}
local function artOf(key: string?): string?
	if key then
		for _, entry in ART do
			if string.sub(key, 1, #entry.key) == entry.key then
				return UiArt.hudIcon(entry.icon)
			end
		end
	end
	return nil
end

-- A turned square: the ribbon's pointed end (x 0 or 1) or the medallion's gem.
local function diamond(
	s: Scope,
	x: number,
	size: number,
	color: Color3,
	stroke: Color3?,
	z: number,
	visible: Fusion.UsedAs<boolean>?
): Instance
	return s:New("Frame")({
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(x, 0.5),
		Size = UDim2.fromOffset(size, size),
		Rotation = 45,
		BorderSizePixel = 0,
		BackgroundColor3 = color,
		ZIndex = z,
		Visible = if visible ~= nil then visible else true,
		[Children] = if stroke
			then s:New("UIStroke")({ Color = stroke, Thickness = Theme.Stroke.Normal }) :: any
			else nil,
	})
end

-- The banner's look in its place: a gold ribbon, or a red one with a pulsing rim (a mythic drop, the Blood Moon, a
-- world boss); the medallion at its left; a phone's M line is the plate alone (no pointed ends).
local function view(text: string, tone: string, global: boolean, art: string?): (Scope, Live) -> Instance
	-- audit R01 P4 (merged 2026-12-16): a world event's ribbon in steel blue
	local event = tone == "event"
	local mythic = not event and tone ~= "legendary"
	local style = if mythic then "mythic" elseif event then "event" else "legendary"
	local rim = if mythic then MYTHIC.color elseif event then Theme.Announce.EventFrame else LEGENDARY.color
	local base = if mythic
		then Theme.Announce.MythicBase
		elseif event then Theme.Announce.EventBase
		else Theme.Announce.LegendaryBase
	return function(s: Scope, live: Live): Instance
		local spin = s:Value(0)
		local pulse = s:Value(0)
		if mythic then
			local clock = 0
			table.insert(
				s,
				RunService.RenderStepped:Connect(function(dt: number)
					clock += dt
					spin:set((clock * 120) % 360)
					pulse:set(math.sin(clock * 6) * 0.5 + 0.5)
				end)
			)
		end
		local h = if live.phone
			then Theme.Size.HudLine
			elseif tone == "mythic" or tone == "worldboss" then TopBand.BANNER_BIG.h
			else TopBand.BANNER.h
		local medal = math.floor(h * 0.6)
		local pictured = ArtIcon.Shown(s, art)
		local tip = if live.phone then 0 else math.floor(h * 0.72)
		local function rule(y: number): Instance
			return s:New("Frame")({
				AnchorPoint = Vector2.new(0, y),
				Position = UDim2.fromScale(0, y),
				Size = UDim2.new(1, 0, 0, 2),
				BorderSizePixel = 0,
				BackgroundColor3 = rim,
				ZIndex = 3,
			})
		end
		local plate = s:New("Frame")({
			Name = "Plate",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.new(1, -tip, 1, -6),
			BackgroundColor3 = Theme.Plain,
			BackgroundTransparency = 0.05,
			ZIndex = 2,
			[Children] = {
				s:New("UIGradient")({ Color = BACKDROP[style] }),
				rule(0),
				rule(1),
				-- the medallion with its gem (another server's news: a second ring)
				s:New("Frame")({
					Name = "Medallion",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, Theme.Padding.Small, 0.5, 0),
					Size = UDim2.fromOffset(medal, medal),
					BackgroundColor3 = Theme.Iron.Sunken,
					ZIndex = 3,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
						s:New("UIStroke")({
							Color = rim,
							Thickness = if global then Theme.Stroke.Thick else Theme.Stroke.Normal,
							[Children] = if mythic
								then s:New("UIGradient")({ Color = FRAME.mythic, Rotation = spin }) :: any
								else nil,
						}),
						diamond(
							s,
							0.5,
							math.floor(medal * 0.36),
							rim,
							nil,
							4,
							s:Computed(function(use): boolean
								return not use(pictured)
							end)
						),
						ArtIcon.Image(s, {
							Key = art,
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Size = UDim2.fromScale(0.84, 0.84),
							ZIndex = 5,
						}),
					},
				}),
				s:New("TextLabel")({
					BackgroundTransparency = 1,
					Position = UDim2.fromOffset(medal + 2 * Theme.Padding.Small, 0),
					Size = UDim2.new(1, -(medal + 3 * Theme.Padding.Small), 1, 0),
					ZIndex = 3,
					Text = s:Computed(function(use): string
						local n = use(live.count)
						return if n > 1 then `{text}  ×{n}` else text
					end),
					RichText = true,
					FontFace = Theme.Fonts.Display,
					TextSize = Notify.bannerTextSize(tone, live.phone),
					TextColor3 = if mythic
						then MYTHIC_TEXT
						elseif event then Theme.Announce.EventText
						else Theme.Brass.Bright,
					TextStrokeColor3 = if mythic then MYTHIC.color else Theme.Shade,
					TextStrokeTransparency = s:Computed(function(use): number
						return if mythic then 0.5 - use(pulse) * 0.3 else 0.4
					end),
					TextWrapped = true,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
			},
		})
		local parts: { Instance } = { plate }
		if tip > 0 then
			-- the pointed ends: turned squares under the plate's ends, in its colour, with the rim
			local side = math.floor((h - 6) / math.sqrt(2))
			table.insert(parts, diamond(s, 0, side, base, rim, 1))
			table.insert(parts, diamond(s, 1, side, base, rim, 1))
		end
		return s:New("Frame")({
			Name = "Announcement",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("Frame")({
					Name = "Ends",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.new(1, -tip, 1, 0),
					BackgroundTransparency = 1,
					[Children] = parts,
				}),
			},
		})
	end
end

-- What NotificationController knows of a server's announcement: its key (a world boss's, a mythic drop's, another
-- server's news) on top of the style.
export type Options = { key: string?, crossServer: boolean? }

function Announcement.push(text: string, kind: Style?, seconds: number?, options: Options?)
	local key = options and options.key
	local tone = if key then Notify.bannerTone(key) else kind or "legendary"
	if kind == "mythic" and tone == "legendary" then
		tone = "mythic"
	end
	local line, global = Announcement.plain(text)
	local big = tone == "mythic" or tone == "worldboss"
	local size = if big then TopBand.BANNER_BIG else TopBand.BANNER
	Notify.push({
		class = "banner",
		text = line,
		key = key,
		tone = tone,
		seconds = seconds,
		crossServer = options and options.crossServer,
		w = size.w,
		build = view(line, tone, global or (options ~= nil and options.crossServer == true), artOf(key)),
	})
end

-- UIController mounts the announcements once; the message host (UI/Notify, Toast.mount) shows them now.
function Announcement.mount(_scope: Fusion.Scope<typeof(Fusion)>, _parent: Instance) end

return Announcement
