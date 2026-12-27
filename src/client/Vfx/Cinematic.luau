--!strict
-- The cinematic overlay of the boss gates and the boss's arrival (owner 2026-12-13, "bardziej wow"): black letterbox
-- bars that slide in from the top and the bottom, and the boss's title card (its name big in the display font between
-- two lines of light that grow from the centre, a soft glow of the boss's colour behind it, the epithet and a short
-- line under it), in its own ScreenGui over the HUD and under the loading screen. Plain instances and tweens; nothing
-- here takes input (Active false), so the player keeps walking and clicking through it, except the "Skip" button of a
-- phone (lochy R01, skipButton).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Theme = require(script.Parent.Parent.UI.Theme)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local Cinematic = {}

local DISPLAY_ORDER = 30 -- over the HUD layers (Toasts 20), under the loading screen (100)

local gui: ScreenGui? = nil
local barsDepth = 0 -- callers holding the bars
local top: Frame? = nil
local bottom: Frame? = nil
local card: Frame? = nil
local hintLabel: TextLabel? = nil
local skip: TextButton? = nil

local function screen(): ScreenGui
	if gui and gui.Parent then
		return gui
	end
	local made = Instance.new("ScreenGui")
	made.Name = "VaelthornCinematic"
	made.DisplayOrder = DISPLAY_ORDER
	made.IgnoreGuiInset = true
	made.ResetOnSpawn = false
	made.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	made.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = made
	return made
end

local function bar(name: string, anchorY: number): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.AnchorPoint = Vector2.new(0.5, anchorY)
	f.Position = UDim2.fromScale(0.5, anchorY)
	f.Size = UDim2.fromScale(1, 0)
	f.BackgroundColor3 = Color3.new(0, 0, 0)
	f.BorderSizePixel = 0
	f.Active = false
	f.Parent = screen()
	return f
end

local function tween(instance: Instance, seconds: number, goal: { [string]: any }, style: Enum.EasingStyle?)
	local t = TweenService:Create(
		instance,
		TweenInfo.new(seconds, style or Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		goal
	)
	t:Play()
	return t
end

-- Slides the letterbox bars in (`depth` share of the screen's height each) and returns the function that lets go of
-- them; they slide out when every holder let go.
function Cinematic.bars(depth: number): () -> ()
	barsDepth += 1
	if not top or not top.Parent then
		top = bar("BarTop", 0)
		bottom = bar("BarBottom", 1)
	end
	tween(top :: Frame, 0.45, { Size = UDim2.fromScale(1, depth) })
	tween(bottom :: Frame, 0.45, { Size = UDim2.fromScale(1, depth) })
	local released = false
	return function()
		if released then
			return
		end
		released = true
		barsDepth -= 1
		if barsDepth <= 0 then
			barsDepth = 0
			if top then
				tween(top, 0.5, { Size = UDim2.fromScale(1, 0) })
			end
			if bottom then
				tween(bottom, 0.5, { Size = UDim2.fromScale(1, 0) })
			end
		end
	end
end

export type TitleOpts = {
	name: string, -- the boss's name (shown big)
	epithet: string?, -- under it ("Wódz Goblinów")
	line: string?, -- a short line under that (level, tagline)
	color: Color3, -- the lines and the glow
	text: Color3?, -- the name's colour (default the brass of the HUD's titles)
	seconds: number,
	y: number?, -- the card's centre (share of the screen's height, default 0.5)
	big: boolean?, -- the arrival's size (default: the gate's reveal, smaller)
	small: boolean?, -- lochy R01: the arrival's small card at the top, under the boss's bar (no flight)
}

local function label(parent: Instance, text: string, y: number, height: number, font: Font, color: Color3): TextLabel
	local t = Instance.new("TextLabel")
	t.AnchorPoint = Vector2.new(0.5, 0.5)
	t.Position = UDim2.fromScale(0.5, y)
	t.Size = UDim2.fromScale(1, height)
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextScaled = true
	t.FontFace = font
	t.TextColor3 = color
	t.TextStrokeColor3 = Color3.new(0, 0, 0)
	t.TextStrokeTransparency = 0.35
	t.TextTransparency = 1
	t.TextStrokeTransparency = 1
	t.Active = false
	t.Parent = parent
	return t
end

-- Shows the title card for `opts.seconds` (a newer card replaces the old one at once).
function Cinematic.title(opts: TitleOpts)
	if card then
		card:Destroy()
		card = nil
	end
	local big = opts.big == true
	local small = not big and opts.small == true
	local frame = Instance.new("Frame")
	frame.Name = "TitleCard"
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, opts.y or 0.5)
	frame.Size = if big
		then UDim2.fromScale(0.8, 0.3)
		elseif small then UDim2.fromScale(0.42, 0.12)
		else UDim2.fromScale(0.62, 0.22)
	frame.BackgroundTransparency = 1
	frame.Active = false
	frame.Parent = screen()
	card = frame
	local scale = Instance.new("UIScale")
	scale.Scale = if small then 1.06 else 1.18
	scale.Parent = frame
	-- the glow behind the name
	local glowId = VfxTextures.idOf("glow")
	local glow: ImageLabel? = nil
	if glowId and glowId ~= "" then
		local g = Instance.new("ImageLabel")
		g.Name = "Glow"
		g.AnchorPoint = Vector2.new(0.5, 0.5)
		g.Position = UDim2.fromScale(0.5, 0.36)
		g.Size = UDim2.fromScale(1.1, 1.3)
		g.BackgroundTransparency = 1
		g.Image = glowId
		g.ImageColor3 = opts.color
		g.ImageTransparency = 1
		g.ZIndex = 0
		g.Parent = frame
		glow = g
	end
	local name = label(frame, opts.name, 0.36, 0.5, Theme.Fonts.Display, opts.text or Theme.Brass.Bright)
	name.ZIndex = 2
	local nameLimit = Instance.new("UITextSizeConstraint")
	nameLimit.MaxTextSize = if big then 96 elseif small then 40 else 64
	nameLimit.Parent = name
	-- the lines of light from the centre, over and under the name
	local lines: { Frame } = {}
	for _, y in { 0.08, 0.66 } do
		local l = Instance.new("Frame")
		l.AnchorPoint = Vector2.new(0.5, 0.5)
		l.Position = UDim2.fromScale(0.5, y)
		l.Size = UDim2.fromOffset(0, 2)
		l.BackgroundColor3 = opts.color
		l.BorderSizePixel = 0
		l.Active = false
		l.ZIndex = 1
		local fade = Instance.new("UIGradient")
		fade.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.5, 0),
			NumberSequenceKeypoint.new(1, 1),
		})
		fade.Parent = l
		l.Parent = frame
		table.insert(lines, l)
	end
	local subs: { TextLabel } = {}
	if opts.epithet then
		local e =
			label(frame, opts.epithet, 0.78, 0.17, Theme.Fonts.Display, opts.color:Lerp(Color3.new(1, 1, 1), 0.55))
		local limit = Instance.new("UITextSizeConstraint")
		limit.MaxTextSize = if big then 34 elseif small then 20 else 26
		limit.Parent = e
		table.insert(subs, e)
	end
	if opts.line then
		local l = label(frame, opts.line, 0.95, 0.12, Theme.Fonts.BodyBold, Theme.Iron.Text)
		local limit = Instance.new("UITextSizeConstraint")
		limit.MaxTextSize = if big then 22 elseif small then 16 else 18
		limit.Parent = l
		table.insert(subs, l)
	end
	-- in: the name lands from a bigger size, the lines grow, then the epithet and the line
	tween(scale, 0.7, { Scale = 1 }, Enum.EasingStyle.Back)
	tween(name, 0.35, { TextTransparency = 0, TextStrokeTransparency = 0.35 })
	if glow then
		tween(glow, 0.6, { ImageTransparency = 0.55 })
	end
	for _, l in lines do
		tween(l, 0.8, { Size = UDim2.new(0.9, 0, 0, 2) }, Enum.EasingStyle.Quint)
	end
	task.delay(0.35, function()
		for _, s in subs do
			if s.Parent then
				tween(s, 0.45, { TextTransparency = 0, TextStrokeTransparency = 0.4 })
			end
		end
	end)
	-- out: everything fades and the card drifts up a little
	task.delay(math.max(1, opts.seconds - 0.7), function()
		if card ~= frame then
			return
		end
		tween(frame, 0.7, { Position = UDim2.fromScale(0.5, (opts.y or 0.5) - 0.02) })
		tween(name, 0.6, { TextTransparency = 1, TextStrokeTransparency = 1 })
		for _, s in subs do
			tween(s, 0.5, { TextTransparency = 1, TextStrokeTransparency = 1 })
		end
		for _, l in lines do
			tween(l, 0.6, { BackgroundTransparency = 1 })
		end
		if glow then
			tween(glow, 0.6, { ImageTransparency = 1 })
		end
		task.delay(0.75, function()
			if card == frame then
				card = nil
			end
			frame:Destroy()
		end)
	end)
end

-- Takes the title card away at once (the death screen comes).
function Cinematic.clearTitle()
	if card then
		card:Destroy()
		card = nil
	end
end

-- A small line at the bottom (in the lower bar), e.g. how to skip; nil hides it.
function Cinematic.hint(text: string?)
	if not text then
		if hintLabel then
			tween(hintLabel, 0.3, { TextTransparency = 1 })
		end
		return
	end
	if not hintLabel or not hintLabel.Parent then
		local t = Instance.new("TextLabel")
		t.Name = "Hint"
		t.AnchorPoint = Vector2.new(0.5, 1)
		t.Position = UDim2.new(0.5, 0, 1, -14)
		t.Size = UDim2.new(0.6, 0, 0, 22)
		t.BackgroundTransparency = 1
		t.TextScaled = true
		t.FontFace = Theme.Fonts.Body
		t.TextColor3 = Theme.Iron.TextMuted
		t.TextTransparency = 1
		t.ZIndex = 5
		t.Active = false
		t.Parent = screen()
		hintLabel = t
	end
	local h = hintLabel :: TextLabel
	h.Text = text
	tween(h, 0.4, { TextTransparency = 0.2 })
end

-- Lochy R01 (audit "bramy" P9): a "Skip ▸" button at the bottom right for a phone (moving the joystick no longer
-- skips the scene); `onSkip` runs once on a tap. nil removes it.
function Cinematic.skipButton(text: string?, onSkip: (() -> ())?)
	if skip then
		skip:Destroy()
		skip = nil
	end
	if not text then
		return
	end
	local b = Instance.new("TextButton")
	b.Name = "Skip"
	b.AnchorPoint = Vector2.new(1, 1)
	b.Position = UDim2.new(1, -24, 1, -24)
	b.Size = UDim2.fromOffset(132, 48)
	b.BackgroundColor3 = Theme.Iron.Surface
	b.BackgroundTransparency = 0.25
	b.AutoButtonColor = true
	b.Text = text
	b.TextSize = 22
	b.FontFace = Theme.Fonts.BodyBold
	b.TextColor3 = Theme.Iron.Text
	b.ZIndex = 6
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 8)
	corner.Parent = b
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.Brass.Frame
	stroke.Thickness = 1.5
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = b
	b.Parent = screen()
	skip = b
	b.Activated:Once(function()
		if skip == b then
			skip = nil
		end
		b:Destroy()
		if onSkip then
			onSkip()
		end
	end)
end

return Cinematic
