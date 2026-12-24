--!strict
-- Runs every tests/*.spec.luau with Lune: `lune run tests/run.luau`. Exit code 1 on any failure.
-- Optional filters: `lune run tests/run.luau boss loot` runs only specs whose file name contains one of the words.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Test = require("./Test")

local specs = {}
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+%.spec)%.luau$")
	local wanted = name ~= nil and ({["alchemy.spec"]=true,["areaarrival.spec"]=true,["arenaend.spec"]=true,["arttiers.spec"]=true,["attackpose.spec"]=true,["backpackpages.spec"]=true,["baredit.spec"]=true,["biggerplaces.spec"]=true,["blessings.spec"]=true,["bodygroups.spec"]=true,["bosscast.spec"]=true,["bossgates.spec"]=true,["bossmechanics.spec"]=true,["bounty.spec"]=true,["cameralease.spec"]=true,["cavemodels.spec"]=true,["caveterrain.spec"]=true,["character.spec"]=true,["chat.spec"]=true,["cityseason.spec"]=true,["classvendors.spec"]=true,["coast.spec"]=true,["contracts.spec"]=true,["crossbow.spec"]=true,["data.spec"]=true,["deathrecap.spec"]=true,["dragon.spec"]=true,["duskwood.spec"]=true,["effectstack.spec"]=true,["emotesmooth.spec"]=true,["experiment.spec"]=true,["faith.spec"]=true,["fillers.spec"]=true,["fishingspots.spec"]=true,["format.spec"]=true,["frostpeak_homes.spec"]=true,["gate.spec"]=true,["gearlayout.spec"]=true,["greens.spec"]=true,["guildprogress.spec"]=true,["headbudget.spec"]=true,["hex.spec"]=true,["hrimvaldplaza.spec"]=true,["hudreveal.spec"]=true,["hudzones.spec"]=true,["huntermarksman.spec"]=true,["huntersnare.spec"]=true,["intercept.spec"]=true,["itemcompare.spec"]=true,["itemvalue.spec"]=true,["kitcollision.spec"]=true,["lands.spec"]=true,["leash.spec"]=true,["levellock.spec"]=true,["localization.spec"]=true,["lookhistory.spec"]=true,["looktiles.spec"]=true,["lootshapes.spec"]=true,["mage.spec"]=true,["maplooks.spec"]=true,["maproute.spec"]=true,["meadows.spec"]=true,["monsterassets.spec"]=true,["monstermove.spec"]=true,["namedelement.spec"]=true,["navpath.spec"]=true,["noemoji.spec"]=true,["npcmarks.spec"]=true,["npcpose.spec"]=true,["outfitcolors.spec"]=true,["paidgold.spec"]=true,["partyfinder.spec"]=true,["pathops.spec"]=true,["paywall.spec"]=true,["petframe.spec"]=true,["phonecontrols.spec"]=true,["portals.spec"]=true,["premium.spec"]=true,["profilecompare.spec"]=true,["quadheavy.spec"]=true,["questbudget.spec"]=true,["questpath.spec"]=true,["questtalk.spec"]=true,["rankingsfetch.spec"]=true,["records.spec"]=true,["requestguard.spec"]=true,["rewardtally.spec"]=true,["rng.spec"]=true,["schedule.spec"]=true,["sectionfold.spec"]=true,["shock.spec"]=true,["shopshort.spec"]=true,["skillaim.spec"]=true,["skillpoints.spec"]=true,["smith.spec"]=true,["spawnroll.spec"]=true,["statebatch.spec"]=true,["statusauras.spec"]=true,["storyguide.spec"]=true,["targetcycle.spec"]=true,["teleportstone.spec"]=true,["tiercrest.spec"]=true,["topband.spec"]=true,["townfields.spec"]=true,["townperf.spec"]=true,["townterrain.spec"]=true,["trackerfold.spec"]=true,["transmog.spec"]=true,["treelayout.spec"]=true,["tutorial.spec"]=true,["uiframe.spec"]=true,["vfxmesh.spec"]=true,["wagonlist.spec"]=true,["wardrobeshelf.spec"]=true,["warriorhooks.spec"]=true,["wikidump.spec"]=true,["world.spec"]=true,["world_giants_hold.spec"]=true,["world_land_models.spec"]=true,["world_wolf_den.spec"]=true,["worldfiller.spec"]=true,["worldmapview.spec"]=true} :: any)[name] == true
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
