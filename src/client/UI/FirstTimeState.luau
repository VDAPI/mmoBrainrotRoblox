--!strict
-- start-R02 (Logic/FirstTime): the account's one-time maps on the client, `seen` (hints and cards shown once) and
-- `unlockFresh` (the "!" of unlocked HUD views). A change shows at once (a local copy) and goes to the server through
-- SetSetting a moment later, the latest map of each setting in one send (SetSetting allows 2 a second); a send the
-- rate limit dropped is sent again until the saved map agrees.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local FirstTime = require(ReplicatedStorage.Shared.Logic.FirstTime)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.State)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Flags = {
	-- the map now (the local change until the saved one agrees)
	Value: Fusion.Computed<{ [string]: boolean }>,
	has: (key: string) -> boolean,
	set: (key: string, on: boolean) -> (),
}

local scope = Fusion.scoped(Fusion)

local SEND_DELAY = 0.6
local RETRY = 3

local function flags(name: string): Flags
	local saved = State.Value({ "account", "settings", name })
	local live = scope:Value(nil :: { [string]: boolean }?)
	local queued = false
	scope:Observer(saved):onChange(function()
		local now = Fusion.peek(live)
		if now and FirstTime.same(now, Fusion.peek(saved)) then
			live:set(nil)
		end
	end)
	local value = scope:Computed(function(use): { [string]: boolean }
		local now = use(live)
		if now then
			return now
		end
		local map = use(saved)
		return if type(map) == "table" then map else {}
	end)
	local function send()
		if queued then
			return
		end
		queued = true
		task.delay(SEND_DELAY, function()
			queued = false
			local now = Fusion.peek(live)
			if now == nil then
				return
			end
			Net.Send("SetSetting", name, now)
			task.delay(RETRY, function()
				local still = Fusion.peek(live)
				if still ~= nil and not FirstTime.same(still, Fusion.peek(saved)) then
					send()
				end
			end)
		end)
	end
	local out: Flags = {
		Value = value,
		has = function(key: string): boolean
			return Fusion.peek(value)[key] == true
		end,
		set = function(key: string, on: boolean)
			local now = Fusion.peek(value)
			if (now[key] == true) == on then
				return
			end
			live:set(FirstTime.with(now, key, on))
			send()
		end,
	}
	return out
end

return table.freeze({
	Seen = flags("seen"),
	Fresh = flags("unlockFresh"),
})
