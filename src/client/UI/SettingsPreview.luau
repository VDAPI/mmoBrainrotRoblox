--!strict
-- Audit R01 (ustawienia P2): a setting's value on this client before the server has it (a volume slider while it is
-- dragged, a stepper's clicks waiting to be sent), so the sound changes at once and no click waits on the round trip.
-- UI/Screens/GameMenu writes it; SettingsController reads it over the account state and drops it once the state
-- holds the same value (`settle`).

local Preview = {}

local values: { [string]: any } = {}
local listeners: { (name: string) -> () } = {}

local function fire(name: string)
	for _, fn in listeners do
		task.spawn(fn, name)
	end
end

function Preview.set(name: string, value: any)
	if values[name] ~= value then
		values[name] = value
		fire(name)
	end
end

-- The preview of `name`, nil when the account state is current.
function Preview.get(name: string): any
	return values[name]
end

-- The account state now holds `stateValue` for `name`: a preview equal to it is done.
function Preview.settle(name: string, stateValue: any)
	if values[name] ~= nil and values[name] == stateValue then
		values[name] = nil
		fire(name)
	end
end

function Preview.clear(name: string)
	if values[name] ~= nil then
		values[name] = nil
		fire(name)
	end
end

function Preview.onChange(fn: (name: string) -> ())
	table.insert(listeners, fn)
end

return Preview
