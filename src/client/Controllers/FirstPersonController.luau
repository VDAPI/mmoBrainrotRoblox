--!strict
-- Owner 2026-12-07 ("in first person I do not see that I hit with the weapon"): Roblox's camera hides every part of
-- the own character in first person (LocalTransparencyModifier = 1), the held weapon too, because it is a part of the
-- model and not a Tool. While the camera sits in the head, this shows the forearms, the hands and the held models
-- again (main hand, off hand and what is welded under them), so swings, casts and the rest grip are seen. Runs right
-- after the camera's own update each frame. Looks only, local to this client.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local FirstPersonController = {
	Name = "FirstPersonController",
}

local SHOWN_PARTS = { "RightLowerArm", "RightHand", "LeftLowerArm", "LeftHand", "Right Arm", "Left Arm" }
local SHOWN_MODELS = { "VaelthornWeapon", "VaelthornOffhand", "VaelthornRod" } -- owner 2026-12-10: the fishing rod
local FIRST_PERSON = 1.2 -- studs from the camera to the head

local function reveal(part: Instance)
	if part:IsA("BasePart") then
		part.LocalTransparencyModifier = 0
	end
end

local function step()
	local model = Players.LocalPlayer.Character
	local camera = Workspace.CurrentCamera
	local head = model and model:FindFirstChild("Head")
	if not model or not camera or not head or not head:IsA("BasePart") then
		return
	end
	if (camera.CFrame.Position - head.Position).Magnitude > FIRST_PERSON then
		return -- the camera's own fade sets them again when it zooms out
	end
	for _, name in SHOWN_PARTS do
		local part = model:FindFirstChild(name)
		if part then
			reveal(part)
		end
	end
	for _, name in SHOWN_MODELS do
		local held = model:FindFirstChild(name)
		if held then
			reveal(held)
			for _, item in held:GetDescendants() do
				reveal(item)
			end
		end
	end
end

function FirstPersonController.Start()
	RunService:BindToRenderStep("VaelthornFirstPerson", Enum.RenderPriority.Camera.Value + 1, step)
end

return FirstPersonController
