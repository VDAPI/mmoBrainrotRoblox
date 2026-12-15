--!strict
-- The one way the UI calls a server function and reports a refusal: Net.Invoke, then on failure the error sound and
-- the error toast with the server's key (error.internal when it sent none). Cleanup 2026-12-12: replaced ~50 local
-- `invoke` copies and inline "error sound + toast" pairs in controllers and windows.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Sounds)
local Text = require(script.Parent.Text)
local Toast = require(script.Parent.Components.Toast)

local NetCall = {}

-- The error sound and the error toast for a refused call (`args` fill the text's {placeholders}).
function NetCall.fail(err: string?, args: { [string]: any }?)
	Sounds.play("error")
	Toast.push(Text.now(err or "error.internal", args), "error")
end

-- Calls `name`; on a refusal reports it (a table after the key fills the text's {placeholders}, audit 2026-12-15).
-- Returns whether the server accepted.
function NetCall.invoke(name: string, ...: any): boolean
	local ok, err, args = Net.Invoke(name, ...)
	if not ok then
		NetCall.fail(err, if type(args) == "table" then args else nil)
	end
	return ok
end

-- As invoke, plus the handler's third value (the result a handler sends after `(ok, errorKey)`).
function NetCall.invokeExtra(name: string, ...: any): (boolean, any)
	local ok, err, extra = Net.Invoke(name, ...)
	if not ok then
		NetCall.fail(err)
	end
	return ok, extra
end

return NetCall
