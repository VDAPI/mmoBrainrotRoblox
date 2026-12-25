--!strict
-- "Gate" (start-R02 wczytywanie, audit P1/P2/P5): the one look of every loading screen. The join screen
-- (ReplicatedFirst/Loading: joining, the character list, "Play") and the travel screen (WorldController: portals,
-- caves, bosses, respawns) both build it here, so the game shows one picture: a painted evening backdrop under a navy
-- shade, the title (the logo once uploaded, Gate/Data.LOGO) with a brass ornament, gold embers, and the iron panel with
-- the status, the bar and a one-line tip. Fixed text sizes (no TextScaled); a screen larger than 1280 x 720 scales the
-- blocks up, a phone keeps Data.SIZE. No ReplicatedStorage here: it runs before Shared replicates.
--
-- Gate.new(name, displayOrder) builds one ScreenGui (disabled until `show`). Its functions:
--   setGame(tagline?)            the game's title (logo) and a tagline under the ornament
--   setMap(title, sub?, color?)  a map's name like a road sign, its levels and zone under it
--   setNotice(title, sub?)       a short notice without the logo ("Respawning...")
--   setTagline(text?)            the line under the ornament, faded
--   setBackdrop(id?)             a picture id (nil: the plain dusk); shown once loaded, never a grey square
--   setPanel(visible, status)    the bottom panel, with or without its status row (status text + percent)
--   setStatus(text), setGoal(fn?), setProgress(x), progress()   the bar eases toward goal() each frame
--   setAction(text?, fn?)        a button under the tip (joining again after a failed start), gone without a text
--   setTip(text?), tipShown()    the one-line tip, faded in and out
--   show(fade), hide(fade, done?), isShown()   an older hide never switches off a newer show
--   mode()                       "game", "map" or "notice"
-- Gate.join is the join screen while it exists (Loading sets it): the travel screen does not stack on it (P3).

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local Data = require(script.Data)
local Stall = require(script.Stall)

export type Gate = {
	gui: ScreenGui,
	setGame: (tagline: string?) -> (),
	setMap: (title: string, sub: string?, subColor: Color3?) -> (),
	setNotice: (title: string, sub: string?) -> (),
	setTagline: (text: string?) -> (),
	setBackdrop: (id: number?) -> (),
	setPanel: (visible: boolean, status: boolean) -> (),
	setStatus: (text: string) -> (),
	setGoal: (fn: (() -> number)?) -> (),
	setProgress: (value: number) -> (),
	progress: () -> number,
	setAction: (text: string?, fn: (() -> ())?) -> (),
	setTip: (text: string?) -> (),
	tipShown: () -> boolean,
	show: (fade: number) -> (),
	hide: (fade: number, done: (() -> ())?) -> (),
	isShown: () -> boolean,
	mode: () -> string,
}

local Gate = {
	Data = Data,
	Stall = Stall,
	join = nil :: Gate?,
}

local COLOR: { [string]: Color3 } = {}
for name, value in Data.COLOR do
	COLOR[name] = Color3.fromHex(value)
end
local SIZE = Data.SIZE

local DISPLAY = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Heavy)
local BODY = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Medium)
local BODY_BOLD = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Bold)

local PAD_TOP, PAD_BOTTOM, PAD_SIDE = 14, 12, 22
local STATUS_H, TRACK_H, TIP_H = 24, 12, 22
local ACTION_W, ACTION_H = 240, 44
local BOTTOM_MARGIN = 28
local EMBERS = 36

type Ember = { frame: Frame, x: number, speed: number, sway: number, phase: number, born: number, life: number }

local function label(parent: Instance, name: string, font: Font, color: Color3, size: number): TextLabel
	local t = Instance.new("TextLabel")
	t.Name = name
	t.BackgroundTransparency = 1
	t.FontFace = font
	t.TextColor3 = color
	t.TextSize = size
	t.TextWrapped = false
	t.TextTruncate = Enum.TextTruncate.AtEnd
	t.Text = ""
	t.Parent = parent
	return t
end

local function gradient(parent: Instance, rotation: number, keys: { { number } }): UIGradient
	local g = Instance.new("UIGradient")
	g.Rotation = rotation
	local points = {}
	for _, key in keys do
		table.insert(points, NumberSequenceKeypoint.new(key[1], key[2]))
	end
	g.Transparency = NumberSequence.new(points)
	g.Parent = parent
	return g
end

-- The width of a text in the display font (the legacy enum of the same family; the heavy weight is ~12% wider).
local function displayWidth(text: string, size: number): number
	local ok, bounds = pcall(function()
		return TextService:GetTextSize(text, size, Enum.Font.Merriweather, Vector2.new(10000, 10000))
	end)
	if ok then
		return bounds.X * 1.12
	end
	return (utf8.len(text) or #text) * size * 0.7
end

function Gate.new(name: string, displayOrder: number): Gate
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.DisplayOrder = displayOrder
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.Enabled = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local root = Instance.new("CanvasGroup")
	root.Name = "Root"
	root.Size = UDim2.fromScale(1, 1)
	root.BackgroundColor3 = COLOR.night
	root.BorderSizePixel = 0
	root.GroupTransparency = 1
	root.Parent = gui

	local backdrop = Instance.new("ImageLabel")
	backdrop.Name = "Backdrop"
	backdrop.AnchorPoint = Vector2.new(0.5, 0.5)
	backdrop.Position = UDim2.fromScale(0.5, 0.5)
	backdrop.Size = UDim2.fromScale(1.08, 1.08)
	backdrop.BackgroundTransparency = 1
	backdrop.ImageTransparency = 1
	backdrop.ScaleType = Enum.ScaleType.Crop
	backdrop.ZIndex = -1
	backdrop.Parent = root

	-- the navy shade: deep at the top and the bottom, lighter in the middle, so the title and the panel read on any sky
	local shade = Instance.new("Frame")
	shade.Name = "Shade"
	shade.Size = UDim2.fromScale(1, 1)
	shade.BackgroundColor3 = COLOR.night
	shade.BorderSizePixel = 0
	shade.ZIndex = -1
	shade.Parent = root
	gradient(shade, 90, { { 0, 0.2 }, { 0.35, 0.5 }, { 0.6, 0.45 }, { 1, 0.05 } })
	local vignette = Instance.new("Frame")
	vignette.Name = "Vignette"
	vignette.Size = UDim2.fromScale(1, 1)
	vignette.BackgroundColor3 = COLOR.night
	vignette.BorderSizePixel = 0
	vignette.ZIndex = -1
	vignette.Parent = root
	gradient(vignette, 0, { { 0, 0.15 }, { 0.25, 1 }, { 0.75, 1 }, { 1, 0.15 } })

	-- embers drifting up from the bottom (warm sparks, behind the text)
	local embers: { Ember } = {}
	local function respawn(e: Ember, now: number)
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
		f.BackgroundColor3 = if i % 3 == 0 then COLOR.emberLight else COLOR.ember
		f.BorderSizePixel = 0
		f.ZIndex = 0
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.new(1, 0)
		c.Parent = f
		f.Parent = root
		local e: Ember = { frame = f, x = 0, speed = 0, sway = 0, phase = 0, born = 0, life = 1 }
		respawn(e, os.clock() - math.random() * 12)
		table.insert(embers, e)
	end

	-- Headline: logo or title, the ornament, the line under it ------------------------------------------------------
	local headline = Instance.new("Frame")
	headline.Name = "Headline"
	headline.AnchorPoint = Vector2.new(0.5, 0.5)
	headline.Position = UDim2.fromScale(0.5, 0.4)
	headline.BackgroundTransparency = 1
	headline.AutomaticSize = Enum.AutomaticSize.Y
	headline.ZIndex = 1
	headline.Parent = root
	local headScale = Instance.new("UIScale")
	headScale.Parent = headline
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Vertical
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 6)
	list.Parent = headline

	local logo = Instance.new("ImageLabel")
	logo.Name = "Logo"
	logo.LayoutOrder = 1
	logo.BackgroundTransparency = 1
	logo.ScaleType = Enum.ScaleType.Fit
	logo.Size = UDim2.fromOffset(math.floor(150 * Data.LOGO_ASPECT), 150)
	logo.Visible = false
	logo.Parent = headline
	if Data.LOGO > 0 then
		logo.Image = `rbxassetid://{Data.LOGO}`
	end

	local titleBox = Instance.new("Frame")
	titleBox.Name = "TitleBox"
	titleBox.LayoutOrder = 2
	titleBox.BackgroundTransparency = 1
	titleBox.Size = UDim2.new(1, 0, 0, SIZE.title + 12)
	titleBox.Parent = headline
	-- a warm halo behind the title (the same text, a wide soft stroke)
	local halo = label(titleBox, "Halo", DISPLAY, COLOR.gold, SIZE.title)
	halo.Size = UDim2.fromScale(1, 1)
	halo.TextTransparency = 0.8
	halo.TextTruncate = Enum.TextTruncate.None
	local haloStroke = Instance.new("UIStroke")
	haloStroke.Color = COLOR.halo
	haloStroke.Thickness = 14
	haloStroke.Transparency = 0.9
	haloStroke.Parent = halo
	local title = label(titleBox, "Title", DISPLAY, COLOR.gold, SIZE.title)
	title.Size = UDim2.fromScale(1, 1)
	title.TextTruncate = Enum.TextTruncate.None
	local titleStroke = Instance.new("UIStroke")
	titleStroke.Color = COLOR.night
	titleStroke.Thickness = 3
	titleStroke.Transparency = 0.15
	titleStroke.Parent = title
	local titleGradient = Instance.new("UIGradient")
	titleGradient.Rotation = 90
	titleGradient.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, COLOR.goldLight),
		ColorSequenceKeypoint.new(0.55, COLOR.gold),
		ColorSequenceKeypoint.new(1, COLOR.goldDeep),
	})
	titleGradient.Parent = title

	-- ornament: ——— ◆ ———
	local ornament = Instance.new("Frame")
	ornament.Name = "Ornament"
	ornament.LayoutOrder = 3
	ornament.BackgroundTransparency = 1
	ornament.Size = UDim2.fromOffset(380, 18)
	ornament.Parent = headline
	for i, side in { -1, 1 } do
		local line = Instance.new("Frame")
		line.Name = `Line{i}`
		line.AnchorPoint = Vector2.new(if side < 0 then 1 else 0, 0.5)
		line.Position = UDim2.new(0.5, side * 16, 0.5, 0)
		line.Size = UDim2.new(0.5, -16, 0, 2)
		line.BackgroundColor3 = COLOR.frame
		line.BorderSizePixel = 0
		line.Parent = ornament
		local fade = Instance.new("UIGradient")
		fade.Transparency = NumberSequence.new(if side < 0 then 1 else 0, if side < 0 then 0 else 1)
		fade.Parent = line
	end
	local gem = label(ornament, "Gem", BODY_BOLD, COLOR.gold, 18)
	gem.AnchorPoint = Vector2.new(0.5, 0.5)
	gem.Position = UDim2.fromScale(0.5, 0.5)
	gem.Size = UDim2.fromOffset(24, 24)
	gem.TextTruncate = Enum.TextTruncate.None
	gem.Text = "◆"

	local sub = label(headline, "Sub", BODY, COLOR.muted, SIZE.tagline)
	sub.LayoutOrder = 4
	sub.Size = UDim2.new(1, 0, 0, SIZE.tagline + 8)
	local subStroke = Instance.new("UIStroke")
	subStroke.Color = COLOR.night
	subStroke.Thickness = 1.5
	subStroke.Transparency = 0.3
	subStroke.Parent = sub

	-- Panel: status + percent, the bar, a tip ----------------------------------------------------------------------
	local panel = Instance.new("Frame")
	panel.Name = "Panel"
	panel.AnchorPoint = Vector2.new(0.5, 1)
	panel.Position = UDim2.new(0.5, 0, 1, -BOTTOM_MARGIN)
	panel.BackgroundColor3 = COLOR.panel
	panel.BackgroundTransparency = 0.12
	panel.BorderSizePixel = 0
	panel.ZIndex = 1
	panel.Parent = root
	local panelScale = Instance.new("UIScale")
	panelScale.Parent = panel
	local panelCorner = Instance.new("UICorner")
	panelCorner.CornerRadius = UDim.new(0, 8)
	panelCorner.Parent = panel
	local panelStroke = Instance.new("UIStroke")
	panelStroke.Color = COLOR.frame
	panelStroke.Thickness = 2
	panelStroke.Parent = panel
	-- brass corner studs
	for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
		local stud = label(panel, "Stud", BODY_BOLD, COLOR.gold, 16)
		stud.AnchorPoint = Vector2.new(0.5, 0.5)
		stud.Position = UDim2.fromScale(corner.X, corner.Y)
		stud.Size = UDim2.fromOffset(18, 18)
		stud.TextTruncate = Enum.TextTruncate.None
		stud.Text = "◆"
	end

	local status = label(panel, "Status", BODY_BOLD, COLOR.text, SIZE.status)
	status.TextXAlignment = Enum.TextXAlignment.Left
	local percent = label(panel, "Percent", BODY_BOLD, COLOR.gold, SIZE.status)
	percent.TextXAlignment = Enum.TextXAlignment.Right
	percent.TextTruncate = Enum.TextTruncate.None

	local track = Instance.new("Frame")
	track.Name = "Track"
	track.BackgroundColor3 = COLOR.sunken
	track.BackgroundTransparency = 0.05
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
	local glint = Instance.new("Frame")
	glint.Name = "Glint"
	glint.Size = UDim2.new(0, 90, 1, 0)
	glint.BackgroundColor3 = Color3.new(1, 1, 1)
	glint.BorderSizePixel = 0
	glint.Parent = fill
	gradient(glint, 0, { { 0, 1 }, { 0.5, 0.45 }, { 1, 1 } })

	local tip = label(panel, "Tip", BODY, COLOR.muted, SIZE.tip)
	tip.TextXAlignment = Enum.TextXAlignment.Left
	tip.TextTransparency = 1

	local action = Instance.new("TextButton")
	action.Name = "Action"
	action.AnchorPoint = Vector2.new(0.5, 0)
	action.BackgroundColor3 = COLOR.goldDeep
	action.BorderSizePixel = 0
	action.FontFace = BODY_BOLD
	action.TextColor3 = COLOR.night
	action.TextSize = SIZE.status
	action.Visible = false
	action.Parent = panel
	local actionCorner = Instance.new("UICorner")
	actionCorner.CornerRadius = UDim.new(0, 6)
	actionCorner.Parent = action
	local actionStroke = Instance.new("UIStroke")
	actionStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	actionStroke.Color = COLOR.goldLight
	actionStroke.Thickness = 1.5
	actionStroke.Parent = action
	local actionFn: (() -> ())? = nil
	action.Activated:Connect(function()
		if actionFn then
			actionFn()
		end
	end)

	-- Layout ---------------------------------------------------------------------------------------------------------
	local statusOn = true
	local mode = "game"
	local titleText = "VAELTHORN"
	local scale = 1
	local width = SIZE.panelWidth

	local function layoutPanel()
		local y = PAD_TOP
		status.Visible = statusOn
		percent.Visible = statusOn
		if statusOn then
			status.Position = UDim2.fromOffset(PAD_SIDE, y)
			status.Size = UDim2.new(1, -PAD_SIDE * 2 - 70, 0, STATUS_H)
			percent.Position = UDim2.new(1, -PAD_SIDE - 70, 0, y)
			percent.Size = UDim2.fromOffset(70, STATUS_H)
			y += STATUS_H + 8
		end
		track.Position = UDim2.fromOffset(PAD_SIDE, y)
		track.Size = UDim2.new(1, -PAD_SIDE * 2, 0, TRACK_H)
		y += TRACK_H + 10
		tip.Position = UDim2.fromOffset(PAD_SIDE, y)
		tip.Size = UDim2.new(1, -PAD_SIDE * 2, 0, TIP_H)
		y += TIP_H + PAD_BOTTOM
		if action.Visible then
			action.Position = UDim2.new(0.5, 0, 0, y)
			action.Size = UDim2.fromOffset(ACTION_W, ACTION_H)
			y += ACTION_H + PAD_BOTTOM
		end
		panel.Size = UDim2.fromOffset(width, y)
	end

	local function fitTitle()
		local available = math.max(200, root.AbsoluteSize.X / scale * 0.92)
		local size = if mode == "game" then SIZE.title elseif mode == "map" then SIZE.mapTitle else SIZE.notice
		while size > SIZE.titleMin and displayWidth(titleText, size) > available do
			size -= 2
		end
		title.TextSize = size
		halo.TextSize = size
		titleBox.Size = UDim2.new(1, 0, 0, size + 12)
	end

	local function layout()
		local screen = root.AbsoluteSize
		if screen.X <= 0 or screen.Y <= 0 then
			return
		end
		-- P5: never under the base sizes (a phone), larger on big screens
		scale = math.clamp(math.min(screen.X / 1280, screen.Y / 720), 1, 1.6)
		headScale.Scale = scale
		panelScale.Scale = scale
		headline.Size = UDim2.fromOffset(math.floor(screen.X / scale * 0.92), 0)
		width = math.floor(math.min(SIZE.panelWidth, screen.X / scale - 48))
		-- a low phone screen: the headline moves up so it never meets the panel
		headline.Position = UDim2.fromScale(0.5, if screen.Y / scale < 480 then 0.34 else 0.4)
		fitTitle()
		layoutPanel()
	end
	root:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)

	-- Animation ------------------------------------------------------------------------------------------------------
	local shown = 0
	local goalValue = 0
	local goalFn: (() -> number)? = nil
	RunService.RenderStepped:Connect(function(dt: number)
		if not gui.Enabled then
			return
		end
		local goal = if goalFn then goalFn() else goalValue
		shown += (goal - shown) * math.min(1, dt * 4)
		fill.Size = UDim2.fromScale(math.clamp(shown, 0, 1), 1)
		percent.Text = `{math.floor(math.clamp(shown, 0, 1) * 100 + 0.5)}%`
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

	-- API ------------------------------------------------------------------------------------------------------------
	local gate = {} :: Gate
	gate.gui = gui

	local subToken = 0
	function gate.setTagline(text: string?)
		subToken += 1
		local token = subToken
		if not text or text == "" then
			TweenService:Create(sub, TweenInfo.new(0.3), { TextTransparency = 1 }):Play()
			return
		end
		if sub.Text == text and sub.TextTransparency < 0.5 then
			return
		end
		if sub.Text ~= "" and sub.TextTransparency < 0.5 then
			TweenService:Create(sub, TweenInfo.new(0.25), { TextTransparency = 1 }):Play()
			task.delay(0.25, function()
				if token == subToken then
					sub.Text = text
					TweenService:Create(sub, TweenInfo.new(0.5), { TextTransparency = 0 }):Play()
				end
			end)
		else
			sub.Text = text
			sub.TextTransparency = 1
			TweenService:Create(sub, TweenInfo.new(0.5), { TextTransparency = 0 }):Play()
		end
	end

	local function setHead(newMode: string, text: string, subText: string?, subColor: Color3?)
		mode = newMode
		titleText = text
		local useLogo = newMode == "game" and Data.LOGO > 0
		logo.Visible = useLogo
		titleBox.Visible = not useLogo
		title.Text = text
		halo.Text = text
		halo.Visible = newMode ~= "notice"
		ornament.Visible = newMode ~= "notice"
		sub.TextColor3 = subColor or COLOR.muted
		sub.FontFace = if newMode == "map" then BODY_BOLD else BODY
		fitTitle()
		gate.setTagline(subText)
	end

	function gate.setGame(tagline: string?)
		setHead("game", "VAELTHORN", tagline, nil)
	end

	function gate.setMap(text: string, subText: string?, subColor: Color3?)
		setHead("map", text, subText, subColor)
	end

	function gate.setNotice(text: string, subText: string?)
		setHead("notice", text, subText, nil)
	end

	local backdropId: number? = nil
	function gate.setBackdrop(id: number?)
		local want = if id and id > 0 then id else nil
		if want == backdropId then
			return
		end
		backdropId = want
		if not want then
			TweenService:Create(backdrop, TweenInfo.new(0.4), { ImageTransparency = 1 }):Play()
			return
		end
		backdrop.ImageTransparency = 1
		backdrop.Image = `rbxassetid://{want}`
		task.spawn(function()
			pcall(function()
				ContentProvider:PreloadAsync({ backdrop })
			end)
			if backdropId == want and backdrop.IsLoaded then
				TweenService:Create(backdrop, TweenInfo.new(0.8), { ImageTransparency = 0.05 }):Play()
			end
		end)
	end

	function gate.setPanel(visible: boolean, withStatus: boolean)
		panel.Visible = visible
		statusOn = withStatus
		layoutPanel()
	end

	function gate.setStatus(text: string)
		status.Text = text
	end

	function gate.setGoal(fn: (() -> number)?)
		goalFn = fn
	end

	function gate.setProgress(value: number)
		goalFn = nil
		goalValue = value
		shown = value
	end

	function gate.progress(): number
		return shown
	end

	function gate.setAction(text: string?, fn: (() -> ())?)
		actionFn = fn
		action.Text = text or ""
		action.Visible = text ~= nil
		layoutPanel()
	end

	local tipToken = 0
	local tipOn = false
	function gate.setTip(text: string?)
		tipToken += 1
		local token = tipToken
		if not text or text == "" then
			tipOn = false
			TweenService:Create(tip, TweenInfo.new(0.3), { TextTransparency = 1 }):Play()
			return
		end
		tipOn = true
		local delay = if tip.TextTransparency < 0.9 then 0.3 else 0
		if delay > 0 then
			TweenService:Create(tip, TweenInfo.new(delay), { TextTransparency = 1 }):Play()
		end
		task.delay(delay, function()
			if token ~= tipToken then
				return
			end
			tip.Text = text
			TweenService:Create(tip, TweenInfo.new(0.5), { TextTransparency = 0.05 }):Play()
		end)
	end

	function gate.tipShown(): boolean
		return tipOn
	end

	local fadeToken = 0
	local wanted = false
	function gate.show(fade: number)
		fadeToken += 1
		wanted = true
		gui.Enabled = true
		layout()
		TweenService:Create(root, TweenInfo.new(fade, Enum.EasingStyle.Quad), { GroupTransparency = 0 }):Play()
	end

	function gate.hide(fade: number, done: (() -> ())?)
		fadeToken += 1
		local token = fadeToken
		wanted = false
		local tween = TweenService:Create(root, TweenInfo.new(fade, Enum.EasingStyle.Quad), { GroupTransparency = 1 })
		tween.Completed:Connect(function()
			if token == fadeToken then
				gui.Enabled = false
				if done then
					done()
				end
			end
		end)
		tween:Play()
	end

	function gate.isShown(): boolean
		return wanted and gui.Enabled
	end

	-- "game", "map" or "notice": what the headline shows now
	function gate.mode(): string
		return mode
	end

	gate.setGame(nil)
	layoutPanel()
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	layout()
	return gate
end

return Gate
