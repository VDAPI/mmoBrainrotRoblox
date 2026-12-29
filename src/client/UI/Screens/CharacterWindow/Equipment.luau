--!strict
-- The equipment round the character (DESIGN §5.1; audit przedmioty-ekwipunek P1, P2, P4, P5, owner 2026-12-15).
-- Slots are ItemSlots ("eq:<slot>"): drag items from the backpack onto them, drag them back to unequip,
-- double-click / tap twice to unequip, hover for the item tooltip. S29: while an item is dragged (or, on
-- touch, selected) the slots it fits light up green, red when level / class does not allow it (with the
-- reason below); the "Unequip" button acts on the selected slot.
-- 2026-12-15: the column's width is whatever the window gives it (Logic/GearLayout); the slots stand in two columns at
-- its edges (Logic/GearSlots: helmet, necklace, armour, gloves, ring on the left; talisman, weapon, off-hand, boots,
-- ring on the right), the own character in 3D between them (GearPreview: turned by the player only, made again after
-- an equipment change; the class emblem in a column too narrow for it), the backpack under the figure between the
-- rings. Under them the power bar: attack, armour, life (derived, the server's) and, while an item is pointed at,
-- carried or selected, what it would change (Logic/GearPower: the server's own equipment sums). An empty slot says
-- what fits the class and where it comes from; while a two-hander is worn the off-hand shows the weapon faintly with a
-- padlock. Slot size is a parameter (72 on desktop, 56 on touch).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local EquipFit = require(ReplicatedStorage.Shared.Logic.EquipFit)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearPower = require(ReplicatedStorage.Shared.Logic.GearPower)
local GearPreview = require(script.Parent.GearPreview)
local GearSlots = require(ReplicatedStorage.Shared.Logic.GearSlots)
local ItemCompare = require(ReplicatedStorage.Shared.Logic.ItemCompare)
local ItemIcon = require(script.Parent.Parent.Parent.Components.ItemIcon)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemTooltip = require(script.Parent.Parent.Parent.Components.ItemTooltip)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type ItemInstance = Types.ItemInstance

export type Props = {
	LayoutOrder: number?,
	SlotSize: number?, -- default 72
	Gap: number?, -- default 10
	Unequip: ((slot: string) -> ())?, -- shows the "Unequip" button for the selected slot
}

local SLOT = 72
local GAP = 10
local HINT_HEIGHT = 22
local POWER_HEIGHT = 52 -- the power bar: a Caption name over a Body number
local DELTA_SIZE = 15 -- the change after a number (Caption)

-- The glyph of an empty slot until its picture loads (P8: a boot, a coat, gloves instead of a skate and a kimono).
-- R02 (hud.sloty #6; HUD R02 merge): plain one-colour shapes, never emoji, all drawn by a Roblox font (tests/glyphs)
-- and none a cross (owner: no religious symbols; the sword is an upward arrow); "◎" means "bound" on a slot.
local GLYPH: { [string]: string } = {
	necklace = "▽",
	helmet = "∩",
	talisman = "☆",
	weapon = "↑",
	armor = "■",
	offhand = "◊",
	ring1 = "○",
	ring2 = "○",
	gloves = "∏",
	backpack = "▣",
	boots = "∟",
}

-- The power bar's numbers: the label key, its glyph and the GearPower field.
local POWER: { { key: string, glyph: string, art: string, field: string } } = {
	{ key = "power.attack", glyph = "▲", art = UiArt.hudIcon("attack"), field = "attack" },
	{ key = "power.armor", glyph = "⬢", art = UiArt.hudIcon("it_armor"), field = "armor" },
	{ key = "power.hp", glyph = "●", art = UiArt.hudIcon("heart"), field = "hp" },
}

-- Item behind a slot id ("inv:N" / "eq:<slot>"), for the drag highlight.
local function itemAt(slotId: string?, inventory: any, equipment: any): ItemInstance?
	if not slotId then
		return nil
	end
	local kind, rest = string.match(slotId, "^(%a+):(.+)$")
	if kind == "inv" and type(inventory) == "table" then
		return inventory[rest]
	elseif kind == "eq" and type(equipment) == "table" then
		return equipment[rest]
	end
	return nil
end

local function isTwoHanded(item: ItemInstance?): boolean
	local weapon = if item then ItemRoll.itemStats(item).weapon else nil
	return weapon ~= nil and weapon.twoHanded
end

local function Equipment(scope: Scope, props: Props): Instance
	local slot = props.SlotSize or SLOT
	local gap = props.Gap or GAP
	local step = slot + gap
	local equipment = State.Value({ "character", "equipment" })
	local inventory = State.Value({ "character", "inventory" })
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local stats = State.Value({ "character", "stats" })
	local path = State.Value({ "character", "path" })
	local derived = State.Value({ "derived" })

	-- What is being moved: the dragged slot, or on touch the selected one (tap item, then tap slot).
	local source = scope:Computed(function(use): string?
		local dragging = use(DragDrop.Dragging)
		if dragging then
			return dragging
		end
		return if use(Device.Touch) then use(DragDrop.Selected) else nil
	end)
	local moving = scope:Computed(function(use): ItemInstance?
		return itemAt(use(source), use(inventory), use(equipment))
	end)
	local function fitFor(use: Fusion.Use, slotId: string): (string?, string?, number?)
		local item = use(moving)
		local from = use(source)
		if not item or not from or from == `eq:{slotId}` then
			return nil, nil, nil
		end
		if string.sub(from, 1, 3) == "eq:" then
			-- Only the rings move between equipment slots.
			local fromSlot = string.sub(from, 4)
			if EquipFit.group(fromSlot) == "ring" and EquipFit.group(slotId) == "ring" then
				return "ok", nil, nil
			end
			return nil, nil, nil
		end
		if not EquipFit.matchesSlot(item, slotId) then
			return nil, nil, nil
		end
		local eq = use(equipment)
		local ok, reason, required = EquipFit.check(item, slotId, {
			level = use(level) or 1,
			class = use(classId) or "",
			equipment = if type(eq) == "table" then eq else nil,
		})
		return if ok then "ok" else "bad", reason, required
	end

	-- Owner 2026-12-29: a backpack item let go anywhere on the character goes on by itself: while one that has a slot is
	-- carried the whole part lights up, and of the two rings only the one it would go to.
	local goes = scope:Computed(function(use): string?
		local item = use(moving)
		local from = use(source)
		local eq = use(equipment)
		if not item or not from or string.sub(from, 1, 4) ~= "inv:" or type(eq) ~= "table" then
			return nil
		end
		local context =
			ItemScore.contextFor({ class = use(classId), level = use(level), path = use(path), equipment = eq })
		return ItemCompare.dropSlot(item, nil, eq, context)
	end)

	-- P5: the two-hander that holds the off-hand slot (nil while the hand is free)
	local holdingBoth = scope:Computed(function(use): ItemInstance?
		local eq = use(equipment)
		local weapon = if type(eq) == "table" then eq.weapon else nil
		return if isTwoHanded(weapon) then weapon else nil
	end)

	-- P4: an empty slot's hint: "Broń · Miecz, Topór, Buława…" and where such items come from
	local function emptyHint(slotId: string): Fusion.Computed<string>
		return scope:Computed(function(use): string
			local label = Text.get(use, `slot.{slotId}`)
			local c = use(classId)
			local names = GearSlots.namesLine(slotId, if type(c) == "string" then c else nil, label, function(kind)
				return Text.get(use, `itemBase.{kind}`)
			end)
			local head = if names ~= "" then Text.get(use, "equip.slotHint", { slot = label, names = names }) else label
			return `{head}\n{Text.get(use, GearSlots.fromKey(slotId))}`
		end)
	end

	local function slotAt(slotId: string, position: UDim2, visible: Fusion.UsedAs<boolean>?): Instance
		return ItemSlot(scope, {
			SlotId = `eq:{slotId}`,
			Size = slot,
			Placeholder = GLYPH[slotId],
			PlaceholderArt = UiArt.slot(slotId), -- S119: the empty slot silhouette once loaded
			Position = position,
			Visible = visible,
			Item = scope:Computed(function(use): ItemInstance?
				local eq = use(equipment)
				return if type(eq) == "table" then eq[slotId] else nil
			end),
			EmptyTooltip = emptyHint(slotId),
			DropHint = scope:Computed(function(use): string?
				local hint = fitFor(use, slotId)
				local to = use(goes)
				return if to and to ~= slotId then nil else hint
			end),
		})
	end

	local slots: { Instance } = {}
	local offhandAt = UDim2.new()
	for row, id in GearSlots.LEFT do
		table.insert(slots, slotAt(id, UDim2.fromOffset(0, (row - 1) * step)))
	end
	for row, id in GearSlots.RIGHT do
		local at = UDim2.new(1, -slot, 0, (row - 1) * step)
		if id == "offhand" then
			offhandAt = at
			local free = scope:Computed(function(use): boolean
				return use(holdingBoth) == nil
			end)
			table.insert(slots, slotAt(id, at, free))
		else
			table.insert(slots, slotAt(id, at))
		end
	end
	-- the backpack under the figure, between the rings
	table.insert(slots, slotAt(GearSlots.BOTTOM, UDim2.new(0.5, -slot / 2, 0, (GearSlots.ROWS - 1) * step)))

	-- P5: the off-hand held by a two-hander: the weapon faintly, a padlock, and why in its tooltip
	local locked = scope:New("Frame")({
		Name = "OffhandLocked",
		Position = offhandAt,
		Size = UDim2.fromOffset(slot, slot),
		BackgroundColor3 = Theme.Paper.Raised,
		Active = true,
		Visible = scope:Computed(function(use): boolean
			return use(holdingBoth) ~= nil
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Transparency = 0.2 }),
			ItemIcon(scope, {
				Def = scope:Computed(function(use): Items.ItemDef?
					local weapon = use(holdingBoth)
					return if weapon then Items.get(weapon.id) else nil
				end),
				Transparency = 0.75,
			}),
			ArtIcon(scope, {
				Name = "Padlock",
				Key = UiArt.hud("lock"),
				Glyph = "■",
				GlyphColor = Theme.Paper.Heading,
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -3, 1, -3),
				Size = UDim2.fromOffset(math.floor(slot * 0.3), math.floor(slot * 0.3)),
				ZIndex = 3,
				Label = { TextScaled = true },
			}),
		},
	}) :: GuiObject
	Tooltip.attach(scope, locked, Text.T(scope, "slot.offhand"), Text.T(scope, "equip.offhand.locked"))

	-- Why the dragged item does not fit (first matching slot that refuses it).
	local hintText = scope:Computed(function(use): string
		if not use(moving) then
			return ""
		end
		for _, list in { GearSlots.LEFT, GearSlots.RIGHT, { GearSlots.BOTTOM } } do
			for _, id in list do
				local state, reason, required = fitFor(use, id)
				if state == "ok" then
					return ""
				elseif state == "bad" and reason then
					if reason == "level" then
						-- owner 2026-12-09: the hint names the level needed and the player's own
						return Text.get(use, "equip.hint.level", { level = required or 0, have = use(level) or 1 })
					end
					local key, args = EquipFit.messageKey(reason, required)
					return Text.get(use, key, args)
				end
			end
		end
		return ""
	end)

	-- P2: the item whose change the power bar shows: the one carried (or selected on touch), else the one pointed at
	local change = scope:Computed(function(use): GearPower.Power?
		local eq = use(equipment)
		local d = use(derived)
		local c = use(classId)
		local s = use(stats)
		if type(eq) ~= "table" or type(d) ~= "table" or type(c) ~= "string" or type(s) ~= "table" then
			return nil
		end
		local input: GearPower.Input = {
			level = use(level) or 1,
			stats = s,
			classId = c,
			mods = d.mods,
			worn = eq,
		}
		local from = use(source)
		local carried = use(moving)
		local after: { [string]: ItemInstance }? = nil
		if carried and from and string.sub(from, 1, 3) == "eq:" then
			-- a worn item carried off: what taking it off changes
			after = GearPower.without(eq, string.sub(from, 4))
		else
			local item = carried or use(ItemTooltip.Shown)
			if item then
				local context =
					ItemScore.contextFor({ class = c, level = use(level), path = use(path), equipment = eq })
				after = GearPower.after(item, eq, context)
			end
		end
		return if after then GearPower.change(input, after) else nil
	end)

	local success = Theme.hex(Theme.Paper.Success)
	local danger = Theme.hex(Theme.Paper.Danger)
	local tiles: { Instance } = {}
	for index, entry in POWER do
		local value = scope:Computed(function(use): string
			local d = use(derived)
			local c = use(classId)
			local key = if entry.field == "attack"
				then GearPower.attackKey(if type(c) == "string" then c else "")
				elseif entry.field == "armor" then "armor"
				else "maxHp"
			local v = if type(d) == "table" and type(d.values) == "table" then d.values[key] or 0 else 0
			local text = Format.number(math.floor(v + 0.5))
			local diff = use(change)
			local delta: number = if diff then (diff :: any)[entry.field] else 0
			if delta > 0 then
				return `{text} <font color="{success}" size="{DELTA_SIZE}">+{Format.number(delta)}</font>`
			elseif delta < 0 then
				return `{text} <font color="{danger}" size="{DELTA_SIZE}">−{Format.number(-delta)}</font>`
			end
			return text
		end)
		table.insert(
			tiles,
			scope:New("Frame")({
				Name = entry.field,
				LayoutOrder = index,
				Size = UDim2.new(1 / #POWER, -math.ceil(gap * (#POWER - 1) / #POWER), 1, 0),
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Paper.Rule, Transparency = 0.3 }),
					LeadIcon(
						scope,
						scope:New("TextLabel")({
							Name = "Label",
							Position = UDim2.fromOffset(0, 4),
							Size = UDim2.new(1, 0, 0, 18),
							BackgroundTransparency = 1,
							Text = scope:Computed(function(use): string
								return Text.get(use, entry.key)
							end),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.Paper.TextMuted,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						{ Key = entry.art, Glyph = entry.glyph, Color = Theme.Paper.TextMuted, Gap = 3 }
					),
					scope:New("TextLabel")({
						Name = "Value",
						Position = UDim2.fromOffset(0, 22),
						Size = UDim2.new(1, 0, 0, 28),
						BackgroundTransparency = 1,
						RichText = true,
						Text = value,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			})
		)
	end

	local selectedSlot = scope:Computed(function(use): string?
		local selected = use(DragDrop.Selected)
		local id = selected and string.match(selected, "^eq:(.+)$")
		if not id or id == "backpack" then
			return nil
		end
		local eq = use(equipment)
		return if type(eq) == "table" and eq[id] then id else nil
	end)

	local gridHeight = GearSlots.ROWS * slot + (GearSlots.ROWS - 1) * gap
	local powerTop = gridHeight + gap
	-- PC: the change, the reason it does not fit and "Unequip" take turns in one row (the character card beside it holds
	-- the numbers), so the sets under it stay in sight; touch: one under another, the numbers always shown
	local touch = Fusion.peek(Device.Touch) == true
	local hintTop = if touch then powerTop + POWER_HEIGHT + 2 else powerTop
	local unequipTop = if touch then hintTop + HINT_HEIGHT else powerTop
	local unequipHeight = if props.Unequip and touch then Theme.Size.ButtonHeightSmall else 0
	local height = powerTop + POWER_HEIGHT + (if touch then 2 + HINT_HEIGHT + unequipHeight else 0)

	local part = scope:New("Frame")({
		Name = "DropPart",
		Position = UDim2.fromOffset(-4, -4),
		Size = UDim2.new(1, 8, 0, gridHeight + 8),
		BackgroundColor3 = Theme.Paper.Success,
		BackgroundTransparency = 0.93,
		ZIndex = 0,
		Visible = scope:Computed(function(use): boolean
			return use(goes) ~= nil
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Success, Transparency = 0.45 }),
		},
	})

	local root = scope:New("Frame")({
		Name = "Equipment",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundTransparency = 1,
		[Children] = {
			part,
			-- P1: the character between the slot columns, four rows high (the backpack stands under it)
			GearPreview(scope, {
				Position = UDim2.fromOffset(step, 0),
				Size = UDim2.new(1, -2 * step, 0, (GearSlots.ROWS - 1) * step - gap),
			}),
			slots :: any,
			locked,
			scope:New("Frame")({
				Name = "Power",
				Position = UDim2.fromOffset(0, powerTop),
				Size = UDim2.new(1, 0, 0, POWER_HEIGHT),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return touch or (use(change) ~= nil and use(hintText) == "" and use(selectedSlot) == nil)
				end),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, gap),
					}),
					tiles :: any,
				},
			}),
			scope:New("TextLabel")({
				Name = "FitHint",
				Position = UDim2.fromOffset(0, hintTop),
				Size = UDim2.new(1, 0, 0, HINT_HEIGHT - 2),
				BackgroundTransparency = 1,
				Text = hintText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Danger,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			if props.Unequip
				then Button(scope, {
					Name = "Unequip",
					Position = UDim2.fromOffset(0, unequipTop),
					Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeightSmall),
					Text = Text.T(scope, "inventory.action.unequip"),
					TextSize = Theme.TextSize.Small,
					Visible = scope:Computed(function(use): boolean
						return use(selectedSlot) ~= nil
					end),
					OnClick = function()
						local id = Fusion.peek(selectedSlot)
						local unequip = props.Unequip
						if id and unequip then
							DragDrop.Clear()
							unequip(id)
						end
					end,
				})
				else nil :: any,
		},
	}) :: Frame
	DragDrop.registerArea(scope, root, "eq:*")
	return root
end

return Equipment
