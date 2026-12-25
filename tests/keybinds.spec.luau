--!strict
local KeybindData = require("../src/shared/Data/Keybinds")
local Keybinds = require("../src/shared/Logic/Keybinds")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function noDuplicates(overrides: any): boolean
	local seen = {}
	for _, def in KeybindData.actions do
		local key = Keybinds.key(overrides, def.id)
		if seen[key] then
			return false
		end
		seen[key] = true
	end
	return true
end

T.describe("Keybinds", function()
	T.it("defaults are allowed and unique", function()
		for _, def in KeybindData.actions do
			T.expect(KeybindData.allowed[def.default] ~= nil).toBe(true)
		end
		T.expect(noDuplicates({})).toBe(true)
	end)

	T.it("movement and system keys are reserved", function()
		for _, key in { "W", "A", "S", "D", "Space", "Escape", "Slash", "I", "O", "RightShift", "F9", "F10", "F11" } do
			T.expect(KeybindData.allowed[key]).toBeNil()
			T.expect(Keybinds.assign({}, "interact", key)).toBeNil()
		end
	end)

	-- owner 2026-12-25: who never changed the key moves to Shift, an own key stays
	T.it("sprint is on left Shift, an own key is kept", function()
		T.expect(Keybinds.key({}, "sprint")).toBe("LeftShift")
		T.expect(Keybinds.label("LeftShift")).toBe("Shift")
		T.expect(Keybinds.actionFor({}, "LeftControl")).toBeNil()
		T.expect(Keybinds.key({ sprint = "CapsLock" }, "sprint")).toBe("CapsLock")
		T.expect((Keybinds.assign({}, "sprint", "LeftControl") :: any).sprint).toBe("LeftControl")
	end)

	T.it("binds a free key", function()
		local result = Keybinds.assign({}, "interact", "R") :: any
		T.expect(result.interact).toBe("R")
		T.expect(Keybinds.key(result, "interact")).toBe("R")
	end)

	T.it("swaps with the action that used the key", function()
		local result = Keybinds.assign({}, "interact", "F") :: any
		T.expect(Keybinds.key(result, "interact")).toBe("F")
		T.expect(Keybinds.key(result, "pickup")).toBe("E")
		T.expect(noDuplicates(result)).toBe(true)
	end)

	T.it("reset to default swaps a colliding custom key back", function()
		local first = Keybinds.assign({}, "pickup", "R") :: any
		local second = Keybinds.assign(first, "win_map", "F") :: any -- F is free now
		T.expect(Keybinds.key(second, "win_map")).toBe("F")
		local reset = Keybinds.assign(second, "pickup", nil) :: any
		T.expect(Keybinds.key(reset, "pickup")).toBe("F")
		T.expect(noDuplicates(reset)).toBe(true)
	end)

	T.it("drops unknown actions and invalid saved keys", function()
		local result = Keybinds.assign({ nope = "R", interact = "W" } :: any, "pickup", "Q") :: any
		T.expect(result.nope).toBeNil()
		T.expect(result.interact).toBeNil()
		T.expect(Keybinds.assign({}, "nope", "R")).toBeNil()
	end)

	T.it("random rebinding never binds a key twice", function()
		local names = {}
		for name in KeybindData.allowed do
			table.insert(names, name)
		end
		table.sort(names)
		local overrides: any = {}
		local seed = 7
		for _ = 1, 400 do
			seed = (seed * 1103515245 + 12345) % 2147483648
			local def = KeybindData.actions[seed % #KeybindData.actions + 1]
			local key = if seed % 5 == 0 then nil else names[seed % #names + 1]
			overrides = Keybinds.assign(overrides, def.id, key) or overrides
			T.expect(noDuplicates(overrides)).toBe(true)
		end
	end)

	-- HUD R02 grupa P3 merged into walka-A's keys: F1 = yourself, F2-F5 = the party members (rows in order)
	T.it("yourself on F1, party members on F2-F5", function()
		T.expect(Keybinds.actionFor({}, "F1")).toBe("target_self")
		for i = 1, 4 do
			local def = KeybindData.get(`target_party{i}`)
			T.expect(def ~= nil).toBe(true)
			T.expect((def :: any).default).toBe(`F{i + 1}`)
			T.expect(Keybinds.actionFor({}, `F{i + 1}`)).toBe(`target_party{i}`)
			T.expect(Keybinds.label(`F{i + 1}`)).toBe(`F{i + 1}`)
		end
	end)

	T.it("labels", function()
		T.expect(Keybinds.label("One")).toBe("1")
		T.expect(Keybinds.label("Zero")).toBe("0")
		T.expect(Keybinds.label("E")).toBe("E")
	end)

	-- Audit R01 (sterowanie P7): a key is never written into a text; the HUD, the key list and the prompts show the
	-- player's own key (Keybinds.Label / {key}), so "Backpack (B)" would lie after a rebind
	T.it("texts carry no key in brackets", function()
		local keys: { string } = { "loot.pickup" }
		for _, def in KeybindData.actions do
			table.insert(keys, def.labelKey)
		end
		for _, tbl in { pl :: any, en :: any } do
			for _, key in keys do
				local text = tbl[key]
				T.expect(type(text)).toBe("string")
				T.expect(string.find(text, "%(%u%)") == nil and string.find(text, "%(Tab%)") == nil).toBe(true)
			end
		end
	end)
end)
