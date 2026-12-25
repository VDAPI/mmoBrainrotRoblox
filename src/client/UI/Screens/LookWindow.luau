--!strict
-- "Wygląd" (S132, DESIGN-17 §9a; window "look"): the character's face, hair, beard, extras and body changed in the
-- game. The same window as the character creator (2026-12-23, docs/zespol/kreator/okno/OKNO.md: one wooden frame, the
-- figure on the left board, Components/LookPicker on the right one) without the classes, the clothes switch and the
-- attack; Logic/LookLayout places both. On the wood under the boards: the cost (the first change is free from
-- anywhere, then gold at the barber, Logic/CharacterLook.changeCost), under it why the change is not possible
-- (CharacterLook.canChange; the server checks it again) and "Zmień wygląd" (SetCharacterLook). Opened from the
-- wardrobe and by the barber's dialog. Reads narrow state branches only.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Components.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookPicker = require(script.Parent.Parent.Components.LookPicker)
local LookPreview = require(script.Parent.Parent.Components.LookPreview)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local RectPlace = require(script.Parent.Parent.RectPlace)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Window = require(script.Parent.Parent.Components.Window)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- The server allows Npcs.INTERACT_RANGE + 4 studs (NpcService.Near); the client asks for a little less.
local NEAR_RANGE = Npcs.INTERACT_RANGE + 2
local NEAR_EVERY = 0.5
local COIN = 24

-- Next to an NPC offering the "look" service (the barber), like MountController.NearStable.
local function nearBarber(): boolean
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Npcs")
	if not root or not folder then
		return false
	end
	for _, def in Npcs.list do
		if table.find(def.services, "look") then
			local model = folder:FindFirstChild(def.id)
			if model and model:IsA("Model") then
				local offset = model:GetPivot().Position - root.Position
				if Vector3.new(offset.X, 0, offset.Z).Magnitude <= NEAR_RANGE then
					return true
				end
			end
		end
	end
	return false
end

local function LookWindow(scope: Scope): Window.Parts
	local look = State.Value({ "character", "look" })
	local lookFree = State.Value({ "character", "lookFree" })
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local classId = State.Value({ "character", "class" })
	local classOutfits = State.Value({ "account", "cosmetics", "classOutfits" })
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local dye = State.Value({ "account", "cosmetics", "equipped", "dye" })
	local avatar = State.Value({ "account", "settings", "robloxAvatar" })
	local near = scope:Value(nearBarber())
	local busy = scope:Value(false)

	local choice = scope:Value(CharacterLook.normalize(Fusion.peek(look)))
	local tab = scope:Value("face") -- the picker's tab, the preview follows it
	scope:Observer(look):onChange(function()
		choice:set(CharacterLook.normalize(Fusion.peek(look)))
	end)

	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(NEAR_EVERY)
			local now = nearBarber()
			if alive and Fusion.peek(near) ~= now then
				near:set(now)
			end
		end
	end)

	local character = scope:Computed(function(use): any
		return { look = use(look), lookFree = use(lookFree) == true, level = use(level), gold = use(gold) }
	end)
	local check = scope:Computed(function(use): { ok: boolean, err: string?, cost: number }
		local ok, err, cost = CharacterLook.canChange(use(character), use(choice), use(near))
		-- owner 2026-12-07 (look shop): a premium choice the account does not own (the picker offers to buy it)
		if ok and #CharacterLook.locked(use(choice), use(owned) or {}, use(look)) > 0 then
			ok, err = false, "look.error.locked"
		end
		return { ok = ok, err = err, cost = cost }
	end)
	local outfitId = scope:Computed(function(use): string?
		local c = use(classId)
		return CharacterLook.outfitOf(
			{ cosmetics = { classOutfits = use(classOutfits) or {}, owned = use(owned) or {} } },
			if type(c) == "string" then c else nil
		)
	end)

	local function apply()
		if not Fusion.peek(check).ok or Fusion.peek(busy) then
			return
		end
		local picked = CharacterLook.normalize(Fusion.peek(choice)) :: any
		busy:set(true)
		task.spawn(function()
			local wire = CharacterLook.toWire(picked)
			local ok, err = Net.Invoke("SetCharacterLook", table.unpack(wire, 1, wire.n))
			busy:set(false)
			if ok then
				Sounds.play("success")
			else
				NetCall.fail(err)
			end
		end)
	end

	local frame = LookPicker.frame(scope, false)
	local layout = frame.layout
	local model = LookPicker.model(scope, {
		Look = choice,
		Tab = tab,
		Keep = look,
		-- owner 2026-12-11: the body's choices are off while the Roblox avatar is worn
		BodyLocked = avatar,
	})
	frame.scene.Switch = LookPicker.sexSwitch(scope, model) -- owner 2026-12-25, at the price of the change

	-- the row on the wood: the avatar's note, the cost with the reason under it, the button
	local rowAt, rowSize = RectPlace.new(scope, function(use): LookLayout.Rect
		return use(layout).row
	end)
	local note = Text.T(scope, "look.avatarOn.short")
	local noteWidth = scope:Computed(function(use): number
		if use(avatar) ~= true then
			return 0
		end
		return TextMeasure.width(use, use(note), Theme.Fonts.Body, Theme.TextSize.Small)
	end)
	local cost = scope:Computed(function(use): string
		local price, free, hairOnly = CharacterLook.changeCost(use(character), use(choice))
		if hairOnly then
			return Text.get(use, "look.cost.barber")
		elseif free then
			return Text.get(use, "look.cost.free")
		end
		return Text.get(use, "look.cost.gold", { gold = Format.number(price) })
	end)
	local paid = scope:Computed(function(use): boolean
		local _, free, hairOnly = CharacterLook.changeCost(use(character), use(choice))
		return not free and not hairOnly
	end)
	local why = scope:Computed(function(use): string
		local err = use(check).err
		return if err then Text.get(use, err) else ""
	end)
	local function onWood(name: string, text: any, size: number, props: { [any]: any }): Instance
		local label = table.clone(props)
		label.Name = name
		label.BackgroundTransparency = 1
		label.Text = text
		label.TextSize = size
		label.TextStrokeColor3 = Theme.Shade
		label.TextStrokeTransparency = 0.5
		return scope:New("TextLabel")(label :: any)
	end
	local row = scope:New("Frame")({
		Name = "Row",
		Position = rowAt,
		Size = rowSize,
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			-- 2026-10-21 (owner: too many detailed descriptions): one short line, what the avatar hides behind the "i"
			scope:New("Frame")({
				Name = "AvatarOn",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(noteWidth) + LookLayout.K.info, 1, 0)
				end),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(avatar) == true
				end),
				[Children] = {
					onWood("Note", note, Theme.TextSize.Small, {
						Position = UDim2.fromOffset(4, 0),
						Size = UDim2.new(1, -LookLayout.K.info, 1, 0),
						FontFace = Theme.Fonts.Body,
						TextColor3 = Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					InfoTip.new(scope, {
						Text = Text.T(scope, "look.avatarOn"),
						Surface = "iron",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.new(1, -LookLayout.K.info / 2, 0.5, 0),
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Cost",
				AnchorPoint = Vector2.new(1, 0),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(layout).button + 16), 0, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					local taken = use(noteWidth)
					if taken > 0 then
						taken += LookLayout.K.info
					end
					return UDim2.new(1, -(use(layout).button + 16 + taken), 1, 0)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
					}),
					scope:New("Frame")({
						Name = "Price",
						LayoutOrder = 1,
						Size = UDim2.new(1, 0, 0, 26),
						BackgroundTransparency = 1,
						[Children] = {
							onWood("Text", cost, Theme.TextSize.Body, {
								Size = UDim2.fromScale(1, 1),
								FontFace = Theme.Fonts.BodyMedium,
								TextColor3 = Theme.Iron.Text,
								TextXAlignment = Enum.TextXAlignment.Right,
								TextTruncate = Enum.TextTruncate.AtEnd,
							}),
							-- a free change needs no coin
							scope:New("Frame")({
								Name = "Coin",
								AnchorPoint = Vector2.new(1, 0.5),
								Position = scope:Computed(function(use): UDim2
									local font, size = Theme.Fonts.BodyMedium, Theme.TextSize.Body
									return UDim2.new(1, -(TextMeasure.width(use, use(cost), font, size) + 6), 0.5, 0)
								end),
								Size = UDim2.fromOffset(COIN, COIN),
								BackgroundTransparency = 1,
								Visible = paid,
								[Children] = CurrencyIcon(scope, {
									Currency = "gold",
									Surface = "iron",
									Size = UDim2.fromScale(1, 1),
								}),
							}),
						},
					}),
					-- why "Zmień wygląd" is greyed out: the current look is a hint, the rest blocks the change (red)
					onWood("Why", why, Theme.TextSize.Small, {
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 20),
						Visible = scope:Computed(function(use): boolean
							return use(check).err ~= nil
						end),
						FontFace = Theme.Fonts.Body,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(check).err == "look.error.same"
								then Theme.Iron.TextMuted
								else Theme.Iron.Danger
						end),
						TextXAlignment = Enum.TextXAlignment.Right,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			}),
			Button(scope, {
				Name = "Apply",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(layout).button, 1, 0)
				end),
				Variant = "primary",
				Text = Text.T(scope, "look.apply"),
				Disabled = scope:Computed(function(use): boolean
					return not use(check).ok or use(busy)
				end),
				OnClick = apply,
			}),
		},
	})

	local root = scope:New("Frame")({
		Name = "LookWindow",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			frame.view.ruler,
			-- always the class look: the picked face, skin and hair show even while the avatar is on (look.avatarOn)
			LookPreview(scope, {
				Window = layout,
				Tab = tab,
				ClassId = classId,
				Look = choice,
				OutfitId = outfitId,
				Dye = dye,
			}),
			LookPicker.new(scope, { Model = model, Window = layout }) :: any,
			row,
		},
	})
	frame.view.watch(root)
	return { Content = root, Scene = frame.scene, Zoom = frame.zoom }
end

return LookWindow
