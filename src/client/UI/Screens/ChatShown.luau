--!strict
-- "Shown in chat" window (audit czat R01 P3, owner 2026-12-15): the last items players showed in the chat
-- (UI/ChatLink.Recent, newest first), opened from the 🔍 button by the chat (Hud/ChatDock). A chat line cannot be
-- clicked, so the item's full tooltip is here: every row has a look-only item slot ("view:chat:N", the item tooltip on
-- hover or tap), the name in its rarity colour and who showed it how long ago.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ChatLink = require(script.Parent.Parent.ChatLink)
local EmptyState = require(script.Parent.Parent.Components.EmptyState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local ListRow = require(script.Parent.Parent.Components.ListRow)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local SLOT = 48

local function ago(at: number): string
	local seconds = math.max(0, os.clock() - at)
	return if seconds < 60 then "<1 min" else `{math.floor(seconds / 60)} min`
end

local function ChatShown(scope: Scope): Fusion.Child
	local empty = EmptyState(scope, {
		Key = UiArt.hudIcon("chat"),
		Text = Text.T(scope, "chat.shown.empty"),
		Hint = Text.T(scope, "chat.shown.hint"),
		Visible = scope:Computed(function(use): boolean
			return #use(ChatLink.Recent) == 0
		end),
	})
	local rowsList = scope:New("ScrollingFrame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:Computed(function(use, s: Scope): { Instance }
				local list = use(ChatLink.Recent)
				local rows = {}
				for i, entry in list do
					local item = entry.item
					local name = ItemText.get(use, item.id, item.up, item.el)
					local colour = Theme.hex(ItemText.rarityName(item.rarity, "paper"))
					table.insert(
						rows,
						ListRow(s, {
							LayoutOrder = i,
							Index = i,
							Tall = true,
							RichText = true,
							Inset = SLOT + Theme.Padding.Medium,
							Text = `<font color="{colour}">{name}</font>`,
							Sub = Text.get(use, "chat.shown.sub", { name = entry.name, time = ago(entry.at) }),
							[Children] = {
								ItemSlot(s, {
									SlotId = `view:chat:{i}`,
									Item = item,
									Size = SLOT,
									Position = UDim2.new(0, Theme.Padding.Small, 0.5, -SLOT / 2),
								}),
							},
						})
					)
				end
				return rows
			end) :: any,
		},
	})
	return { empty, rowsList }
end

return ChatShown
