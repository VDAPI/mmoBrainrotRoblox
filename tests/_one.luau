local process = require("@lune/process")
local Test = require("./Test")
for _, spec in process.args do
	local ok, err = pcall(function()
		(require :: any)(`./{spec}`)
	end)
	if not ok then
		print("LOAD FAIL", spec, err)
	end
end
process.exit(if Test.report() > 0 then 1 else 0)
