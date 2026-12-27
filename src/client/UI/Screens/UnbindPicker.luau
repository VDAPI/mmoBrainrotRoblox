--!strict
-- Scroll of Unbinding: pick one of your bound items (backpack or equipped) to unbind it. UI review 2 (2026-12-27): a
-- click only picks; "Rozwiąż" in the footer uses the scroll (it used to go on the first click).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Binding = require(ReplicatedStorage.Shared.Logic.Binding)
local Button = require(script.Parent.Parent.Components.Button)
local EmptyState = require(script.Parent.Parent.Components.EmptyState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Net = require(ReplicatedStorage.Shared.Net)
local SelectableSlot = require(script.Parent.Parent.Components.SelectableSlot)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Window = require(script.Parent.Parent.Components.Window)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Pick = { location: string, key: string, item: Types.ItemInstance }

local BUTTON = 200
local LINE = 40

local function UnbindPicker(scope: Scope, close: () -> ()): Window.Parts
	local inventory = State.Value({ "character", "inventory" })
	local equipment = State.Value({ "character", "equipment" })

	local picked = scope:Value(nil :: Pick?)
	local busy = scope:Value(false)
	local count = scope:Value(0)

	local slots = scope:Computed(function(use, s: Scope): { Instance }
		local list = {}
		local order = 0
		local function add(location: string, key: string, item: Types.ItemInstance)
			order += 1
			table.insert(
				list,
				SelectableSlot(s, {
					Id = `unbind:{location}:{key}`,
					LayoutOrder = order,
					Item = item,
					Selected = s:Computed(function(use2): boolean
						local now = use2(picked)
						return now ~= nil and now.location == location and now.key == key
					end),
					OnToggle = function()
						picked:set({ location = location, key = key, item = item })
					end,
				})
			)
		end
		for slot, item in use(equipment) or {} do
			local def = Items.get(item.id)
			if Binding.canUnbind(item) and slot ~= "backpack" and def and def.category == "equipment" then
				add("eq", slot, item)
			end
		end
		for key, item in use(inventory) or {} do
			local def = Items.get(item.id)
			if Binding.canUnbind(item) and def and def.category == "equipment" then
				add("inv", key, item)
			end
		end
		count:set(#list)
		return list
	end)
	local empty = scope:Computed(function(use): boolean
		return use(count) == 0
	end)

	local function unbind()
		local pick = Fusion.peek(picked)
		if not pick or Fusion.peek(busy) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("UnbindItem", pick.location, pick.key)
			if ok then
				Sounds.play("craft")
				Toast.push(
					Text.now("scroll.unbind.done", { name = ItemText.name(pick.item.id, pick.item.up, pick.item.el) }),
					"success"
				)
				close()
			else
				busy:set(false)
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	return {
		Content = {
			InfoLine.new(scope, {
				Size = UDim2.new(1, 0, 0, LINE - 8),
				Visible = scope:Computed(function(use): boolean
					return not use(empty)
				end),
				Text = Text.T(scope, "scroll.unbind.pick"),
				Info = Text.T(scope, "scroll.unbind.pick_info"),
				TextSize = Theme.TextSize.Body,
			}),
			EmptyState(scope, {
				Key = UiArt.hud("bound"),
				Text = Text.T(scope, "scroll.unbind.none"),
				Hint = Text.T(scope, "scroll.unbind.locked"),
				Visible = empty,
			}),
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, LINE),
				Size = UDim2.new(1, 0, 1, -LINE),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.fromOffset(64, 64),
						CellPadding = UDim2.fromOffset(Theme.Padding.Small, Theme.Padding.Small),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					-- room for the picked slot's ring
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.RarityFrame.Ring),
						PaddingTop = UDim.new(0, Theme.RarityFrame.Ring),
						PaddingBottom = UDim.new(0, Theme.RarityFrame.Ring),
					}),
					slots :: any,
				},
			}),
		},
		Footer = {
			scope:New("TextLabel")({
				Name = "Cost",
				LayoutOrder = 1,
				Size = UDim2.new(1, -(BUTTON + Theme.Padding.Small), 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local pick = use(picked)
					return if pick
						then Text.get(use, "scroll.unbind.cost", {
							name = ItemText.get(use, pick.item.id, pick.item.up, pick.item.el),
						})
						else ""
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			Button(scope, {
				Name = "Unbind",
				LayoutOrder = 2,
				Size = UDim2.new(0, BUTTON, 1, 0),
				Variant = "primary",
				Text = Text.T(scope, "scroll.unbind.go"),
				Disabled = scope:Computed(function(use): boolean
					return use(picked) == nil or use(busy)
				end),
				OnClick = unbind,
			}),
		},
	}
end

return UnbindPicker
