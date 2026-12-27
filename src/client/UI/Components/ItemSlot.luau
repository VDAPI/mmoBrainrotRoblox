--!strict
-- Item slot (DESIGN §23): item icon (S35: atlas picture, or the glyph on the item colour before the upload), rarity frame from the rarity's
-- `frame` data (S30: grey, yellow, blue with a glow, orange / red with a rotating gradient), stack count, "+N" upgrade, lock when bound, red tint when the
-- character cannot use it. Interaction (select, drag & drop, double-click, tap) comes from UI/DragDrop;
-- the rich tooltip from ItemTooltip.
-- Audit 2026-12-15 (handel P3): a backpack slot while a trade is open dims what cannot go on the table (bound, padlocked;
-- the key shows on any bound item then, the reason stays in the tooltip) and marks what lies on it (a green frame with the trade's sign).
-- S135: drawn for its `Surface` (default "paper"): raised slot with an iron-brown edge, count and "+N" on a small dark
-- iron plaque. W28: the rarity frame (full-colour band inside the slot scaled to its size, dark keyline on parchment,
-- tint, inner glow, pips, Legendary shimmer, Mythic pulse) is drawn by Components/RarityFrame.
-- Owner 2026-12-15 (audit R01 teleporty P3): an item that rests (`cd`, the everlasting teleport stones) shows it on the
-- slot itself, as the skill bar does: a darkening that shrinks from the top and the minutes left ("12m"), no tooltip.
-- audyt-plecak2: the bottom-left plaque (Logic/ItemBadge: equipment tier, potion / blessing level I-V, ∞ on everlasting
-- stones) beside the bound key; on backpack slots ("inv:*", UI/SlotMarks) a green ▲ under "+N" when the item beats
-- what it would replace and a gold dot (top right) on an item got since the player last looked at it (hover / tap).
-- R02 F0b-2 (hud.sloty, family A; HUD R02 merge): the rarity frame always stays; hover, selection and drop hints draw a
-- ring OUTSIDE the slot (Theme.RarityFrame.Ring, Logic/RarityFrame.ring: grids keep >= 6 px between slots). Corners:
-- top-left "+N" (cream +1-3, gold +4-6, a burning plaque +7-9) with the better ▲ plaque under it, top-right the new spark
-- (SlotMarks on backpack slots, or the caller's IsNew) or the padlock, bottom-left the tier plaque and the bound ◎,
-- bottom-right the count or the element gem. An item the character cannot use yet is dimmed with a red strip "Lv 42"
-- at its bottom (the class mismatch: "×").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemBadge = require(ReplicatedStorage.Shared.Logic.ItemBadge)
local ItemIcon = require(script.Parent.ItemIcon)
local ItemTooltip = require(script.Parent.ItemTooltip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RarityFrame = require(script.Parent.RarityFrame)
local RarityGeometry = require(ReplicatedStorage.Shared.Logic.RarityFrame)
local RestClock = require(script.Parent.Parent.RestClock)
local SameRef = require(script.Parent.Parent.SameRef)
local SlotMarks = require(script.Parent.Parent.SlotMarks)
local State = require(script.Parent.Parent.State)
local TeleportStone = require(ReplicatedStorage.Shared.Logic.TeleportStone)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Trade = require(ReplicatedStorage.Shared.Logic.Trade)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type ItemInstance = Types.ItemInstance

export type Props = {
	SlotId: string,
	Item: UsedAs<ItemInstance?>,
	Size: number?,
	Placeholder: string?, -- glyph shown when empty (equipment slots)
	PlaceholderArt: string?, -- S119: its interface picture key (Logic/UiArt.slot)
	LayoutOrder: UsedAs<number>?,
	Position: UsedAs<UDim2>?,
	Visible: UsedAs<boolean>?,
	Name: string?,
	-- Text shown on hover when the slot is empty.
	EmptyTooltip: UsedAs<string>?,
	-- S29: drop highlight while an item is dragged / selected: "ok" (green) or "bad" (red), nil = none.
	DropHint: UsedAs<string?>?,
	-- S31: extra tooltip context (shop / shopEntry / merchantOpen / hints, see Logic/TooltipModel), a table or a
	-- function returning one when it is read (the tooltip opens).
	TooltipCtx: (TooltipModel.Ctx | () -> TooltipModel.Ctx?)?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper"; HUD "iron")
	-- R02 (hud.sloty P4): the caller's marks, top-right "new" spark and "better than worn" ▲ (backpack slots "inv:*" read
	-- UI/SlotMarks themselves when these are not given)
	IsNew: UsedAs<boolean>?,
	Better: UsedAs<boolean>?,
	Lit: boolean?, -- a shop's card: a lighter tile, so dark weapons keep their outline
	NoReq: boolean?, -- no requirement strip or red tint (the window says why it cannot be used)
}

-- Why the character cannot use an item: "level" (too low), "class" (another class), nil (it can).
local function blocker(item: ItemInstance, level: number?, classId: string?): string?
	local def = Items.get(item.id)
	if not def then
		return nil
	end
	if level and ItemRoll.requiredLevel(item) > level then
		return "level"
	end
	if def.classes and classId and not table.find(def.classes, classId) then
		return "class"
	end
	return nil
end

local function canUse(item: ItemInstance, level: number?, classId: string?): boolean
	local def = Items.get(item.id)
	if not def then
		return true
	end
	if level and ItemRoll.requiredLevel(item) > level then
		return false
	end
	if def.classes and classId and not table.find(def.classes, classId) then
		return false
	end
	return true
end

-- R02: the ring outside the slot per state (hover, selected, drop ok / bad) and its transparency.
local RING: { [string]: { color: Color3, transparency: number } } = {
	hover = { color = Theme.Slot.Hover, transparency = 0.45 },
	selected = { color = Theme.Slot.Selected, transparency = 0 },
	ok = { color = Theme.Slot.Ok, transparency = 0 },
	bad = { color = Theme.Slot.Bad, transparency = 0 },
}

-- R02 (hud.sloty P6): the "+N" plaque by level: text colour, plaque fill and its transparency.
local function upgradeLook(up: number): (Color3, Color3, number)
	if up >= 7 then
		return Theme.Upgrade.FlameText, Theme.Upgrade.FlameDeep, 0
	elseif up >= 4 then
		return Theme.Upgrade.Mid, Theme.Iron.Sunken, 0.1
	end
	return Theme.Upgrade.Low, Theme.Iron.Sunken, 0.1
end

local PLAQUE = Theme.TextSize.Tiny + 3

-- S135: a small dark plaque with a number (stack count, "+N"); hidden while empty.
local function plaque(
	scope: Fusion.Scope<typeof(Fusion)>,
	props: {
		Name: string,
		AnchorPoint: Vector2,
		Position: Fusion.UsedAs<UDim2>,
		Color: Fusion.UsedAs<Color3>,
		Text: Fusion.UsedAs<string>,
		LayoutOrder: number?,
		Fill: Fusion.UsedAs<Color3>?,
		FillTransparency: Fusion.UsedAs<number>?,
	}
): Instance
	return scope:New("TextLabel")({
		Name = props.Name,
		LayoutOrder = props.LayoutOrder,
		AnchorPoint = props.AnchorPoint,
		Position = props.Position,
		Size = UDim2.fromOffset(0, PLAQUE),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = props.Fill or Theme.Iron.Surface,
		BackgroundTransparency = props.FillTransparency or 0.15,
		Visible = scope:Computed(function(use): boolean
			return use(props.Text) ~= ""
		end),
		Text = props.Text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Tiny,
		TextColor3 = props.Color,
		ZIndex = 3,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
		},
	})
end

local UPGRADE_MARK = "▲"

-- The light ground of a shop's card (Props.Lit): discs, each on the next, brightest in the middle.
local LIT_DISCS = { 0.96, 0.8, 0.64, 0.48, 0.32 }

local function litGround(scope: Fusion.Scope<typeof(Fusion)>, visible: UsedAs<boolean>): { Instance }
	local out: { Instance } = {}
	for _, share in LIT_DISCS do
		table.insert(
			out,
			scope:New("Frame")({
				Name = "Ground",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(share, share),
				BackgroundColor3 = Theme.Plain,
				BackgroundTransparency = 0.965,
				Visible = visible,
				ZIndex = 0,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			})
		)
	end
	return out
end

local function ItemSlot(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local size = props.Size or Theme.Size.SlotSize
	local backpack = string.sub(props.SlotId, 1, 4) == "inv:"
	local surface = props.Surface or "paper"
	local roles = Theme.surface(surface)
	local unusableBg = Theme.mix(roles.Raised, roles.Danger, 0.12)
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })

	-- S134f: the slot recomputes only when its item table (or the item id) really changes, not on every
	-- inventory refresh (SameRef: Fusion never treats an unfrozen table as unchanged).
	local item: Fusion.UsedAs<ItemInstance?> = SameRef.of(scope, props.Item)
	local itemId = scope:Computed(function(use): string?
		local i = use(item)
		return if i then i.id else nil
	end)
	local def = SameRef.of(
		scope,
		scope:Computed(function(use): Items.ItemDef?
			local id = use(itemId)
			return if id then Items.get(id) else nil
		end)
	)
	-- Mage weapons: the element gem in the icon's bottom-right corner (always the item's own element)
	local element = scope:Computed(function(use): string?
		local current = use(item)
		return if current then ItemRoll.elementOf(current) else nil
	end)
	-- W28: the rarity id (a number: the frame is rebuilt only when it really changes)
	local rarity = scope:Computed(function(use): number?
		local i = use(item)
		return if i then Rarities.get(i.rarity).id else nil
	end)
	local selected = scope:Computed(function(use): boolean
		return use(DragDrop.Selected) == props.SlotId
	end)
	local dragging = scope:Computed(function(use): boolean
		return use(DragDrop.Dragging) == props.SlotId
	end)
	-- FIX 2026-10-15: marked for selling in an open shop (DragDrop.Marked).
	local marked = scope:Computed(function(use): boolean
		return use(DragDrop.Marked)[props.SlotId] ~= nil
	end)
	local hint = scope:Computed(function(use): string?
		return if props.DropHint ~= nil then use(props.DropHint) else nil
	end)
	local usable = scope:Computed(function(use): boolean
		local i = use(item)
		return i == nil or canUse(i, use(level), use(classId))
	end)
	-- audit 2026-12-15 (handel P3): "" outside a trade, else "table" (on my side of it), "blocked" or "free"
	local tradeMark: Fusion.UsedAs<string> = ""
	if string.sub(props.SlotId, 1, 4) == "inv:" then
		local trade = State.Value({ "trade" })
		tradeMark = scope:Computed(function(use): string
			local t = use(trade)
			local i = use(item)
			if type(t) ~= "table" or not i then
				return ""
			end
			for _, offered in (t.mine and t.mine.items) or {} do
				if offered.uid == i.uid then
					return "table"
				end
			end
			return if Trade.canOffer(i) then "free" else "blocked"
		end)
	end
	-- owner 2026-12-15: the share of the rest left (0 = ready); reads the clock only while the item rests
	local rest = scope:Computed(function(use): number
		local i = use(item)
		if i == nil or type(i.cd) ~= "number" then
			return 0
		end
		return TeleportStone.restShare(i, use(RestClock.Now))
	end)
	-- R02: why it cannot be used, for the strip at the slot's bottom ("Lv 42" / "Inna klasa", "×" on a small slot)
	local otherClass = scope:Computed(function(use): { text: string, size: number }
		local text = Text.get(use, "slot.otherClass")
		local least = Theme.TextSize.Tiny - 3
		if TextMeasure.width(use, text, Theme.Fonts.BodyBold, least) > size then
			return { text = "×", size = Theme.TextSize.Tiny }
		end
		return {
			text = text,
			size = TextMeasure.fitSize(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny, least, size),
		}
	end)
	local blocked = scope:Computed(function(use): string
		local i = use(item)
		local why = if i and not props.NoReq then blocker(i, use(level), use(classId)) else nil
		if why == "level" and i then
			return Text.get(use, "hud.level", { level = ItemRoll.requiredLevel(i) })
		end
		return if why == "class" then use(otherClass).text else ""
	end)
	local hovered = scope:Value(false)
	-- R02: the state of the ring outside the slot (drop hint > selection > hover)
	local ring = scope:Computed(function(use): string?
		local h = use(hint)
		if h == "ok" or h == "bad" then
			return h
		elseif use(selected) then
			return "selected"
		end
		return if use(hovered) and use(item) ~= nil then "hover" else nil
	end)
	local ringOut = RarityGeometry.ring(size)
	local upgrade = scope:Computed(function(use): number
		local i = use(item)
		return if i then i.up else 0
	end)
	-- the marks: the caller's, else on a backpack slot UI/SlotMarks (audyt-plecak2: NewItems, ItemScore)
	local isNew = scope:Computed(function(use): boolean
		local i = use(item)
		if i == nil then
			return false
		elseif props.IsNew ~= nil then
			return use(props.IsNew) == true
		end
		return backpack and SlotMarks.isNew(use, i.uid)
	end)
	local better = scope:Computed(function(use): boolean
		local i = use(item)
		if i == nil then
			return false
		elseif props.Better ~= nil then
			return use(props.Better) == true
		end
		return backpack and SlotMarks.isUpgrade(use, i)
	end)
	local mark = math.max(12, math.floor(size * 0.3))

	local frame = scope:New("Frame")({
		Name = props.Name or props.SlotId,
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		Visible = props.Visible,
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(selected) then
				return roles.Selected
			end
			local open = use(usable) or props.NoReq
			if props.Lit then
				return if open then Theme.mix(roles.Raised, Theme.Plain, 0.16) else roles.Sunken
			end
			return if open then roles.Raised else unusableBg
		end),
		Active = true,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- R02: hover / selection / drop hint as a ring OUTSIDE the slot; the rarity frame always stays
			scope:New("Frame")({
				Name = "StateRing",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, 2 * ringOut, 1, 2 * ringOut),
				BackgroundColor3 = scope:Computed(function(use): Color3
					local state = use(ring)
					return if state == "bad" then Theme.Slot.Bad else Theme.Slot.Ok
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					local state = use(ring)
					return if state == "ok" or state == "bad" then 0.9 else 1
				end),
				Visible = scope:Computed(function(use): boolean
					return use(ring) ~= nil
				end),
				ZIndex = 0,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Corner.Small.Offset + ringOut) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						BorderStrokePosition = Enum.BorderStrokePosition.Inner,
						Thickness = Theme.RarityFrame.RingWidth,
						Color = scope:Computed(function(use): Color3
							local look = RING[use(ring) or "hover"]
							return look.color
						end),
						Transparency = scope:Computed(function(use): number
							local look = RING[use(ring) or "hover"]
							return look.transparency
						end),
					}),
				},
			}),
			-- a shop's card: lighter still behind the picture's middle (soft discs), only while it can be used
			if props.Lit then litGround(scope, usable) else nil :: any,
			-- Rarity frame (S30, W28: Components/RarityFrame)
			RarityFrame.back(scope, { Rarity = rarity, Size = size, Surface = surface }),
			RarityFrame.stroke(scope, {
				Rarity = rarity,
				Size = size,
				EmptyColor = roles.Border,
				EmptyTransparency = 0.2,
			}),
			RarityFrame.front(scope, {
				Rarity = rarity,
				Size = size,
				Surface = surface,
			}),
			-- Icon (S35): atlas layers while loaded, otherwise the glyph on its tile; mage weapons get their element.
			ItemIcon(scope, {
				Def = def,
				Element = element,
				Fallback = props.Placeholder,
				FallbackArt = props.PlaceholderArt,
				Transparency = scope:Computed(function(use): number
					if use(dragging) then
						return 0.7
					end
					return if props.Lit and not use(usable) then 0.3 else 0
				end),
			}),
			-- Rest (owner 2026-12-15): a darkening that shrinks as the rest runs out, and the minutes left in the middle
			scope:New("Frame")({
				Name = "Rest",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromScale(1, use(rest))
				end),
				Visible = scope:Computed(function(use): boolean
					return use(rest) > 0
				end),
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.35,
				ZIndex = 2,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			scope:New("TextLabel")({
				Name = "RestLeft",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(rest) > 0
				end),
				Text = scope:Computed(function(use): string
					local i = use(item)
					if use(rest) <= 0 or i == nil then
						return ""
					end
					return Text.get(use, "teleport.restSlot", {
						minutes = TeleportStone.minutesLeft(i, Fusion.peek(RestClock.Now)),
					})
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.2,
				ZIndex = 3,
			}),
			-- Stack count (S135: on a dark iron plaque, readable on every icon)
			plaque(scope, {
				Name = "Count",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -2, 1, -2),
				Color = Theme.Iron.Text,
				Text = scope:Computed(function(use): string
					local i = use(item)
					return if i and i.n > 1 then tostring(i.n) else ""
				end),
			}),
			-- Upgrade level, under it (backpack) the green ▲ of a better item (audyt-plecak2)
			scope:New("Frame")({
				Name = "TopLeft",
				Position = UDim2.fromOffset(2, 2),
				AutomaticSize = Enum.AutomaticSize.XY,
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Vertical,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 1),
					}),
					plaque(scope, {
						Name = "Upgrade",
						LayoutOrder = 1,
						AnchorPoint = Vector2.zero,
						Position = UDim2.new(),
						Color = scope:Computed(function(use): Color3
							local color = upgradeLook(use(upgrade))
							return color
						end),
						Fill = scope:Computed(function(use): Color3
							local _, fill = upgradeLook(use(upgrade))
							return fill
						end),
						FillTransparency = scope:Computed(function(use): number
							local _, _, t = upgradeLook(use(upgrade))
							return t
						end),
						Text = scope:Computed(function(use): string
							local up = use(upgrade)
							return if up > 0 then `+{up}` else ""
						end),
					}),
					-- R02: "better than worn" ▲ on a green plaque
					scope:New("TextLabel")({
						Name = "Better",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(mark, mark),
						BackgroundColor3 = Theme.Badge.Better,
						Text = UPGRADE_MARK,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Badge.BetterText,
						Visible = better,
						ZIndex = 4,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
							scope:New("UIStroke")({ Color = Theme.Shade, Thickness = 1 }),
						},
					}),
				},
			}),
			-- New since the last look (audyt-plecak2; R02 look: the spark in the top-right corner, over the padlock's corner)
			-- (2026-12-24: a picture, built only while the item is new: there are many slots)
			scope:Computed(function(use, inner: typeof(scope)): Instance?
				if not use(isNew) then
					return nil
				end
				return ArtIcon(inner, {
					Name = "New",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -1, 0, 0),
					Size = UDim2.fromOffset(mark, mark),
					Key = UiArt.hudIcon("fx_sparkle"),
					Glyph = "✽",
					GlyphColor = Theme.Badge.New,
					GlyphStroke = 0.2,
					ZIndex = 4,
					Label = {
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextStrokeColor3 = Theme.Shade,
					},
				})
			end) :: any,
			-- R02: cannot be used yet: only a red strip says so ("Lv 42" / "Inna klasa"); the picture stays bright
			-- (UI review 2026-12-27: a dark weapon under a veil could not be seen)
			scope:New("Frame")({
				Name = "Blocked",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(blocked) ~= ""
				end),
				ZIndex = 3,
				[Children] = {
					scope:New("TextLabel")({
						Name = "Req",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = UDim2.new(1, 0, 0, math.max(PLAQUE, math.floor(size * 0.24))),
						BackgroundColor3 = Theme.Badge.Req,
						BackgroundTransparency = 0.1,
						Text = blocked,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = scope:Computed(function(use): number
							local class = use(otherClass)
							return if use(blocked) == class.text then class.size else Theme.TextSize.Tiny
						end),
						TextColor3 = Theme.Badge.ReqText,
						ZIndex = 3,
						[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
				},
			}),
			-- Padlock (S20): protected from selling, dismantling and trading
			-- S119: both marks as silhouettes in the glyph colour once loaded.
			ArtIcon(scope, {
				Name = "Locked",
				Key = UiArt.hud("lock"),
				Glyph = "■",
				GlyphColor = roles.Heading,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -2, 0, 1),
				Size = UDim2.fromOffset(14, 14),
				Visible = scope:Computed(function(use): boolean
					local i = use(item)
					return i ~= nil and i.locked == true and not use(isNew)
				end),
				ZIndex = 3,
				Label = { TextScaled = true },
			}),
			-- Marked for selling (FIX 2026-10-15): gold veil, outline and a check mark, as in SelectableSlot.
			scope:New("Frame")({
				Name = "SellMark",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Brass.Bright,
				BackgroundTransparency = 0.7,
				Visible = marked,
				ZIndex = 4,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Thick }),
					scope:New("TextLabel")({
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -2, 0, 0),
						Size = UDim2.fromOffset(20, 20),
						BackgroundTransparency = 1,
						Text = "✓",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Brass.Bright,
						TextStrokeColor3 = Theme.Iron.Surface,
						TextStrokeTransparency = 0,
						ZIndex = 5,
					}),
				},
			}),
			-- Bottom-left (audyt-plecak2): the item's tier / level plaque, then the bound key
			scope:New("Frame")({
				Name = "BottomLeft",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 2, 1, -2),
				AutomaticSize = Enum.AutomaticSize.XY,
				BackgroundTransparency = 1,
				-- the requirement strip ("Lv 45") stands here on an item that cannot be used
				Visible = scope:Computed(function(use): boolean
					return use(blocked) == ""
				end),
				ZIndex = 3, -- W28: above the rarity frame
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Bottom,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 1),
					}),
					plaque(scope, {
						Name = "Badge",
						LayoutOrder = 1,
						AnchorPoint = Vector2.zero,
						Position = UDim2.new(),
						Color = Theme.Iron.Text,
						Text = scope:Computed(function(use): string
							return ItemBadge.of(use(def)) or ""
						end),
					}),
					-- Bound lock
					ArtIcon(scope, {
						Name = "Bound",
						Key = UiArt.hud("bound"),
						Glyph = "◎", -- R02: a ring of chain, not a key (a key read as "open")
						GlyphColor = roles.TextMuted,
						Size = UDim2.fromOffset(14, 14),
						Visible = scope:Computed(function(use): boolean
							local i = use(item)
							local d = use(def)
							return i ~= nil
								and i.bound
								and ((d ~= nil and d.category == "equipment") or use(tradeMark) == "blocked")
						end),
						ZIndex = 3,
						LayoutOrder = 2,
						Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
					}),
				},
			}),
			-- audit 2026-12-15 (handel P3): cannot go on the trade table (the key / padlock above stays readable)
			scope:New("Frame")({
				Name = "TradeBlocked",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = 0.45,
				Visible = scope:Computed(function(use): boolean
					return use(tradeMark) == "blocked"
				end),
				ZIndex = 2,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			-- on my side of the trade table: a green frame and the trade tag at the bottom
			scope:New("Frame")({
				Name = "OnTable",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(tradeMark) == "table"
				end),
				ZIndex = 4,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = roles.Success, Thickness = Theme.Stroke.Thick }),
					-- the trade's own mark (as on its invitation), so no word has to fit a 60-px slot
					scope:New("Frame")({
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.new(0.5, 0, 1, -1),
						Size = UDim2.fromOffset(22, 18),
						BackgroundColor3 = roles.Success,
						ZIndex = 5,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
							scope:Computed(function(use, inner: typeof(scope)): Instance?
								if use(tradeMark) ~= "table" then
									return nil
								end
								return ArtIcon(inner, {
									Key = UiArt.hudIcon("trade"),
									Glyph = "⇄",
									GlyphColor = Theme.Iron.Text,
									AnchorPoint = Vector2.new(0.5, 0.5),
									Position = UDim2.fromScale(0.5, 0.5),
									Size = UDim2.fromOffset(18, 18),
									ZIndex = 5,
									Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Caption },
								})
							end) :: any,
						},
					}),
				},
			}),
		},
	})

	local function getItem(): ItemInstance?
		return Fusion.peek(item)
	end
	DragDrop.register(scope, frame :: GuiObject, props.SlotId, getItem)
	if backpack then
		-- audyt-plecak2: hovering or touching a new item puts its dot out
		local function look()
			local i = getItem()
			if i then
				SlotMarks.seen(i.uid)
			end
		end
		local object = frame :: GuiObject
		table.insert(scope :: any, object.MouseEnter:Connect(look))
		table.insert(
			scope :: any,
			object.InputBegan:Connect(function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.Touch then
					look()
				end
			end)
		)
	end
	local ctx = props.TooltipCtx
	local getCtx: (() -> TooltipModel.Ctx?)? = nil
	if type(ctx) == "function" then
		getCtx = ctx
	elseif ctx ~= nil then
		local fixed = ctx :: TooltipModel.Ctx
		getCtx = function(): TooltipModel.Ctx?
			return fixed
		end
	elseif string.sub(props.SlotId, 1, 5) == "view:" then
		-- Look-only slots cannot be equipped / used from here: no "double click" hint.
		getCtx = function(): TooltipModel.Ctx?
			return { hints = false }
		end
	end
	ItemTooltip.attach(scope, frame :: GuiObject, getItem, props.EmptyTooltip, props.SlotId, getCtx)
	return frame
end

return ItemSlot
