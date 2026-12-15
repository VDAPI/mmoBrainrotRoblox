--!strict
local process = require("@lune/process")
local Test = require("./Test")
for _, spec in process.args do
	local ok, err = pcall(function()
		(require :: any)(`./{spec}.spec`)
	end)
	if not ok then
		Test.describe(spec, function()
			Test.it("loads", function()
				error(err, 0)
			end)
		end)
	end
end
process.exit(if Test.report() > 0 then 1 else 0)
