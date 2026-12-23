--!strict
-- Plain signs on a boss hall's floor (bossy.pomysly): flat neon discs and light columns. Anchored, never in the way,
-- no hits: the bosses and their scripts draw what the fight needs with them until the halls get their models.

local ArenaSign = {}

local function sign(name: string, color: string, transparency: number, size: Vector3, at: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Shape = Enum.PartType.Cylinder
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = Color3.fromHex(color)
	part.Transparency = transparency
	part.Size = size
	part.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.rad(90))
	part.Parent = workspace
	return part
end

-- A flat disc 0.2 thick with its middle at `at`.
function ArenaSign.disc(name: string, radius: number, at: Vector3, color: string, transparency: number): Part
	return sign(name, color, transparency, Vector3.new(0.2, radius * 2, radius * 2), at)
end

-- An upright column on the floor point `at`, with a light: a sign read across the hall.
function ArenaSign.column(
	name: string,
	radius: number,
	height: number,
	at: Vector3,
	color: string,
	transparency: number
): Part
	local size = Vector3.new(height, radius * 2, radius * 2)
	local part = sign(name, color, transparency, size, at + Vector3.new(0, height / 2, 0))
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex(color)
	light.Range = 24
	light.Brightness = 3
	light.Parent = part
	return part
end

return ArenaSign
