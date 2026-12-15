--!strict
-- Owner 2026-12-09 ("Loading screen zmień ... gdy wczytuje postacie itp"): the game's own loading screen in place of
-- Roblox's default one. It runs from ReplicatedFirst, so it is the first thing a player sees, and stays up through
-- joining, the world's first assets and the character list, then fades out over the character select.
-- Three stages fill one bar: connecting (game.Loaded), the world (ContentProvider's queue drains), the characters
-- (ScreenController sets the player's "VaelUiReady" attribute once the session phase is "select" or "playing").
-- Nothing from ReplicatedStorage exists yet when it starts: colours, fonts, pictures and the stage texts are its own
-- (the same hex as Data/UiPalette iron / accent); the tips come from Util/Locale once Shared has replicated.
-- After TIMEOUT seconds it says the server is slow but stays up; it comes back whenever characters load again.
-- HUD R02 (hud.smierc P6, family A): a night gate under snow in place of the golden afternoon: the picture
-- `loading__brama.jpg` (GATE_IMAGE, its own asset id; empty until the owner uploads it: the painted meadow sky tinted
-- to dusk stands in), a silver title with a warm glow, a lantern that lights up with the progress (the hudfx atlas
-- lantern once LANTERN_SHEET has an id, else drawn here), the three stages named under the bar (done cream, the
-- current one amber) and one tip line with a "Tip" plaque.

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
-- HUD R02: the night gate (art/zespol/hud/_wgranie/R02, loading__brama.jpg); "" until uploaded.
local GATE_IMAGE = ""
-- Stand-in while GATE_IMAGE is empty: the painted sky "laki" (Data/MapLooks.paintedSkies), tinted to dusk.
local FALLBACK_IMAGE = "rbxassetid://108410197500358"
local FALLBACK_TINT = Color3.fromHex("#5A6890")
-- HUD R02: the hudfx sheet (ui_hudfx_01.png, Data/UiArt hudfx/lantern_*); "" until uploaded (the code lantern).
local LANTERN_SHEET = ""
local LANTERN_CELLS = { -- x of the 128 px cells at y = 264: lit, dim, out
	lit = 0,
	dim = 136,
	out = 272,
}

local COLOR = {
	night = Color3.fromHex("#070A14"),
	navy = Color3.fromHex("#141B2E"),
	track = Color3.fromHex("#0B1020"),
	text = Color3.fromHex("#F4F1EA"), -- cream: the status, finished stages
	muted = Color3.fromHex("#CDD3E1"),
	dim = Color3.fromHex("#7E89A6"), -- stages still ahead
	frame = Color3.fromHex("#B98A4A"), -- brass
	amber = Color3.fromHex("#E5A54A"),
	amberDeep = Color3.fromHex("#C9862F"),
	hot = Color3.fromHex("#FFD08A"),
	glow = Color3.fromHex("#FFB35C"),
	silverTop = Color3.fromHex("#F4F1EA"),
	silverLow = Color3.fromHex("#AEB6CC"),
	iron = Color3.fromHex("#4A5570"),
	ironDark = Color3.fromHex("#1A2033"),
}
local DISPLAY = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Heavy)
local DISPLAY_ITALIC =
	Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Regular, Enum.FontStyle.Italic)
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
-- the stage names under the bar
local STAGE_NAMES = {
	pl = { "POŁĄCZENIE", "ŚWIAT", "POSTACIE" },
	en = { "CONNECTION", "WORLD", "CHARACTERS" },
}
local STALLED = {
	pl = "Serwer wczytuje się dłużej…",
	en = "The server is taking longer…",
}
local TAGLINE = {
	pl = "Kraina czeka na twój powrót",
	en = "The realm awaits your return",
}
local TIP_LABEL = { pl = "PORADA", en = "TIP" }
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
backdrop.Image = if GATE_IMAGE ~= "" then GATE_IMAGE else FALLBACK_IMAGE
backdrop.ImageColor3 = if GATE_IMAGE ~= "" then Color3.new(1, 1, 1) else FALLBACK_TINT
backdrop.ImageTransparency = 1 -- fades in once it has loaded
backdrop.ScaleType = Enum.ScaleType.Crop
backdrop.ZIndex = -1 -- under the snow and the halo (0)
backdrop.Parent = root

-- darkening: top and bottom bands deep navy, the middle lighter, so the title and the bar read on any picture
local shade = Instance.new("Frame")
shade.Name = "Shade"
shade.Size = UDim2.fromScale(1, 1)
shade.BackgroundColor3 = COLOR.night
shade.BorderSizePixel = 0
shade.ZIndex = -1
shade.Parent = root
local shadeGradient = Instance.new("UIGradient")
shadeGradient.Rotation = 90
shadeGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.2),
	NumberSequenceKeypoint.new(0.35, 0.6),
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
vignette.ZIndex = -1
vignette.Parent = root
local vignetteGradient = Instance.new("UIGradient")
vignetteGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.15),
	NumberSequenceKeypoint.new(0.25, 1),
	NumberSequenceKeypoint.new(0.75, 1),
	NumberSequenceKeypoint.new(1, 0.15),
})
vignetteGradient.Parent = vignette

local function label(name: string, font: Font, color: Color3, maxSize: number, parent: Instance?): TextLabel
	local t = Instance.new("TextLabel")
	t.Name = name
	t.BackgroundTransparency = 1
	t.FontFace = font
	t.TextColor3 = color
	t.TextScaled = true
	t.TextWrapped = true
	local cap = Instance.new("UITextSizeConstraint")
	cap.MaxTextSize = maxSize
	cap.MinTextSize = 12 -- owner 2026-12-15: text >= 12 px at 1080p
	cap.Parent = t
	t.Parent = parent or root
	return t
end

-- Title block: silver VAELTHORN with a warm glow behind it
local title = label("Title", DISPLAY, Color3.new(1, 1, 1), 104)
title.Text = "VAELTHORN"
title.AnchorPoint = Vector2.new(0.5, 0.5)
title.Position = UDim2.fromScale(0.5, 0.31)
title.Size = UDim2.fromScale(0.72, 0.15)
local titleStroke = Instance.new("UIStroke")
titleStroke.Color = COLOR.night
titleStroke.Thickness = 3
titleStroke.Transparency = 0.2
titleStroke.Parent = title
local titleGradient = Instance.new("UIGradient")
titleGradient.Rotation = 90
titleGradient.Color = ColorSequence.new(COLOR.silverTop, COLOR.silverLow)
titleGradient.Parent = title
local halo = label("TitleHalo", DISPLAY, COLOR.glow, 104)
halo.Text = title.Text
halo.AnchorPoint = title.AnchorPoint
halo.Position = title.Position
halo.Size = title.Size
halo.TextTransparency = 0.85
halo.ZIndex = 0
local haloStroke = Instance.new("UIStroke")
haloStroke.Color = COLOR.glow
haloStroke.Thickness = 14
haloStroke.Transparency = 0.9
haloStroke.Parent = halo

-- ornament under the title: ——— ◆ ———
local ornament = Instance.new("Frame")
ornament.Name = "Ornament"
ornament.AnchorPoint = Vector2.new(0.5, 0.5)
ornament.Position = UDim2.fromScale(0.5, 0.405)
ornament.Size = UDim2.new(0.34, 0, 0, 14)
ornament.BackgroundTransparency = 1
ornament.Parent = root
for i, side in { -1, 1 } do
	local line = Instance.new("Frame")
	line.Name = `Line{i}`
	line.AnchorPoint = Vector2.new(if side < 0 then 1 else 0, 0.5)
	line.Position = UDim2.new(0.5, side * 12, 0.5, 0)
	line.Size = UDim2.new(0.5, -12, 0, 1)
	line.BackgroundColor3 = COLOR.frame
	line.BorderSizePixel = 0
	line.Parent = ornament
	local lineFade = Instance.new("UIGradient")
	lineFade.Transparency = NumberSequence.new(if side < 0 then 1 else 0, if side < 0 then 0 else 1)
	lineFade.Parent = line
end
local gem = Instance.new("Frame")
gem.Name = "Gem"
gem.AnchorPoint = Vector2.new(0.5, 0.5)
gem.Position = UDim2.fromScale(0.5, 0.5)
gem.Size = UDim2.fromOffset(8, 8)
gem.Rotation = 45
gem.BackgroundColor3 = COLOR.amber
gem.BorderSizePixel = 0
gem.Parent = ornament

local tagline = label("Tagline", DISPLAY_ITALIC, COLOR.muted, 24)
tagline.Text = TAGLINE[lang]
tagline.AnchorPoint = Vector2.new(0.5, 0)
tagline.Position = UDim2.fromScale(0.5, 0.425)
tagline.Size = UDim2.fromScale(0.7, 0.04)

-- Bottom block: the lantern on the left; status + percent, the bar, the stage names, a tip on the right
local block = Instance.new("Frame")
block.Name = "Block"
block.AnchorPoint = Vector2.new(0.5, 1)
block.Position = UDim2.fromScale(0.5, 0.93)
block.Size = UDim2.fromScale(0.62, 0.24)
block.BackgroundTransparency = 1
block.Parent = root
local blockCap = Instance.new("UISizeConstraint")
blockCap.MinSize = Vector2.new(300, 0)
blockCap.MaxSize = Vector2.new(860, 220)
blockCap.Parent = block

-- the lantern: a warm glow behind it grows with the progress
local lanternBox = Instance.new("Frame")
lanternBox.Name = "Lantern"
lanternBox.Size = UDim2.fromScale(0.16, 1)
lanternBox.BackgroundTransparency = 1
lanternBox.Parent = block
local lanternGlow = Instance.new("Frame")
lanternGlow.Name = "Glow"
lanternGlow.AnchorPoint = Vector2.new(0.5, 0.5)
lanternGlow.Position = UDim2.fromScale(0.5, 0.6)
lanternGlow.Size = UDim2.fromScale(1.6, 1.6)
lanternGlow.BackgroundColor3 = COLOR.glow
lanternGlow.BackgroundTransparency = 1
lanternGlow.BorderSizePixel = 0
lanternGlow.ZIndex = 0
lanternGlow.Parent = lanternBox
local glowAspect = Instance.new("UIAspectRatioConstraint")
glowAspect.Parent = lanternGlow
local glowCorner = Instance.new("UICorner")
glowCorner.CornerRadius = UDim.new(1, 0)
glowCorner.Parent = lanternGlow
local glowGradient = Instance.new("UIGradient")
glowGradient.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1),
	NumberSequenceKeypoint.new(0.5, 0),
	NumberSequenceKeypoint.new(1, 1),
})
glowGradient.Parent = lanternGlow

-- the lantern itself: the atlas picture, or a code drawing in a 74 x 110 box (pieces in its own units)
local lanternArt: ImageLabel? = nil
local codeGlass: Frame? = nil
local codeFlame: Frame? = nil
if LANTERN_SHEET ~= "" then
	local image = Instance.new("ImageLabel")
	image.Name = "Picture"
	image.AnchorPoint = Vector2.new(0.5, 0.5)
	image.Position = UDim2.fromScale(0.5, 0.55)
	image.Size = UDim2.fromScale(1, 0.9)
	image.BackgroundTransparency = 1
	image.Image = LANTERN_SHEET
	image.ImageRectSize = Vector2.new(128, 128)
	image.ImageRectOffset = Vector2.new(LANTERN_CELLS.out, 264)
	image.ZIndex = 1
	local aspect = Instance.new("UIAspectRatioConstraint")
	aspect.Parent = image
	image.Parent = lanternBox
	lanternArt = image
else
	local box = Instance.new("Frame")
	box.Name = "Drawing"
	box.AnchorPoint = Vector2.new(0.5, 0.5)
	box.Position = UDim2.fromScale(0.5, 0.55)
	box.Size = UDim2.fromScale(0.62, 0.9)
	box.BackgroundTransparency = 1
	box.ZIndex = 1
	box.Parent = lanternBox
	local aspect = Instance.new("UIAspectRatioConstraint")
	aspect.AspectRatio = 74 / 110
	aspect.Parent = box
	-- one piece in the box's 74 x 110 units
	local function piece(name: string, x: number, y: number, w: number, h: number, color: Color3): Frame
		local f = Instance.new("Frame")
		f.Name = name
		f.Position = UDim2.fromScale(x / 74, y / 110)
		f.Size = UDim2.fromScale(w / 74, h / 110)
		f.BackgroundColor3 = color
		f.BorderSizePixel = 0
		f.ZIndex = 2
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 2)
		corner.Parent = f
		f.Parent = box
		return f
	end
	local hook = piece("Hook", 31, 0, 12, 12, COLOR.night)
	hook.BackgroundTransparency = 1
	(hook:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(1, 0)
	local hookStroke = Instance.new("UIStroke")
	hookStroke.Color = COLOR.iron
	hookStroke.Thickness = 2.5
	hookStroke.Parent = hook
	piece("Cap", 15, 14, 44, 9, COLOR.iron)
	local glass = piece("Glass", 19, 23, 36, 60, Color3.new(1, 1, 1))
	glass.BackgroundTransparency = 0.85
	local glassStroke = Instance.new("UIStroke")
	glassStroke.Color = COLOR.ironDark
	glassStroke.Thickness = 2
	glassStroke.Parent = glass
	local glassGradient = Instance.new("UIGradient")
	glassGradient.Rotation = 90
	glassGradient.Color = ColorSequence.new(COLOR.hot, Color3.fromHex("#7A3A10"))
	glassGradient.Parent = glass
	local flame = piece("Flame", 37, 56, 0, 0, Color3.fromHex("#FFF4D6"))
	flame.AnchorPoint = Vector2.new(0.5, 0.5)
	flame.ZIndex = 3
	(flame:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(1, 0)
	piece("Bar", 36, 23, 2, 60, COLOR.iron).ZIndex = 4
	piece("Base", 12, 83, 50, 10, COLOR.iron)
	piece("Foot", 22, 93, 30, 6, COLOR.ironDark)
	codeGlass = glass
	codeFlame = flame
end

-- the lantern's light for a progress 0..1 (lights up as the game loads)
local function lightLantern(p: number)
	lanternGlow.BackgroundTransparency = 1 - 0.32 * p
	if lanternArt then
		local cell = if p > 0.66 then LANTERN_CELLS.lit elseif p > 0.2 then LANTERN_CELLS.dim else LANTERN_CELLS.out
		lanternArt.ImageRectOffset = Vector2.new(cell, 264)
	end
	if codeGlass then
		codeGlass.BackgroundTransparency = 0.85 - 0.6 * p
	end
	if codeFlame then
		codeFlame.Size = UDim2.fromScale((6 + 12 * p) / 74, (10 + 20 * p) / 110)
		codeFlame.BackgroundTransparency = 0.9 - 0.8 * p
	end
end

local column = Instance.new("Frame")
column.Name = "Column"
column.AnchorPoint = Vector2.new(1, 0)
column.Position = UDim2.fromScale(1, 0)
column.Size = UDim2.fromScale(0.82, 1)
column.BackgroundTransparency = 1
column.Parent = block

local status = label("Status", BODY_BOLD, COLOR.text, 22, column)
status.TextXAlignment = Enum.TextXAlignment.Left
status.Position = UDim2.fromScale(0, 0.2)
status.Size = UDim2.fromScale(0.8, 0.13)
status.Text = STAGES[lang][1]

local percent = label("Percent", DISPLAY, COLOR.amber, 22, column)
percent.TextXAlignment = Enum.TextXAlignment.Right
percent.Position = UDim2.fromScale(0.8, 0.2)
percent.Size = UDim2.fromScale(0.2, 0.13)
percent.Text = "0%"

local track = Instance.new("Frame")
track.Name = "Track"
track.Position = UDim2.fromScale(0, 0.38)
track.Size = UDim2.new(1, 0, 0, 10)
track.BackgroundColor3 = COLOR.track
track.BackgroundTransparency = 0.1
track.BorderSizePixel = 0
track.Parent = column
local trackCorner = Instance.new("UICorner")
trackCorner.CornerRadius = UDim.new(1, 0)
trackCorner.Parent = track
local trackStroke = Instance.new("UIStroke")
trackStroke.Color = Color3.fromHex("#2C3A5C")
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
fillGradient.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromHex("#7A4A18")),
	ColorSequenceKeypoint.new(1, COLOR.amber),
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
	NumberSequenceKeypoint.new(0.5, 0.55),
	NumberSequenceKeypoint.new(1, 1),
})
glintGradient.Parent = glint

-- the three stage names under the bar: left, middle, right
local stageLabels: { TextLabel } = {}
for i = 1, 3 do
	local t = Instance.new("TextLabel")
	t.Name = `Stage{i}`
	t.BackgroundTransparency = 1
	t.FontFace = BODY_BOLD
	t.TextSize = 13
	t.TextColor3 = COLOR.dim
	t.TextXAlignment = if i == 1
		then Enum.TextXAlignment.Left
		elseif i == 2 then Enum.TextXAlignment.Center
		else Enum.TextXAlignment.Right
	t.AnchorPoint = Vector2.new((i - 1) / 2, 0)
	t.Position = UDim2.new((i - 1) / 2, 0, 0.38, 16)
	t.Size = UDim2.new(0.34, 0, 0, 16)
	t.Parent = column
	table.insert(stageLabels, t)
end

-- the tip: a small brass-rimmed plaque and one line
local tipPlaque = Instance.new("TextLabel")
tipPlaque.Name = "TipPlaque"
tipPlaque.AnchorPoint = Vector2.new(0, 0)
tipPlaque.Position = UDim2.new(0, 0, 0.38, 44)
tipPlaque.Size = UDim2.fromOffset(74, 22)
tipPlaque.BackgroundColor3 = COLOR.navy
tipPlaque.BackgroundTransparency = 0.2
tipPlaque.FontFace = DISPLAY
tipPlaque.TextSize = 12
tipPlaque.TextColor3 = COLOR.amber
tipPlaque.Text = TIP_LABEL[lang]
tipPlaque.Visible = false
tipPlaque.Parent = column
local plaqueStroke = Instance.new("UIStroke")
plaqueStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
plaqueStroke.Color = Color3.fromHex("#4E3416")
plaqueStroke.Parent = tipPlaque
local plaqueCorner = Instance.new("UICorner")
plaqueCorner.CornerRadius = UDim.new(0, 3)
plaqueCorner.Parent = tipPlaque

local tip = Instance.new("TextLabel")
tip.Name = "Tip"
tip.BackgroundTransparency = 1
tip.FontFace = BODY
tip.TextSize = 15
tip.TextColor3 = COLOR.muted
tip.TextXAlignment = Enum.TextXAlignment.Left
tip.TextTruncate = Enum.TextTruncate.AtEnd
tip.Position = UDim2.new(0, 84, 0.38, 44)
tip.Size = UDim2.new(1, -84, 0, 22)
tip.Text = ""
tip.TextTransparency = 1
tip.Parent = column

-- snow drifting down (behind the text)
local FLAKES = 60
local flakes: { { frame: Frame, x: number, speed: number, sway: number, phase: number, born: number, life: number } } =
	{}
local function respawn(e: any, now: number)
	e.x = math.random()
	e.speed = 0.03 + math.random() * 0.05
	e.sway = 0.004 + math.random() * 0.012
	e.phase = math.random() * 6.28
	e.born = now
	e.life = 10 + math.random() * 14
	local size = math.random(1, 4)
	e.frame.Size = UDim2.fromOffset(size, size)
end
for _ = 1, FLAKES do
	local f = Instance.new("Frame")
	f.Name = "Flake"
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BackgroundColor3 = Color3.fromHex("#E8EEFA")
	f.BorderSizePixel = 0
	f.ZIndex = 0
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(1, 0)
	c.Parent = f
	f.Parent = root
	local e = { frame = f, x = 0, speed = 0, sway = 0, phase = 0, born = 0, life = 1 }
	respawn(e, os.clock() - math.random() * 20)
	table.insert(flakes, e)
end

gui.Parent = playerGui

-- Progress ---------------------------------------------------------------------------------------

local started = os.clock()
local stage = 1
local shown = 0 -- what the bar draws (eases toward the goal)

-- the stage names: finished cream, the current amber with a diamond, the rest dim
local function paintStages()
	for i, t in stageLabels do
		local name = STAGE_NAMES[lang][i]
		if i < stage then
			t.Text = name
			t.TextColor3 = COLOR.text
		elseif i == stage then
			t.Text = `◆ {name}`
			t.TextColor3 = COLOR.amber
		else
			t.Text = name
			t.TextColor3 = COLOR.dim
		end
	end
end
paintStages()

local function setStage(n: number)
	if n > stage then
		stage = n
		status.Text = STAGES[lang][math.min(n, 4)]
		paintStages()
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
	tipPlaque.Text = TIP_LABEL[lang]
	status.Text = if stalled then STALLED[lang] else STAGES[lang][math.min(stage, 4)]
	paintStages()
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
	lightLantern(shown)
	-- glint sweep, the backdrop's slow drift, the snow
	local t = os.clock()
	glint.Position = UDim2.new((t * 0.45) % 1.4 - 0.2, -45, 0, 0)
	local drift = math.sin(t * 0.05)
	backdrop.Size = UDim2.fromScale(1.08 + drift * 0.02, 1.08 + drift * 0.02)
	for _, e in flakes do
		local age = t - e.born
		if age > e.life then
			respawn(e, t)
			age = 0
		end
		local k = age / e.life
		e.frame.Position = UDim2.fromScale(e.x + math.sin(t * 0.7 + e.phase) * e.sway, -0.02 + age * e.speed)
		e.frame.BackgroundTransparency = 0.3 + 0.7 * math.max(k * k, 1 - math.min(1, age * 2))
	end
end)

-- the backdrop shows only once its image is in (no grey square before); the atlas lantern preloads with it
task.spawn(function()
	local assets: { Instance } = { backdrop }
	if lanternArt then
		table.insert(assets, lanternArt)
	end
	ContentProvider:PreloadAsync(assets)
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
			tip.Text = Locale.T(key, nil, lang)
			tipPlaque.Visible = true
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
		paintStages()
		task.wait(0.35)
		if ready() then
			fadeTo(false)
		end
	else
		stage = 3
		stageStart = os.clock()
		shown = STAGE_END[2]
		status.Text = STAGES[lang][3]
		paintStages()
		fadeTo(true)
	end
end)
