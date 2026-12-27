-- Opens every NPC, every NPC service and every window one after another and takes a picture of each (names npc_<id>,
-- svc_<npc>_<service>, win_<id>). Piped into do.sh; PART "a" = NPCs and services, "b" = windows.
local NC = C.require(C.client.Controllers.NpcController)
local WM = wm()
local Npcs = C.require(C.RS.Shared.Data.Npcs)
local function act(fn)
	C.Fake.task.spawn(function()
		local ok, err = pcall(fn)
		if not ok then
			print("ERROR", err)
		end
	end)
end
local function clear()
	act(function()
		WM.DismissModals()
		WM.CloseAll()
	end)
	H.run(0.5)
end
if PART == "a" then
	for i, def in Npcs.list do
		if def.decoration or (FROM and (i < FROM or i > TO)) then
			continue
		end
		act(function()
			NC.Talk(def.id)
		end)
		H.run(1.2)
		shot(`npc_{def.id}`)
		for _, service in def.services do
			if service == "talk" or service == "story" or service == "heal" or service == "vendors" then
				continue
			end
			act(function()
				NC.Talk(def.id)
			end)
			H.run(0.4)
			act(function()
				NC.OpenService(service)
			end)
			H.run(1.5)
			shot(`svc_{def.id}_{service}`)
			clear()
		end
		clear()
	end
else
	local ids = WM.Ids()
	table.sort(ids)
	for i, id in ids do
		if FROM and (i < FROM or i > TO) then
			continue
		end
		open(id, 1.6)
		shot(`win_{id}`)
		clear()
	end
end
report(400)
