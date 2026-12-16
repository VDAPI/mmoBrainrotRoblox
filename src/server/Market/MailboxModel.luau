--!strict
-- The mailbox (audyt-spolecznosc 2026-12-15, P3): a small model for a point of Data/Mailboxes, in the "cool dusk"
-- style (docs/wyglad/STYL.md: dark old wood, painted iron, a warm lantern). Seven anchored parts; only the post and the
-- box collide. Tagged "Mailbox" (MarketController puts its prompt on it and measures the distance to it).

local CollectionService = game:GetService("CollectionService")

local MailboxModel = {}

MailboxModel.TAG = "Mailbox"

local WOOD = Color3.fromRGB(58, 42, 30)
local IRON = Color3.fromRGB(92, 34, 30) -- painted iron, a deep oxblood red
local BRASS = Color3.fromRGB(176, 136, 70)
local LIGHT = Color3.fromRGB(255, 183, 102)

local function part(model: Model, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = model
	return p
end

-- `feet`: the ground point the post stands on; `yaw` in degrees (the slot faces local -Z).
function MailboxModel.build(id: string, feet: Vector3, yaw: number, parent: Instance): Model
	local model = Instance.new("Model")
	model.Name = id
	local base = CFrame.new(feet) * CFrame.Angles(0, math.rad(yaw), 0)
	local post = part(model, "Post", Vector3.new(0.6, 4.6, 0.6), base * CFrame.new(0, 2.3, 0), WOOD, Enum.Material.Wood)
	post.CanCollide = true
	local box = part(model, "Box", Vector3.new(2.2, 1.8, 1.6), base * CFrame.new(0, 5.1, 0), IRON, Enum.Material.Metal)
	box.CanCollide = true
	box.CanQuery = true
	part(model, "Roof", Vector3.new(2.6, 0.3, 2), base * CFrame.new(0, 6.15, 0), WOOD, Enum.Material.Wood)
	part(model, "Slot", Vector3.new(1.2, 0.16, 0.08), base * CFrame.new(0, 5.5, -0.82), BRASS, Enum.Material.Metal)
	part(model, "Arm", Vector3.new(1.4, 0.2, 0.2), base * CFrame.new(1.5, 6.4, 0), BRASS, Enum.Material.Metal)
	local lamp =
		part(model, "Lantern", Vector3.new(0.5, 0.7, 0.5), base * CFrame.new(2.05, 5.9, 0), LIGHT, Enum.Material.Neon)
	local light = Instance.new("PointLight")
	light.Color = LIGHT
	light.Range = 12
	light.Brightness = 1.2
	light.Shadows = false
	light.Parent = lamp
	part(model, "Cap", Vector3.new(0.7, 0.16, 0.7), base * CFrame.new(2.05, 6.33, 0), WOOD, Enum.Material.Wood)
	model.PrimaryPart = box
	model:SetAttribute("MailboxId", id)
	CollectionService:AddTag(model, MailboxModel.TAG)
	model.Parent = parent
	return model
end

return MailboxModel
