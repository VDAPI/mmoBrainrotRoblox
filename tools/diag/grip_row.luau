-- How the REAL weapon models sit in the hand (2026-12-25), CLIENT datamodel in Play (Studio MCP execute_luau): a row of
-- figures at rest, one per held type with its off-hand, high above the map, and the camera in front of three of them.
-- Set TIER (1, 5, 10, 15, 20) and GROUP (1..7), run, take a screenshot, run again with the next GROUP. GROUP = 0 removes
-- the row and gives the camera back. YAW turns the figures: 0 = from the front, 90 = their left side,
-- -90 = their right side, 180 = from behind. The game's own interface is hidden meanwhile.
local TIER, GROUP, YAW = 10, 1, 0
local PAIRS = {
	{ "Warrior", "sword1h", "shield" },
	{ "Warrior", "axe1h", "shield" },
	{ "Warrior", "saber1h" },
	{ "Cleric", "mace1h", "tome" },
	{ "Cleric", "flail1h", "relic" },
	{ "Cleric", "scepter", "shield" },
	{ "Warrior", "sword2h" },
	{ "Warrior", "axe2h" },
	{ "Warrior", "hammer2h" },
	{ "Warrior", "spear2h" },
	{ "Mage", "staff" },
	{ "Mage", "runestaff" },
	{ "Cleric", "holystaff" },
	{ "Mage", "wand", "orb" },
	{ "Mage", "wand", "tome" },
	{ "Hunter", "shortbow", "quiver" },
	{ "Hunter", "bow", "quiver" },
	{ "Hunter", "longbow", "quiver" },
	{ "Hunter", "crossbow", "quiver" },
	{ "Hunter", "heavycrossbow", "quiver" },
}
local NAME = "GripRow"
local AT = Vector3.new(0, 900, 0)

local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").Shared
local camera = workspace.CurrentCamera
local function interface(on: boolean)
	for _, gui in Players.LocalPlayer.PlayerGui:GetChildren() do
		if gui:IsA("ScreenGui") and (on and gui:GetAttribute("GripRow") or not on and gui.Enabled) then
			gui.Enabled = on
			gui:SetAttribute("GripRow", if on then nil else true)
		end
	end
end
local row = workspace:FindFirstChild(NAME)
if row and (GROUP == 0 or row:GetAttribute("Tier") ~= TIER) then
	row:Destroy() -- its rigs stop by themselves: they pose a model only while it has a parent
	row = nil
end
if GROUP == 0 then
	camera.CameraType = Enum.CameraType.Custom
	interface(true)
	print("[grip] row removed")
	return
end
if not row then
	local AvatarBuild = require(Shared.Util.AvatarBuild)
	local CharacterLook = require(Shared.Logic.CharacterLook)
	local Items = require(Shared.Data.Items)
	local WeaponBuild = require(Shared.Util.WeaponBuild)
	local PreviewRig = require(Players.LocalPlayer.PlayerScripts.Client.Anim.PreviewRig)
	row = Instance.new("Folder")
	row.Name = NAME
	row:SetAttribute("Tier", TIER)
	row.Parent = workspace
	for i, pair in PAIRS do
		local model = AvatarBuild.previewFigure()
		AvatarBuild.applyProcedural(model, CharacterLook.resolve({ classId = pair[1], robloxAvatar = false }), true)
		for slot, kind in { VaelthornWeapon = pair[2], VaelthornOffhand = pair[3] } do
			local id = `{kind}_{TIER}`
			local held = WeaponBuild.attach(model, kind, Color3.fromHex("#6FB7FF"), slot, Items.get(id))
			print(`[grip] {i} {id}: {if held and held:IsA("MeshPart") then held.MeshId else "Part look"}`)
		end
		model.Name = tostring(i) -- GetChildren() does not keep the order of PAIRS
		PreviewRig.prepare(model)
		model:PivotTo(CFrame.new(AT + Vector3.new(i * 7, 0, 0)))
		model.Parent = row
		PreviewRig.start(model)
	end
end
interface(false)
local middle = AT + Vector3.new((GROUP * 3 - 1) * 7, 0.2, 0)
camera.CameraType = Enum.CameraType.Scriptable
camera.CFrame = CFrame.lookAt(middle + Vector3.new(0, 1.2, -13), middle)
for _, model in row:GetChildren() do
	local i = tonumber(model.Name) :: number
	-- The other groups stand far behind, out of the picture.
	local away = if math.ceil(i / 3) == GROUP then 0 else 3000
	model:PivotTo(CFrame.new(AT + Vector3.new(i * 7, 0, away)) * CFrame.Angles(0, math.rad(YAW), 0))
end
print(`[grip] tier {TIER}, group {GROUP}: figures {GROUP * 3 - 2}-{math.min(#PAIRS, GROUP * 3)}`)
