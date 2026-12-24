--!strict
-- Runs every tests/*.spec.luau with Lune: `lune run tests/run.luau`. Exit code 1 on any failure.
-- Optional filters: `lune run tests/run.luau boss loot` runs only specs whose file name contains one of the words.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Test = require("./Test")

local specs = {}
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+%.spec)%.luau$")
	local wanted = name ~= nil and ({["admin.spec"]=true,["angler.spec"]=true,["arena.spec"]=true,["artassets.spec"]=true,["attackbody.spec"]=true,["autoquality.spec"]=true,["balancemodel.spec"]=true,["bestiary.spec"]=true,["bipedrigs.spec"]=true,["bloodmoon.spec"]=true,["boneroles.spec"]=true,["bossfx.spec"]=true,["bossloot.spec"]=true,["bossstyles.spec"]=true,["cameraclear.spec"]=true,["cavelight.spec"]=true,["caverooms.spec"]=true,["channel.spec"]=true,["chasetest.spec"]=true,["citylandmarks.spec"]=true,["classlooks.spec"]=true,["clothsway.spec"]=true,["companion.spec"]=true,["cosmeticstyles.spec"]=true,["damagetext.spec"]=true,["daystreak.spec"]=true,["dialogue.spec"]=true,["dungeonrules.spec"]=true,["effectreroll.spec"]=true,["emoteclip.spec"]=true,["exp.spec"]=true,["facekit.spec"]=true,["fightstats.spec"]=true,["fishatlas.spec"]=true,["footing.spec"]=true,["frostpeak.spec"]=true,["gardenkit.spec"]=true,["gatherspot.spec"]=true,["glyphs.spec"]=true,["guildbonus.spec"]=true,["headb.spec"]=true,["healertrunk.spec"]=true,["horizon.spec"]=true,["hudmenu.spec"]=true,["hudtips.spec"]=true,["hunterfocus.spec"]=true,["hunterscout.spec"]=true,["huntshop.spec"]=true,["itembest.spec"]=true,["items.spec"]=true,["kit.spec"]=true,["lakidookola.spec"]=true,["leaderboard.spec"]=true,["levelcurves.spec"]=true,["locale.spec"]=true,["lookdump.spec"]=true,["lookshots.spec"]=true,["lootlook.spec"]=true,["luck.spec"]=true,["mapedge.spec"]=true,["maprim.spec"]=true,["market.spec"]=true,["minimapworld.spec"]=true,["monstermind.spec"]=true,["music.spec"]=true,["namerules.spec"]=true,["newitems.spec"]=true,["npclook.spec"]=true,["npcplates.spec"]=true,["openworld.spec"]=true,["packmove.spec"]=true,["party.spec"]=true,["passterrain.spec"]=true,["pathview.spec"]=true,["petbonuses.spec"]=true,["petwander.spec"]=true,["portalglass.spec"]=true,["potionpress.spec"]=true,["prey.spec"]=true,["pvp.spec"]=true,["quest.spec"]=true,["questnames.spec"]=true,["questspawns.spec"]=true,["questzone.spec"]=true,["readycheck.spec"]=true,["regionterrain.spec"]=true,["returning.spec"]=true,["rigjoints.spec"]=true,["scarecrow.spec"]=true,["seasonview.spec"]=true,["sgvfx.spec"]=true,["shopsell.spec"]=true,["signspots.spec"]=true,["skillmotion.spec"]=true,["skillslotstate.spec"]=true,["spawnplaces.spec"]=true,["statcalc.spec"]=true,["statsbook.spec"]=true,["story.spec"]=true,["tableutil.spec"]=true,["telegraphcue.spec"]=true,["themekeys.spec"]=true,["tooltip.spec"]=true,["townaudit.spec"]=true,["townmodels.spec"]=true,["townsketch.spec"]=true,["townyards.spec"]=true,["traits.spec"]=true,["treedestroyer.spec"]=true,["tunnelway.spec"]=true,["uifit.spec"]=true,["unlocks.spec"]=true,["vip.spec"]=true,["wanderingmerchant.spec"]=true,["warriorguardian.spec"]=true,["weekpoints.spec"]=true,["wkfx.spec"]=true,["world_crystal_heart.spec"]=true,["world_ice_wolf_valley.spec"]=true,["world_toad_mire.spec"]=true,["worldevents.spec"]=true,["worldmap.spec"]=true,["worldseam.spec"]=true} :: any)[name] == true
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
