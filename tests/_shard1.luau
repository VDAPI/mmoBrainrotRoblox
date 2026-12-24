--!strict
-- Runs every tests/*.spec.luau with Lune: `lune run tests/run.luau`. Exit code 1 on any failure.
-- Optional filters: `lune run tests/run.luau boss loot` runs only specs whose file name contains one of the words.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Test = require("./Test")

local specs = {}
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+%.spec)%.luau$")
	local wanted = name ~= nil and ({["actionfx.spec"]=true,["anatomy.spec"]=true,["areaspawns.spec"]=true,["arenaqueue.spec"]=true,["ashengrounds.spec"]=true,["autopotion.spec"]=true,["balance1_20.spec"]=true,["bastion.spec"]=true,["bipedclips.spec"]=true,["blockerguard.spec"]=true,["boneclip.spec"]=true,["bossfights.spec"]=true,["bosshalls.spec"]=true,["bossschedule.spec"]=true,["burn.spec"]=true,["caveambience.spec"]=true,["caveplan.spec"]=true,["championsquare.spec"]=true,["charactersections.spec"]=true,["chill.spec"]=true,["classkit.spec"]=true,["clipfit.spec"]=true,["coin.spec"]=true,["cosmetics2.spec"]=true,["damage.spec"]=true,["dayroute.spec"]=true,["depsort.spec"]=true,["duelspot.spec"]=true,["effectorder.spec"]=true,["eliteinfo.spec"]=true,["eventcalendar.spec"]=true,["expreset.spec"]=true,["fieldwatch.spec"]=true,["filmpath.spec"]=true,["flyermotion.spec"]=true,["frontline.spec"]=true,["gait.spec"]=true,["gathermesh.spec"]=true,["globalbalance.spec"]=true,["guild.spec"]=true,["hazards.spec"]=true,["healercrown.spec"]=true,["homestead.spec"]=true,["hudlayout.spec"]=true,["hudsummary.spec"]=true,["hunterfix.spec"]=true,["hunternodes.spec"]=true,["huntervenom.spec"]=true,["itembadge.spec"]=true,["itemicons.spec"]=true,["keybinds.spec"]=true,["lairs.spec"]=true,["layeredlook.spec"]=true,["levelband.spec"]=true,["lmvfx.spec"]=true,["loginreward.spec"]=true,["lookshop.spec"]=true,["lootcomfort.spec"]=true,["lowhp.spec"]=true,["mailterms.spec"]=true,["maprelief.spec"]=true,["mark.spec"]=true,["meadowsterrain.spec"]=true,["monstercast.spec"]=true,["mounts.spec"]=true,["nameplate.spec"]=true,["net.spec"]=true,["npcassetfit.spec"]=true,["npcoffer.spec"]=true,["onboarding.spec"]=true,["outposts.spec"]=true,["parterre.spec"]=true,["partyview.spec"]=true,["paths.spec"]=true,["perf.spec"]=true,["petrigs.spec"]=true,["plazadress.spec"]=true,["potionfallback.spec"]=true,["previewturn.spec"]=true,["pursuit.spec"]=true,["quays.spec"]=true,["questfocus.spec"]=true,["questrows.spec"]=true,["questthings.spec"]=true,["rarityframe.spec"]=true,["regionrim.spec"]=true,["respawn.spec"]=true,["rigidmotion.spec"]=true,["runes.spec"]=true,["season.spec"]=true,["sfx.spec"]=true,["shoppayload.spec"]=true,["sidequests.spec"]=true,["skilljuice.spec"]=true,["skills.spec"]=true,["socialshort.spec"]=true,["stallsigns.spec"]=true,["statplan.spec"]=true,["stoneplaces.spec"]=true,["sun.spec"]=true,["telegraph.spec"]=true,["textcaps.spec"]=true,["titles.spec"]=true,["town.spec"]=true,["towngen.spec"]=true,["townsigns.spec"]=true,["townwall.spec"]=true,["trade.spec"]=true,["treearcanist.spec"]=true,["trylook.spec"]=true,["uiart.spec"]=true,["uitheme.spec"]=true,["vigilance.spec"]=true,["wallstairs.spec"]=true,["warrior_champion.spec"]=true,["weeklyoffer.spec"]=true,["windowrules.spec"]=true,["world_crow_field.spec"]=true,["world_hrimvald_barrow.spec"]=true,["world_rabbit_glade.spec"]=true,["worldboss.spec"]=true,["worldlayout.spec"]=true,["worldregions.spec"]=true} :: any)[name] == true
	for _, word in process.args do
		if name and string.find(string.lower(name), string.lower(word), 1, true) then
			wanted = true
		end
	end
	if name and wanted then
		table.insert(specs, name)
	end
end
table.sort(specs)

for _, spec in specs do
	local ok, err = pcall(function()
		(require :: any)(`./{spec}`)
	end)
	if not ok then
		Test.describe(spec, function()
			Test.it("loads", function()
				error(err, 0)
			end)
		end)
	end
end

print(`ran {#specs} spec files`)
process.exit(if Test.report() > 0 then 1 else 0)
