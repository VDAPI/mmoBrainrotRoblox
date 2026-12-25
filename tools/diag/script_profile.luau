-- Script time of a running Play by function, SERVER datamodel (Studio MCP execute_luau). Profiles the client, then the
-- server, SECONDS each, and prints the costliest functions as "[profile]" lines: total ms per second of play (its own
-- calls included). Read only.
local ScriptProfiler = game:GetService("ScriptProfilerService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local SECONDS, RATE, SHOWN = 10, 1000, 45

local function report(side: string, json: string)
	-- not ScriptProfiler:DeserializeJSON: it gave every duration as 0 (2026-12-24)
	local data = HttpService:JSONDecode(json)
	local list = {}
	for _, f in data.Functions or {} do
		table.insert(list, f)
	end
	table.sort(list, function(a, b)
		return (a.TotalDuration or 0) > (b.TotalDuration or 0)
	end)
	print(`[profile] {side}: {#list} functions, {#json} bytes`)
	for i = 1, math.min(#list, SHOWN) do
		local f = list[i]
		-- durations are in microseconds
		print(
			string.format(
				"[profile] %s %7.2f ms/s  %s  %s:%s",
				side,
				(f.TotalDuration or 0) / 1000 / SECONDS,
				f.Name or "(anonymous)",
				f.Source or "?",
				tostring(f.Line or 0)
			)
		)
	end
	-- each function's own time, without what it calls: these add up to the whole (the list above counts a call in every
	-- function over it; "Client ?:0" is the script itself, the frame over all the rest)
	local own: { [number]: number } = {}
	local whole = 0
	local function count(node: any)
		for i, functionId in node.FunctionIds or {} do
			local child = (data.Nodes or {})[(node.NodeIds or {})[i]]
			if child then
				local rest = child.TotalDuration or 0
				for _, id in child.NodeIds or {} do
					local inner = (data.Nodes or {})[id]
					rest -= if inner then inner.TotalDuration or 0 else 0
				end
				own[functionId] = (own[functionId] or 0) + rest
				whole += rest
				count(child)
			end
		end
	end
	for _, c in data.Categories or {} do
		local node = (data.Nodes or {})[c.NodeId]
		if node then
			count(node)
		end
	end
	local ids = {}
	for id in own do
		table.insert(ids, id)
	end
	table.sort(ids, function(x, y)
		return own[x] > own[y]
	end)
	print(string.format("[profile] %s own time, all of it: %.1f ms/s", side, whole / 1000 / SECONDS))
	for i = 1, math.min(#ids, 40) do
		local f = (data.Functions or {})[ids[i]] or {}
		print(
			string.format(
				"[profile] %s own %7.2f ms/s  %s  %s:%s",
				side,
				own[ids[i]] / 1000 / SECONDS,
				f.Name or "(anonymous)",
				f.Source or "?",
				tostring(f.Line or 0)
			)
		)
	end
	-- who makes the packages (Fusion) work: their time by the first function of ours that called into them
	local owners: { [string]: number } = {}
	local function walk(node: any, owner: string, inside: boolean)
		for i, functionId in node.FunctionIds or {} do
			local f = (data.Functions or {})[functionId]
			local child = (data.Nodes or {})[(node.NodeIds or {})[i]]
			if f and child then
				local package = string.find(f.Source or "", "Packages", 1, true) ~= nil
				if package and not inside then
					owners[owner] = (owners[owner] or 0) + (child.TotalDuration or 0)
				end
				walk(
					child,
					if package then owner else `{f.Name or "(anonymous)"}  {f.Source or "?"}:{f.Line or 0}`,
					package
				)
			end
		end
	end
	for _, c in data.Categories or {} do
		local node = (data.Nodes or {})[c.NodeId]
		if node then
			walk(node, `(category {c.Name})`, false)
		end
	end
	local byOwner = {}
	for owner, total in owners do
		table.insert(byOwner, { owner = owner, total = total })
	end
	table.sort(byOwner, function(a, b)
		return a.total > b.total
	end)
	for i = 1, math.min(#byOwner, 20) do
		print(
			string.format(
				"[profile] %s packages for %7.2f ms/s  %s",
				side,
				byOwner[i].total / 1000 / SECONDS,
				byOwner[i].owner
			)
		)
	end
	for _, c in data.Categories or {} do
		local node = (data.Nodes or {})[c.NodeId]
		if node then
			print(
				string.format(
					"[profile] %s category %s %.2f ms/s",
					side,
					c.Name,
					(node.TotalDuration or 0) / 1000 / SECONDS
				)
			)
		end
	end
end

local function run(side: string, start: () -> (), stop: () -> (), request: () -> ())
	local got = false
	local connection = ScriptProfiler.OnNewData:Connect(function(_, json: string)
		if not got then
			got = true
			report(side, json)
		end
	end)
	start()
	task.wait(SECONDS)
	stop()
	request()
	local waited = 0
	while not got and waited < 15 do
		waited += task.wait(0.2)
	end
	connection:Disconnect()
	if not got then
		print(`[profile] {side}: no data`)
	end
end

local player = Players:GetPlayers()[1]
if player then
	run("client", function()
		ScriptProfiler:ClientStart(player, RATE)
	end, function()
		ScriptProfiler:ClientStop(player)
	end, function()
		ScriptProfiler:ClientRequestData(player)
	end)
end
run("server", function()
	ScriptProfiler:ServerStart(RATE)
end, function()
	ScriptProfiler:ServerStop()
end, function()
	ScriptProfiler:ServerRequestData()
end)
