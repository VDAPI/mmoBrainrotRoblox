--!strict
-- Runs every tests/*.spec.luau with Lune: `lune run tests/run.luau`. Exit code 1 on any failure.
-- Optional filters: `lune run tests/run.luau boss loot` runs only specs whose file name contains one of the words.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Test = require("./Test")

local specs = {}
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+%.spec)%.luau$")
	local wanted = name ~= nil and ({["achievements.spec"]=true,["ambush.spec"]=true,["areaprofiles.spec"]=true,["arenamodel.spec"]=true,["ashen.spec"]=true,["autogrind.spec"]=true,["balance.spec"]=true,["basicblow.spec"]=true,["binding.spec"]=true,["block.spec"]=true,["bodylooks.spec"]=true,["bosscasts.spec"]=true,["bossgestures.spec"]=true,["bossmotions.spec"]=true,["bridgemodels.spec"]=true,["castlecliff.spec"]=true,["cavemouth.spec"]=true,["cavetunnel.spec"]=true,["characterlife.spec"]=true,["chatchannels.spec"]=true,["classintro.spec"]=true,["clericdrawbacks.spec"]=true,["codes.spec"]=true,["cosmeticlights.spec"]=true,["dailies.spec"]=true,["daycycle.spec"]=true,["deposit.spec"]=true,["drawbridge.spec"]=true,["duskwoodhomes.spec"]=true,["elite2loot.spec"]=true,["equipfit.spec"]=true,["expfreeze.spec"]=true,["farmland.spec"]=true,["filmactors.spec"]=true,["fishpose.spec"]=true,["friends.spec"]=true,["fury.spec"]=true,["gatherlayout.spec"]=true,["gearpower.spec"]=true,["guidepointer.spec"]=true,["hammer.spec"]=true,["headgaze.spec"]=true,["hitfeel.spec"]=true,["hudbar.spec"]=true,["hudslots.spec"]=true,["hunterfalcon.spec"]=true,["huntermomentum.spec"]=true,["huntertree.spec"]=true,["intro.spec"]=true,["itemeffects.spec"]=true,["jawhinge.spec"]=true,["kitseat.spec"]=true,["lasthits.spec"]=true,["legfold.spec"]=true,["lightblend.spec"]=true,["locomotion.spec"]=true,["looklayout.spec"]=true,["lootbags.spec"]=true,["lotpads.spec"]=true,["mailbadge.spec"]=true,["mapmarkers.spec"]=true,["mapsearch.spec"]=true,["meadowsgrounds.spec"]=true,["monsterbudget.spec"]=true,["motionkeys.spec"]=true,["namegen.spec"]=true,["neckbend.spec"]=true,["noticequeue.spec"]=true,["npcmotion.spec"]=true,["octomotion.spec"]=true,["outfitdyes.spec"]=true,["panelheader.spec"]=true,["partyluck.spec"]=true,["pathqueue.spec"]=true,["perches.spec"]=true,["petmesh.spec"]=true,["phonehud.spec"]=true,["portalshop.spec"]=true,["premiumuse.spec"]=true,["przelecze_gorne.spec"]=true,["quadmounts.spec"]=true,["questcategories.spec"]=true,["questplace.spec"]=true,["questterms.spec"]=true,["rarities.spec"]=true,["regionpass.spec"]=true,["reroll.spec"]=true,["ribbonmotion.spec"]=true,["roll.spec"]=true,["scoutrange.spec"]=true,["settingstabs.spec"]=true,["shopgroups.spec"]=true,["shorttext3.spec"]=true,["skillcostbadge.spec"]=true,["skillpools.spec"]=true,["social.spec"]=true,["spring.spec"]=true,["statinsight.spec"]=true,["steer.spec"]=true,["storyrewards.spec"]=true,["targethud.spec"]=true,["textargs.spec"]=true,["tiptext.spec"]=true,["tourney.spec"]=true,["townfurniture.spec"]=true,["townplaces.spec"]=true,["towntrees.spec"]=true,["trackerplan.spec"]=true,["tree.spec"]=true,["trophies.spec"]=true,["tutorialraid.spec"]=true,["uipalette.spec"]=true,["vfxtextures.spec"]=true,["walkstall.spec"]=true,["warrior_berserker.spec"]=true,["waterfall.spec"]=true,["wikimap.spec"]=true,["world_bear_ravine.spec"]=true,["world_halls.spec"]=true,["world_old_oakwood.spec"]=true,["world_yeti_caves.spec"]=true,["worldgen.spec"]=true,["worldmodels.spec"]=true} :: any)[name] == true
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
