--!strict
-- The player's own movement input (WASD, stick, touch joystick) and its lock, over both layouts of Roblox's default
-- scripts. Play check 2026-12-29: Roblox moved the PlayerModule from PlayerScripts to StarterPlayer and dropped
-- `GetControls()`, so the old lookup found nothing and the input read as zero for good: the keys no longer took over a
-- walk ("Idź do", a clicked spot, Auto Hunt), a dodge ignored its direction and cutscenes did not lock the movement.
--   * New: StarterPlayer.PlayerModule returns { ControlModule = { Enabled } }; the input is the MoveAction (an
--     InputAction, Vector2 with Y forward) of its CharacterContext, or of the player's copy (server authority).
--   * Old: PlayerScripts.PlayerModule:GetControls() with GetMoveVector / Enable / Disable.

local Players = game:GetService("Players")
local StarterPlayer = game:GetService("StarterPlayer")

local MoveControls = {}

local player = Players.LocalPlayer
local action: InputAction? = nil
local oldControls: any = nil

local function moveAction(): InputAction?
	local found = action
	if found and found:IsDescendantOf(game) then
		return found
	end
	local module = StarterPlayer:FindFirstChild("PlayerModule")
	for _, holder in { player, module } :: { any } do
		local contexts = holder and holder:FindFirstChild("InputContexts")
		local context = contexts and contexts:FindFirstChild("CharacterContext")
		local move = context and context:FindFirstChild("MoveAction")
		if move and move:IsA("InputAction") then
			action = move
			return move
		end
	end
	return nil
end

-- The old layout's controls; asked again on every call until they are there (a slow start).
local function legacy(): any
	if oldControls == nil then
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		if module then
			local ok, result = pcall(function()
				return (require :: any)(module):GetControls()
			end)
			oldControls = if ok then result else nil
		end
	end
	return oldControls
end

-- The input relative to the camera (X right, Z back), zero without any.
function MoveControls.vector(): Vector3
	local move = moveAction()
	if move then
		local state = move:GetState()
		return if typeof(state) == "Vector2" then Vector3.new(state.X, 0, -state.Y) else Vector3.zero
	end
	local controls = legacy()
	if controls then
		local ok, vector = pcall(function()
			return controls:GetMoveVector()
		end)
		if ok and typeof(vector) == "Vector3" then
			return vector
		end
	end
	return Vector3.zero
end

-- Whether the player may move the character; false when no controls are there yet (ask again).
function MoveControls.setEnabled(on: boolean): boolean
	local module = StarterPlayer:FindFirstChild("PlayerModule")
	if module then
		local ok = pcall(function()
			(require :: any)(module).ControlModule.Enabled = on
		end)
		return ok
	end
	local controls = legacy()
	if not controls then
		return false
	end
	return (pcall(function()
		if on then
			controls:Enable()
		else
			controls:Disable()
		end
	end))
end

return MoveControls
