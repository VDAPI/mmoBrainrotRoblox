--!strict
-- How one outcome of a Dragon Shop chest (Logic/Chests.Outcome) looks in the interface: its name, what kind of thing it
-- is and its picture. Shared by the chest's contents (Screens/PremiumShop/Chests) and its opening (UI/ChestReveal).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Components.ArtIcon)
local ChestLogic = require(ReplicatedStorage.Shared.Logic.Chests)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Components.CurrencyIcon)
local DyeLook = require(script.Parent.DyeLook)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local Products = require(ReplicatedStorage.Shared.Data.Products)
local State = require(script.Parent.State)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

type Scope = Fusion.Scope<typeof(Fusion)>

local ChestOutcome = {}

function ChestOutcome.name(scope: Scope, outcome: ChestLogic.Outcome): Fusion.UsedAs<string>
	if outcome.kind == "cosmetic" then
		local def = Cosmetics.get(outcome.id)
		return if def then Text.T(scope, def.nameKey) else outcome.id
	end
	local entry = Products.getShop(outcome.id)
	if not entry then
		return outcome.id
	end
	local itemId = entry.itemId
	if entry.kind == "item" and itemId then
		if (entry.n or 1) > 1 then
			return Text.T(scope, `premium.{itemId}.pack`, { n = entry.n })
		end
		return scope:Computed(function(use): string
			return ItemText.get(use, itemId)
		end)
	elseif entry.kind == "gold" then
		local level = State.Value({ "character", "level" })
		return scope:Computed(function(use): string
			local lvl = use(level)
			return Text.get(use, "premium.chest.gold", {
				n = Format.number(Premium.goldOf(entry, if type(lvl) == "number" then lvl else 1)),
			})
		end)
	end
	return Text.T(scope, `premium.{entry.key}`)
end

function ChestOutcome.kindText(scope: Scope, outcome: ChestLogic.Outcome): Fusion.UsedAs<string>
	local def = if outcome.kind == "cosmetic" then Cosmetics.get(outcome.id) else nil
	if def then
		return Text.T(scope, `premium.chest.kind.{def.kind}`)
	end
	-- its clock starts at once: say so
	local entry = Products.getShop(outcome.id)
	return if entry and entry.kind == "autoPotion" then Text.T(scope, "premium.chest.running") else ""
end

-- The picture alone, centred in its parent, `size` px.
function ChestOutcome.icon(scope: Scope, outcome: ChestLogic.Outcome, size: number): Instance
	local centre = Vector2.new(0.5, 0.5)
	local middle = UDim2.fromScale(0.5, 0.5)
	local side = UDim2.fromOffset(size, size)
	if outcome.kind == "cosmetic" then
		local def = Cosmetics.get(outcome.id)
		if def then
			local icon = DyeLook.icon(scope, def, size) :: Frame
			icon.AnchorPoint = centre
			icon.Position = middle
			return icon
		end
	end
	local entry = Products.getShop(outcome.id)
	local item = if entry and entry.itemId then Items.get(entry.itemId) else nil
	if item then
		return ItemIcon(scope, { Def = item, AnchorPoint = centre, Position = middle, Size = side })
	elseif entry and entry.kind == "gold" then
		return CurrencyIcon(scope, { Currency = "gold", AnchorPoint = centre, Position = middle, Size = side })
	end
	return ArtIcon(scope, {
		Key = if entry then UiArt.shop(entry.kind) else nil,
		Glyph = "◎",
		GlyphColor = Theme.Paper.Heading,
		AnchorPoint = centre,
		Position = middle,
		Size = side,
		Label = { TextScaled = true, FontFace = Theme.Fonts.Body },
	})
end

return ChestOutcome
