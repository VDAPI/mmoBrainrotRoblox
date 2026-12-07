--!strict
-- Owner 2026-12-07 (Logic/HudBar): the second action of a button: a right click on PC, a touch held `hold` seconds on a
-- touch screen (the release of that touch does not click). `bind` connects it; the button's Activated handler asks
-- `swallow()` first and skips its click while it returns true.

local LongPress = {}

function LongPress.bind(scope: any, button: GuiButton, hold: number, onSecondary: () -> ()): () -> boolean
	local token = 0
	local swallowNext = false
	table.insert(
		scope,
		button.MouseButton2Click:Connect(function()
			onSecondary()
		end)
	)
	table.insert(
		scope,
		button.InputBegan:Connect(function(input: InputObject)
			if input.UserInputType ~= Enum.UserInputType.Touch then
				return
			end
			swallowNext = false
			token += 1
			local mine = token
			task.delay(hold, function()
				if token == mine then
					token += 1
					swallowNext = true
					onSecondary()
				end
			end)
		end)
	)
	table.insert(
		scope,
		button.InputEnded:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.Touch then
				token += 1
			end
		end)
	)
	return function(): boolean
		local was = swallowNext
		swallowNext = false
		return was
	end
end

return LongPress
