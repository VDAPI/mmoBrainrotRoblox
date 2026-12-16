--!strict
-- walka-E (walka-zasoby P4): what a potion shows on the portrait's bars: a short flash of the bar it filled and
-- "+N" rising over it (UI/PotionFeedback, fired by ItemController on the server's "PotionDrunk"). An overlay laid
-- over the bars (no input, no layout); the label is reused, nothing runs between drinks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PotionFeedback = require(script.Parent.Parent.Parent.PotionFeedback)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local FLASH = 0.5 -- s of a bar's flash
local RISE = 0.9 -- s of the "+N" rising and fading
local RISE_PX = 16

export type Props = {
	Position: UDim2,
	Size: UDim2,
	HpRect: { y: number, h: number }, -- the HP bar inside the overlay (px)
	ResRect: { y: number, h: number }, -- the class resource bar
}

local function veil(scope: Scope, rect: { y: number, h: number }): Frame
	return scope:New("Frame")({
		Position = UDim2.fromOffset(0, rect.y),
		Size = UDim2.new(1, 0, 0, rect.h),
		BackgroundColor3 = Theme.Iron.Heading,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Active = false,
		ZIndex = 3,
		[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
	}) :: Frame
end

local function DrinkPop(scope: Scope, props: Props): Instance
	local hpVeil = veil(scope, props.HpRect)
	local resVeil = veil(scope, props.ResRect)
	local pop = scope:New("TextLabel")({
		Name = "DrinkNumber",
		AnchorPoint = Vector2.new(1, 1),
		Size = UDim2.fromOffset(90, 20),
		BackgroundTransparency = 1,
		Text = "",
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Iron.Success,
		TextStrokeTransparency = 0.3,
		TextTransparency = 1,
		TextXAlignment = Enum.TextXAlignment.Right,
		ZIndex = 4,
	}) :: TextLabel
	local root = scope:New("Frame")({
		Name = "DrinkPop",
		Position = props.Position,
		Size = props.Size,
		BackgroundTransparency = 1,
		Active = false,
		ZIndex = 3,
		[Children] = { hpVeil, resVeil, pop } :: { Instance },
	})
	table.insert(
		scope,
		PotionFeedback.Drunk:Connect(function(resource: string, restored: number, _auto: boolean)
			local isHp = resource == "hp"
			local target = if isHp then hpVeil else resVeil
			local rect = if isHp then props.HpRect else props.ResRect
			target.BackgroundTransparency = 0.35
			TweenService:Create(target, TweenInfo.new(FLASH, Enum.EasingStyle.Quad), { BackgroundTransparency = 1 })
				:Play()
			if restored <= 0 then
				return
			end
			pop.Text = `+{Format.number(math.floor(restored))}`
			pop.TextColor3 = if isHp
				then Theme.Iron.Success
				elseif resource == "energy" then Theme.Resource.Energy
				else Theme.Iron.Link
			pop.Position = UDim2.new(1, -4, 0, rect.y)
			pop.TextTransparency = 0
			pop.TextStrokeTransparency = 0.3
			TweenService:Create(pop, TweenInfo.new(RISE, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
				Position = UDim2.new(1, -4, 0, rect.y - RISE_PX),
				TextTransparency = 1,
				TextStrokeTransparency = 1,
			}):Play()
		end)
	)
	return root
end

return DrinkPop
