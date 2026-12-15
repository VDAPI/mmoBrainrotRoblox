--!strict
-- Champion's Tournament messages between servers (S130, DESIGN-17 §8): one MessagingService topic
-- (Config.Tourney.topic) with { op = "open" | "cancel", id, b, s }: a bracket of tournament `id` got its server (the
-- record in Tourney/Store has the code and the players) or was cancelled. Never player lists or codes (1 KB limit;
-- they live in the record). A message is handled here at once and sent to the others; the echo is ignored by `s`
-- (this server's id), the wzór of Guild/Bus. Best effort: without MessagingService (Studio, an error) only this server
-- hears it, and world servers read the records themselves twice (TourneyService, Config.Tourney.recheck). Every
-- Roblox call in pcall; the in-memory path (no subscription, a local call) is the fake.
-- S131: op "force" { id, t = start } (admin /tourney force): a real tournament forced on every server that hears it
-- (`b` is empty); a server started after the message does not know it.
-- 2026-12-15 turniej_wdr (audit P5, "live" on every server): op "live" { id, b = the lead bracket, l = Live }: a
-- semifinal or the final of a tournament server started or ended (two names, a score; well under 1 KB).

local HttpService = game:GetService("HttpService")
local MessagingService = game:GetService("MessagingService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Log = require(ReplicatedStorage.Shared.Util.Log)

local log = Log.new("TourneyBus")

-- r = "semi" | "final", m = the match id, a / z = the two names, w = the winner's name once over, sc = its score
-- ("2:1"), f = the field, g = the level range
export type Live = { r: string, m: number, a: string, z: string, w: string?, sc: string?, f: number?, g: string }
export type Message = {
	op: "open" | "cancel" | "force" | "live",
	id: string,
	b: string,
	s: string?,
	t: number?,
	l: Live?,
}

local Bus = {}

Bus.ServerId = HttpService:GenerateGUID(false)

local handler: (message: Message) -> () = function(_message: Message) end
local subscribed = false
local warned: { [string]: boolean } = {}

local function warnOnce(what: string, err: any)
	if not warned[what] then
		warned[what] = true
		log:warn("%s unavailable (%s): tournament messages stay on this server", what, tostring(err))
	end
end

local function short(v: any, max: number): string?
	return if type(v) == "string" and #v <= max then v else nil
end

local function parseLive(l: any): Live?
	if type(l) ~= "table" or (l.r ~= "semi" and l.r ~= "final") or type(l.m) ~= "number" then
		return nil
	end
	local a, z, g = short(l.a, 40), short(l.z, 40), short(l.g, 16)
	if not a or not z or not g then
		return nil
	end
	return {
		r = l.r :: string,
		m = l.m,
		a = a,
		z = z,
		w = short(l.w, 40),
		sc = short(l.sc, 8),
		f = if type(l.f) == "number" then l.f else nil,
		g = g,
	}
end

local function parse(data: any): Message?
	if
		type(data) ~= "table"
		or (data.op ~= "open" and data.op ~= "cancel" and data.op ~= "force" and data.op ~= "live")
	then
		return nil
	end
	if type(data.id) ~= "string" or #data.id > 32 or type(data.b) ~= "string" or #data.b > 16 then
		return nil
	end
	if data.op == "force" and type(data.t) ~= "number" then
		return nil
	end
	local live = if data.op == "live" then parseLive(data.l) else nil
	if data.op == "live" and live == nil then
		return nil
	end
	return {
		op = data.op,
		id = data.id,
		b = data.b,
		s = if type(data.s) == "string" then data.s else nil,
		t = if type(data.t) == "number" then data.t else nil,
		l = live,
	}
end

-- Sets the handler and subscribes (yields; once). `online` = false (the local mode, Studio): only local calls.
function Bus.start(onMessage: (message: Message) -> (), online: boolean)
	handler = onMessage
	if subscribed or not online or RunService:IsStudio() then
		return
	end
	subscribed = true
	local ok, err = pcall(function()
		return MessagingService:SubscribeAsync(Config.Tourney.topic, function(packet)
			local message = parse(packet.Data)
			if message and message.s ~= Bus.ServerId then
				handler(message)
			end
		end)
	end)
	if not ok then
		subscribed = false
		warnOnce("MessagingService", err)
	end
end

-- Handles the message here at once and sends it to the other servers (when `online`).
function Bus.publish(message: Message, online: boolean)
	message.s = Bus.ServerId
	task.spawn(handler, message)
	if not online or RunService:IsStudio() then
		return
	end
	task.spawn(function()
		local ok, err = pcall(function()
			MessagingService:PublishAsync(Config.Tourney.topic, message)
		end)
		if not ok then
			warnOnce("MessagingService", err)
		end
	end)
end

return Bus
