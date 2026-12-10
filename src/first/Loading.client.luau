--!strict
-- Owner 2026-12-09 ("Loading screen zmień ... gdy wczytuje postacie itp"): the game's own loading screen in place of
-- Roblox's default one. It runs from ReplicatedFirst, so it is the first thing a player sees, and stays up through
-- joining, the world's first assets and the character list, then fades out over the character select.
-- Three stages fill one bar: connecting (game.Loaded), the world (ContentProvider's queue drains), the characters
-- (ScreenController sets the player's "VaelUiReady" attribute once the session phase is "select" or "playing").
-- Nothing from ReplicatedStorage exists yet when it starts: colours, fonts and the stage texts are its own (the
-- same hex as Data/UiPalette iron/brass); the tips come from Util/Locale once Shared has replicated.
-- After TIMEOUT seconds it says the server is slow but stays up; it comes back whenever characters load again.

local ContentProvider = game:GetService("ContentProvider")
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local READY_ATTRIBUTE = "VaelUiReady"
local TIMEOUT = 45
local MIN_SHOWN = 1.5 -- never a flash
local TIP_COUNT = 10
local TIP_EVERY = 6
-- Painted sky "laki" (Data/MapLooks.paintedSkies), its front face: the meadows in a golden afternoon.
local BACKDROP = "rbxassetid://108410197500358"

local COLOR = {
	night = Color3.fromHex("#120D08"),
	iron = Color3.fromHex("#2A2016"),
	sunken = Color3.fromHex("#211910"),
	text = Color3.fromHex("#F3E6C4"),
	muted = Color3.fromHex("#CDB98F"),
	frame = Color3.fromHex("#B08A4E"),
	gold = Color3.fromHex("#E8C25A"),
	goldDeep = Color3.fromHex("#B8862E"),
}
local DISPLAY = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Heavy)
local BODY = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Medium)
local BODY_BOLD = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Bold)

-- Owner 2026-12-10: the language saved on the account wins over the Roblox locale. The server puts it on the player
-- as "VaelLang" once the profile loads (SettingsService); until then the Roblox locale.
local LANG_ATTRIBUTE = "VaelLang"
local lang = if string.lower(string.sub(LocalizationService.RobloxLocaleId, 1, 2)) == "pl" then "pl" else "en"
local STAGES = {
	pl = { "Łączenie ze światem…", "Wczytywanie świata…", "Wczytywanie postaci…", "Gotowe" },
	en = { "Connecting…", "Loading the world…", "Loading characters…", "Ready" },
}
local STALLED = {
	pl = "Serwer wczytuje się dłużej…",
	en = "The server is taking longer…",
}
local TAGLINE = {
	pl = "Kraina czeka na Twój powrót",
	en = "The realm awaits your return",
}
local TIP_LABEL = { pl = "Porada", en = "Tip" }
-- the bar's share reached when a stage ends (stage 1, 2, 3)
local STAGE_END = { 0.3, 0.7, 1 }

ReplicatedFirst:RemoveDefaultLoadingScreen()

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

-- Building the screen ----------------------------------------------------------------------------

local gui = Instance.new("ScreenGui")
gui.Name = "Vaelthorn_Join"
gui.DisplayOrder = 1000 -- over the character select and the travel screen (100)
gui.IgnoreGuiInset = true
gui.ResetOnSpawn = false
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

local root = Instance.new("CanvasGroup")
root.Name = "Root"
root.Size = UDim2.fromScale(1, 1)
root.BackgroundColor3 = COLOR.night
root.BorderSizePixel = 0
root.Parent = gui

local backdrop = Instance.new("ImageLabel")
backdrop.Name = "Backdrop"
backdrop.AnchorPoint = Vector2.new(0.5, 0.5)
backdrop.Position = UDim2.fromScale(0.5, 0.5)
backdrop.Size = UDim2.fromScale(1.08, 1.08)
backdrop.BackgroundTransparency = 1
backdrop.Image = BACKDROP
backdrop.ImageTransparency = 1 -- fades in once it has loaded
backdrop.ScaleType = Enum.ScaleType.Crop
backdrop.ZIndex = -1 -- under the embers and the halo (0)
backdrop.Parent = root

-- darkening: top and bottom bands deep, the middle lighter, so the title and the bar read on any sky
local shade = Instance.new("Frame")
shade.Name = "Shade"
shade.Size = UDim2.fromScale(1, 1)
shade.BackgroundColor3 = COLOR.night
shade.BorderSizePixel = 0
shade.ZIndex = -1 -- under the embers and the halo (0)
shade.Parent = root
local shadeGradient = Instance.new("UIGradient")
shadeGradient.Rotation = 90
shadeGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.15),
	NumberSequenceKeypoint.new(0.35, 0.55),
	NumberSequenceKeypoint.new(0.6, 0.5),
	NumberSequenceKeypoint.new(1, 0.05),
})
shadeGradient.Parent = shade

-- side vignette
local vignette = Instance.new("Frame")
vignette.Name = "Vignette"
vignette.Size = UDim2.fromScale(1, 1)
vignette.BackgroundColor3 = COLOR.night
vignette.BorderSizePixel = 0
vignette.ZIndex = -1 -- under the embers and the halo (0)
vignette.Parent = root
local vignetteGradient = Instance.new("UIGradient")
vignetteGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.2),
	NumberSequenceKeypoint.new(0.25, 1),
	NumberSequenceKeypoint.new(0.75, 1),
	NumberSequenceKeypoint.new(1, 0.2),
})
vignetteGradient.Parent = vignette

local function label(name: string, font: Font, color: Color3, maxSize: number): TextLabel
	local t = Instance.new("TextLabel")
	t.Name = name
	t.BackgroundTransparency = 1
	t.FontFace = font
	t.TextColor3 = color
	t.TextScaled = true
	t.TextWrapped = true
	local cap = Instance.new("UITextSizeConstraint")
	cap.MaxTextSize = maxSize
	cap.MinTextSize = 10
	cap.Parent = t
	t.Parent = root
	return t
end

-- Title block
local title = label("Title", DISPLAY, COLOR.gold, 110)
title.Text = "VAELTHORN"
title.AnchorPoint = Vector2.new(0.5, 0.5)
title.Position = UDim2.fromScale(0.5, 0.36)
title.Size = UDim2.fromScale(0.8, 0.16)
local titleStroke = Instance.new("UIStroke")
titleStroke.Color = COLOR.night
titleStroke.Thickness = 3
titleStroke.Transparency = 0.15
titleStroke.Parent = title
-- a warm halo behind the title (the same text, wide soft stroke)
local halo = label("TitleHalo", DISPLAY, COLOR.gold, 110)
halo.Text = title.Text
halo.AnchorPoint = title.AnchorPoint
halo.Position = title.Position
halo.Size = title.Size
halo.TextTransparency = 0.75
halo.ZIndex = 0
local haloStroke = Instance.new("UIStroke")
haloStroke.Color = Color3.fromHex("#FFB547")
haloStroke.Thickness = 14
haloStroke.Transparency = 0.88
haloStroke.Parent = halo
local titleGradient = Instance.new("UIGradient")
titleGradient.Rotation = 90
titleGradient.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromHex("#FFF1C2")),
	ColorSequenceKeypoint.new(0.55, COLOR.gold),
	ColorSequenceKeypoint.new(1, COLOR.goldDeep),
})
titleGradient.Parent = title

-- ornament under the title: ——— ◆ ———
local ornament = Instance.new("Frame")
ornament.Name = "Ornament"
ornament.AnchorPoint = Vector2.new(0.5, 0.5)
ornament.Position = UDim2.fromScale(0.5, 0.455)
ornament.Size = UDim2.new(0.34, 0, 0, 18)
ornament.BackgroundTransparency = 1
ornament.Parent = root
for i, side in { -1, 1 } do
	local line = Instance.new("Frame")
	line.Name = `Line{i}`
	line.AnchorPoint = Vector2.new(if side < 0 then 1 else 0, 0.5)
	line.Position = UDim2.new(0.5, side * 16, 0.5, 0)
	line.Size = UDim2.new(0.5, -16, 0, 2)
	line.BackgroundColor3 = COLOR.frame
	line.BorderSizePixel = 0
	line.Parent = ornament
	local lineFade = Instance.new("UIGradient")
	lineFade.Transparency = NumberSequence.new(if side < 0 then 1 else 0, if side < 0 then 0 else 1)
	lineFade.Parent = line
end
local gem = Instance.new("TextLabel")
gem.Name = "Gem"
gem.AnchorPoint = Vector2.new(0.5, 0.5)
gem.Position = UDim2.fromScale(0.5, 0.5)
gem.Size = UDim2.fromOffset(24, 24)
gem.BackgroundTransparency = 1
gem.FontFace = BODY_BOLD
gem.Text = "◆"
gem.TextSize = 18
gem.TextColor3 = COLOR.gold
gem.Parent = ornament

local tagline = label("Tagline", BODY, COLOR.muted, 26)
tagline.Text = TAGLINE[lang]
tagline.AnchorPoint = Vector2.new(0.5, 0)
tagline.Position = UDim2.fromScale(0.5, 0.48)
tagline.Size = UDim2.fromScale(0.7, 0.04)

-- Bottom block: status + percent, the bar, a tip
local panel = Instance.new("Frame")
panel.Name = "Panel"
panel.AnchorPoint = Vector2.new(0.5, 1)
panel.Position = UDim2.fromScale(0.5, 0.9)
panel.Size = UDim2.fromScale(0.56, 0.21)
panel.BackgroundColor3 = COLOR.iron
panel.BackgroundTransparency = 0.18
panel.BorderSizePixel = 0
panel.Parent = root
local panelCorner = Instance.new("UICorner")
panelCorner.CornerRadius = UDim.new(0, 8)
panelCorner.Parent = panel
local panelStroke = Instance.new("UIStroke")
panelStroke.Color = COLOR.frame
panelStroke.Thickness = 2
panelStroke.Parent = panel
local panelPad = Instance.new("UIPadding")
panelPad.PaddingLeft = UDim.new(0, 22)
panelPad.PaddingRight = UDim.new(0, 22)
panelPad.PaddingTop = UDim.new(0, 14)
panelPad.PaddingBottom = UDim.new(0, 10)
panelPad.Parent = panel
-- brass corner studs
for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
	local stud = Instance.new("TextLabel")
	stud.Name = "Stud"
	stud.AnchorPoint = Vector2.new(0.5, 0.5)
	stud.Position = UDim2.new(corner.X, if corner.X == 0 then -22 else 22, corner.Y, if corner.Y == 0 then -14 else 10)
	stud.Size = UDim2.fromOffset(18, 18)
	stud.BackgroundTransparency = 1
	stud.FontFace = BODY_BOLD
	stud.Text = "◆"
	stud.TextSize = 16
	stud.TextColor3 = COLOR.gold
	stud.Parent = panel
end
local panelCap = Instance.new("UISizeConstraint")
panelCap.MinSize = Vector2.new(280, 0)
panelCap.MaxSize = Vector2.new(820, math.huge)
panelCap.Parent = panel

local status = label("Status", BODY_BOLD, COLOR.text, 24)
status.Parent = panel
status.TextXAlignment = Enum.TextXAlignment.Left
status.Position = UDim2.fromScale(0, 0)
status.Size = UDim2.fromScale(0.8, 0.2)
status.Text = STAGES[lang][1]

local percent = label("Percent", BODY_BOLD, COLOR.gold, 24)
percent.Parent = panel
percent.TextXAlignment = Enum.TextXAlignment.Right
percent.Position = UDim2.fromScale(0.8, 0)
percent.Size = UDim2.fromScale(0.2, 0.2)
percent.Text = "0%"

local track = Instance.new("Frame")
track.Name = "Track"
track.Position = UDim2.fromScale(0, 0.26)
track.Size = UDim2.new(1, 0, 0, 14)
track.BackgroundColor3 = COLOR.sunken
track.BackgroundTransparency = 0.1
track.BorderSizePixel = 0
track.Parent = panel
local trackCorner = Instance.new("UICorner")
trackCorner.CornerRadius = UDim.new(1, 0)
trackCorner.Parent = track
local trackStroke = Instance.new("UIStroke")
trackStroke.Color = COLOR.frame
trackStroke.Thickness = 1.5
trackStroke.Parent = track

local fill = Instance.new("Frame")
fill.Name = "Fill"
fill.Size = UDim2.fromScale(0, 1)
fill.BackgroundColor3 = Color3.new(1, 1, 1)
fill.BorderSizePixel = 0
fill.ClipsDescendants = true
fill.Parent = track
local fillCorner = Instance.new("UICorner")
fillCorner.CornerRadius = UDim.new(1, 0)
fillCorner.Parent = fill
local fillGradient = Instance.new("UIGradient")
fillGradient.Rotation = 90
fillGradient.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromHex("#FFE08A")),
	ColorSequenceKeypoint.new(1, COLOR.goldDeep),
})
fillGradient.Parent = fill
-- a soft glint that runs along the filled part
local glint = Instance.new("Frame")
glint.Name = "Glint"
glint.Size = UDim2.new(0, 90, 1, 0)
glint.BackgroundColor3 = Color3.new(1, 1, 1)
glint.BorderSizePixel = 0
glint.Parent = fill
local glintGradient = Instance.new("UIGradient")
glintGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1),
	NumberSequenceKeypoint.new(0.5, 0.45),
	NumberSequenceKeypoint.new(1, 1),
})
glintGradient.Parent = glint

local tip = label("Tip", BODY, COLOR.muted, 20)
tip.Parent = panel
tip.Position = UDim2.fromScale(0, 0.5)
tip.Size = UDim2.fromScale(1, 0.4)
tip.TextYAlignment = Enum.TextYAlignment.Top
tip.Text = ""
tip.TextTransparency = 1

-- embers drifting up from the bottom (gold sparks, behind the text)
local EMBERS = 36
local embers: { { frame: Frame, x: number, speed: number, sway: number, phase: number, born: number, life: number } } =
	{}
local function respawn(e: any, now: number)
	e.x = math.random()
	e.speed = 0.04 + math.random() * 0.06
	e.sway = 0.004 + math.random() * 0.012
	e.phase = math.random() * 6.28
	e.born = now
	e.life = 6 + math.random() * 8
	local size = math.random(2, 5)
	e.frame.Size = UDim2.fromOffset(size, size)
end
for i = 1, EMBERS do
	local f = Instance.new("Frame")
	f.Name = "Ember"
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BackgroundColor3 = if i % 3 == 0 then Color3.fromHex("#FFD27A") else Color3.fromHex("#FF9A3C")
	f.BorderSizePixel = 0
	f.ZIndex = 0
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(1, 0)
	c.Parent = f
	f.Parent = root
	local e = { frame = f, x = 0, speed = 0, sway = 0, phase = 0, born = 0, life = 1 }
	respawn(e, os.clock() - math.random() * 12)
	table.insert(embers, e)
end

gui.Parent = playerGui

-- Progress ---------------------------------------------------------------------------------------

local started = os.clock()
local stage = 1
local shown = 0 -- what the bar draws (eases toward the goal)

local function setStage(n: number)
	if n > stage then
		stage = n
		status.Text = STAGES[lang][math.min(n, 4)]
	end
end

-- the saved language arrives (or changes): every text of the screen switches; the next tip comes in it
local stalled = false
local function applyLang()
	local saved = player:GetAttribute(LANG_ATTRIBUTE)
	if (saved ~= "pl" and saved ~= "en") or saved == lang then
		return
	end
	lang = saved :: string
	tagline.Text = TAGLINE[lang]
	status.Text = if stalled then STALLED[lang] else STAGES[lang][math.min(stage, 4)]
	tip.Text = ""
end
applyLang()
player:GetAttributeChangedSignal(LANG_ATTRIBUTE):Connect(applyLang)

-- The goal inside the current stage: its start plus a share that creeps up with time (never stands still), plus the
-- asset queue's progress during stage 2.
local stageStart = os.clock()
local queuePeak = 1
local function goal(): number
	if stage > 3 then
		return 1
	end
	local from = if stage == 1 then 0 else STAGE_END[stage - 1]
	local to = STAGE_END[stage]
	local creep = 1 - math.exp(-(os.clock() - stageStart) / 6) -- 0 -> 1, slower and slower
	local share = creep * 0.85
	if stage == 2 then
		local queue = ContentProvider.RequestQueueSize
		queuePeak = math.max(queuePeak, queue)
		share = math.max(share, 1 - queue / queuePeak)
	end
	return from + (to - from) * math.min(share, 0.95)
end

RunService.RenderStepped:Connect(function(dt: number)
	if not gui.Enabled then
		return
	end
	shown += (goal() - shown) * math.min(1, dt * 4)
	fill.Size = UDim2.fromScale(shown, 1)
	percent.Text = `{math.floor(shown * 100 + 0.5)}%`
	-- glint sweep, the backdrop's slow drift
	local t = os.clock()
	glint.Position = UDim2.new((t * 0.45) % 1.4 - 0.2, -45, 0, 0)
	local drift = math.sin(t * 0.05)
	backdrop.Size = UDim2.fromScale(1.08 + drift * 0.02, 1.08 + drift * 0.02)
	gem.Rotation = math.sin(t * 1.3) * 6
	for _, e in embers do
		local age = t - e.born
		if age > e.life then
			respawn(e, t)
			age = 0
		end
		local k = age / e.life
		e.frame.Position = UDim2.fromScale(e.x + math.sin(t * 0.9 + e.phase) * e.sway, 1.02 - age * e.speed)
		e.frame.BackgroundTransparency = 0.25 + 0.75 * math.max(k, 1 - math.min(1, age * 2))
	end
end)

-- the backdrop shows only once its image is in (no grey square before)
task.spawn(function()
	ContentProvider:PreloadAsync({ backdrop })
	if backdrop.IsLoaded then
		TweenService:Create(backdrop, TweenInfo.new(1.2), { ImageTransparency = 0.05 }):Play()
	end
end)

-- Tips (Util/Locale once Shared is here; Locale is plain data and loads fast)
task.spawn(function()
	local sharedFolder = ReplicatedStorage:WaitForChild("Shared", TIMEOUT)
	local util = sharedFolder and sharedFolder:WaitForChild("Util", 10)
	local module = util and util:WaitForChild("Locale", 10)
	if not module or not module:IsA("ModuleScript") then
		return
	end
	local ok, Locale = pcall(require, module)
	if not ok then
		return
	end
	local order = {}
	for i = 1, TIP_COUNT do
		table.insert(order, math.random(1, #order + 1), i)
	end
	local i = 0
	while true do
		i = i % TIP_COUNT + 1
		local key = `tip.{order[i]}`
		if Locale.has(key, lang) then
			TweenService:Create(tip, TweenInfo.new(0.3), { TextTransparency = 1 }):Play()
			task.wait(0.3)
			tip.Text = `{TIP_LABEL[lang]}: {Locale.T(key, nil, lang)}`
			TweenService:Create(tip, TweenInfo.new(0.5), { TextTransparency = 0.05 }):Play()
		end
		task.wait(TIP_EVERY)
	end
end)

-- Stages
local function ready(): boolean
	return player:GetAttribute(READY_ATTRIBUTE) == true
end

if not game:IsLoaded() then
	game.Loaded:Wait()
end
setStage(2)
stageStart = os.clock()
queuePeak = math.max(1, ContentProvider.RequestQueueSize)
-- the world: wait for the asset queue to drain (or the UI to be up, or 12 s)
local worldFrom = os.clock()
while ContentProvider.RequestQueueSize > 0 and not ready() and os.clock() - worldFrom < 12 do
	task.wait(0.1)
end
setStage(3)
stageStart = os.clock()
-- owner 2026-12-09 (screenshot: a slow Studio server outlived the old 45 s limit and the blurred city with one line
-- showed): the screen never gives up by itself, it says the server is slow and keeps waiting
while not ready() do
	if os.clock() - started > TIMEOUT then
		stalled = true
		status.Text = STALLED[lang]
	end
	task.wait(0.1)
end
stalled = false
setStage(4)
local hold = MIN_SHOWN - (os.clock() - started)
task.wait(math.max(0.35, hold))

-- Fade out, and back in whenever the game is loading characters again (CharacterSelect sets the attribute false) -----

local function fadeTo(visible: boolean)
	if visible then
		gui.Enabled = true
	end
	local tween = TweenService:Create(
		root,
		TweenInfo.new(0.8, Enum.EasingStyle.Quad),
		{ GroupTransparency = if visible then 0 else 1 }
	)
	tween.Completed:Connect(function()
		if not visible and ready() then
			gui.Enabled = false
		end
	end)
	tween:Play()
end

fadeTo(false)
player:GetAttributeChangedSignal(READY_ATTRIBUTE):Connect(function()
	if ready() then
		status.Text = STAGES[lang][4]
		stage = 4
		task.wait(0.35)
		if ready() then
			fadeTo(false)
		end
	else
		stage = 3
		stageStart = os.clock()
		shown = STAGE_END[2]
		status.Text = STAGES[lang][3]
		fadeTo(true)
	end
end)
