--!strict
-- R01 znaczniki (owner 2026-12-15, docs/zespol/questy/R01/znaczniki.md P1-P2, mockup img/znaczniki.png): the ONE quest
-- symbol over an NPC, its own BillboardGui (not text inside the name plate). The shape says the kind, the fill the state
-- (UI/NpcMarkState.look): a story shield with a gold glow, a side circle, a repeatable token, "!" to take, "?" ready
-- to hand in (green), a hollow grey outline in progress, a small grey "!" too low. Sized in studs plus a pixel floor
-- (MIN_PX), so it reads at 30-40 studs and does not swell close by; shows to the kind's distance (120 / 90 / 70 / 30).
-- "+N" beside it when the NPC has more quests. While it shows, the plate's service glyph hides (one symbol, P5).
-- Shapes are layered Frames (tests/glyphs.spec: no font glyph for a shape): an outline layer under a slightly smaller
-- fill layer of the same union of frames, so the shield (a rectangle over a diamond) keeps one clean contour.
-- Plain instances, rebuilt only when the look changes (QuestController refreshes every 1.5 s).

local NpcMarkState = require(script.Parent.NpcMarkState)
local Theme = require(script.Parent.Theme)

local QuestMarkIcon = {}

local NAME = "VaelthornQuestMark"
local STUDS = 0.75 -- the symbol's size in studs on top of MIN_PX
local MIN_PX = 30 -- the pixel floor (about 43 px at 40 studs on a 1080p screen)
local RIM = 0.08 -- the outline's width as a share of the symbol
local PLATE_OFFSET = 2.6 -- studs over the head, the name plate's (NpcController.decorate)

local function frame(parent: Instance, name: string, color: Color3, z: number): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BackgroundColor3 = color
	f.BorderSizePixel = 0
	f.ZIndex = z
	f.Parent = parent
	return f
end

local function corner(parent: Instance, radius: UDim)
	local c = Instance.new("UICorner")
	c.CornerRadius = radius
	c.Parent = parent
end

-- One layer of a shape (`grow` widens it for the outline under the fill).
local function layer(parent: Instance, shape: NpcMarkState.Shape, grow: number, color: Color3, z: number, alpha: number)
	if shape == "shield" then
		-- a rectangle with rounded top corners down to the middle of a diamond whose lower point is the tip
		local top = frame(parent, "Top", color, z)
		top.Position = UDim2.fromScale(0.5, 0.315)
		top.Size = UDim2.fromScale(0.8 + grow, 0.53 + grow)
		top.BackgroundTransparency = alpha
		corner(top, UDim.new(0.16, 0))
		local tip = frame(parent, "Tip", color, z)
		tip.Position = UDim2.fromScale(0.5, 0.58)
		tip.Size = UDim2.fromScale(0.566 + grow, 0.566 + grow)
		tip.Rotation = 45
		tip.BackgroundTransparency = alpha
		corner(tip, UDim.new(0.08, 0))
		return
	end
	local body = frame(parent, "Body", color, z)
	body.Position = UDim2.fromScale(0.5, 0.5)
	body.Size = UDim2.fromScale(0.86 + grow, 0.86 + grow)
	body.BackgroundTransparency = alpha
	corner(body, if shape == "circle" then UDim.new(0.5, 0) else UDim.new(0.24, 0))
end

local function signature(look: NpcMarkState.Look): string
	return `{look.shape}|{look.text}|{look.fill:ToHex()}|{look.rim:ToHex()}|{look.hollow}|{look.scale}|{look.more}`
end

-- Draws `look` into an icon frame (cleared first).
local function draw(icon: Frame, look: NpcMarkState.Look)
	icon:ClearAllChildren()
	if look.glow then
		local glow = frame(icon, "Glow", look.fill, 1)
		glow.Position = UDim2.fromScale(0.5, 0.5)
		glow.Size = UDim2.fromScale(1.45, 1.45)
		glow.BackgroundTransparency = 0.78
		corner(glow, UDim.new(0.5, 0))
	end
	layer(icon, look.shape, RIM * 2, look.rim, 2, 0)
	layer(icon, look.shape, 0, look.fill, 3, if look.hollow then 0.1 else 0)
	local glyph = Instance.new("TextLabel")
	glyph.Name = "Glyph"
	glyph.AnchorPoint = Vector2.new(0.5, 0.5)
	glyph.Position = UDim2.fromScale(0.5, if look.shape == "shield" then 0.45 else 0.5)
	glyph.Size = UDim2.fromScale(0.62, 0.62)
	glyph.BackgroundTransparency = 1
	glyph.Text = look.text
	glyph.TextScaled = true
	glyph.FontFace = Theme.Fonts.Display
	glyph.TextColor3 = look.ink
	glyph.TextStrokeColor3 = Theme.Shade
	glyph.TextStrokeTransparency = if look.hollow then 0.3 else 1
	glyph.ZIndex = 4
	glyph.Parent = icon
	if look.more > 0 then
		local more = Instance.new("TextLabel")
		more.Name = "More"
		more.AnchorPoint = Vector2.new(0, 0.5)
		more.Position = UDim2.fromScale(0.98, 0.2)
		more.Size = UDim2.fromScale(0.7, 0.42)
		more.BackgroundTransparency = 1
		more.Text = `+{look.more}`
		more.TextScaled = true
		more.FontFace = Theme.Fonts.BodyBold
		more.TextColor3 = if look.hollow then look.rim else look.fill
		more.TextStrokeColor3 = Theme.Shade
		more.TextStrokeTransparency = 0.1
		more.TextXAlignment = Enum.TextXAlignment.Left
		more.ZIndex = 4
		more.Parent = icon
	end
end

QuestMarkIcon.NAME = NAME -- the mark's billboard in the model (BarkController's bubble stands over it)

-- Shows the NPC's mark (`entry`, nil = none) over `head` in `model`; hides the plate's service glyph while one shows.
function QuestMarkIcon.apply(model: Model, head: BasePart, plate: Instance?, entry: any)
	local look = NpcMarkState.look(entry)
	if look and plate and plate:IsA("BillboardGui") and not plate.Enabled then
		look = nil -- a figure hidden for the character (NpcController.applyVisibility: a companion away)
	end
	local gui = model:FindFirstChild(NAME) :: BillboardGui?
	if not look then
		if gui then
			gui.Enabled = false
		end
	else
		if not gui then
			local created = Instance.new("BillboardGui")
			created.Name = NAME
			created.LightInfluence = 0
			-- owner 2026-12-17: over buildings and props like the NPC plate it sits on (the kind's distance limits it)
			created.AlwaysOnTop = true
			created.ClipsDescendants = false
			created.StudsOffsetWorldSpace = Vector3.new(0, PLATE_OFFSET, 0)
			-- the symbol's lower edge on the plate's middle: it stands where the service glyph was, over the name
			created.SizeOffset = Vector2.new(0, 0.5)
			local icon = Instance.new("Frame")
			icon.Name = "Icon"
			icon.BackgroundTransparency = 1
			icon.Size = UDim2.fromScale(1, 1)
			icon.Parent = created
			created.Parent = model
			gui = created
		end
		local billboard = gui :: BillboardGui
		billboard.Adornee = head
		billboard.Enabled = true
		billboard.MaxDistance = look.distance
		local s = look.scale
		billboard.Size = UDim2.new(STUDS * s, math.floor(MIN_PX * s), STUDS * s, math.floor(MIN_PX * s))
		local key = signature(look)
		if billboard:GetAttribute("Look") ~= key then
			billboard:SetAttribute("Look", key)
			draw(billboard:FindFirstChild("Icon") :: Frame, look)
		end
	end
	-- P5: one symbol over the NPC (the service glyph comes back once the quest is done)
	local service = plate and plate:FindFirstChild("ServiceIcon")
	if service and service:IsA("GuiObject") then
		local wanted = service:GetAttribute("Shown")
		service.Visible = look == nil and wanted ~= false
	end
end

return QuestMarkIcon
