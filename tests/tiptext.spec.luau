--!strict
-- 2026-10-21 (owner: descriptions too long): Logic/TipText, the short part and the details of a tooltip.
local T = require("./Test")
local TipText = require("../src/shared/Logic/TipText")

T.describe("TipText.compose", function()
	T.it("without details: the short text alone, no hint", function()
		T.expect(TipText.compose("Short", nil, false, "Alt: details")).toBe("Short")
		T.expect(TipText.compose("Short", "", true, "Alt: details")).toBe("Short")
	end)

	T.it("collapsed: the short text and the hint", function()
		T.expect(TipText.compose("Short", "Long text", false, "Alt: details")).toBe("Short\nAlt: details")
		T.expect(TipText.compose("Short", "Long text", false, nil)).toBe("Short")
	end)

	T.it("expanded: the short text and the details, no hint", function()
		T.expect(TipText.compose("Short", "Long text", true, "Alt: details")).toBe("Short\nLong text")
		T.expect(TipText.compose("", "Long text", true, "Alt: details")).toBe("Long text")
	end)
end)

T.describe("TipText.split", function()
	T.it("keeps the order and drops empty lines", function()
		local short, details = TipText.split({
			{ kind = "name", text = "Cleave · Rank 3/10" },
			{ kind = "shape", text = "Cone 90°" },
			{ kind = "short", text = "Hits everything in front." },
			{ kind = "heal", text = "" },
			{ kind = "cost", text = "15 energy · Cooldown 4 s" },
			{ kind = "full", text = "Long description." },
		}, TipText.SKILL_COMPACT)
		T.expect(short).toBe("Cleave · Rank 3/10\nHits everything in front.\n15 energy · Cooldown 4 s")
		T.expect(details).toBe("Cone 90°\nLong description.")
	end)

	T.it("the skill bar keeps every kind of line: compact or details, nothing lost", function()
		local kinds =
			{ "name", "unlock", "short", "shape", "cost", "costExtra", "heal", "breakpoint", "element", "full" }
		local parts: { TipText.Part } = {}
		for _, kind in kinds do
			table.insert(parts, { kind = kind, text = kind })
		end
		local short, details = TipText.split(parts, TipText.SKILL_COMPACT)
		T.expect(TipText.lineCount(short) + TipText.lineCount(details)).toBe(#kinds)
		T.expect(TipText.lineCount(short) <= TipText.SKILL_MAX_LINES).toBe(true)
		for _, kind in { "shape", "costExtra", "heal", "breakpoint", "full" } do
			T.expect({ kind, TipText.SKILL_COMPACT[kind] == nil }).toEqual({ kind, true })
		end
	end)

	T.it("counts lines", function()
		T.expect(TipText.lineCount("")).toBe(0)
		T.expect(TipText.lineCount("a")).toBe(1)
		T.expect(TipText.lineCount("a\nb\nc")).toBe(3)
	end)
end)

T.describe("TipText.safeRich", function()
	T.it("escapes a lone < and keeps the tags", function()
		T.expect(TipText.safeRich("◆ <b>Ścięcie</b> · +18% obrażeń celom < 30% HP"))
			.toBe("◆ <b>Ścięcie</b> · +18% obrażeń celom &lt; 30% HP")
		T.expect(TipText.safeRich('<font color="#ff0000">-5</font> a<b')).toBe('<font color="#ff0000">-5</font> a&lt;b')
		T.expect(TipText.safeRich("x <3 y")).toBe("x &lt;3 y")
		T.expect(TipText.safeRich("a<br />b")).toBe("a<br />b")
		T.expect(TipText.safeRich("plain")).toBe("plain")
	end)
end)

T.describe("TipText.colorValues", function()
	local Y = "#F5C542"
	local function y(t: string): string
		return `<font color="{Y}">{t}</font>`
	end
	T.it("numbers yellow, the name as it was, coloured spans untouched", function()
		T.expect(TipText.colorValues("Pancerz: 6", Y)).toBe(`Pancerz: {y("6")}`)
		T.expect(TipText.colorValues("+3,0% obrażeń ataku podstawowego", Y))
			.toBe(`{y("+3,0%")} obrażeń ataku podstawowego`)
		T.expect(TipText.colorValues('Pancerz: 6 <font color="#FF0000">(-10)</font>', Y))
			.toBe(`Pancerz: {y("6")} <font color="#FF0000">(-10)</font>`)
		T.expect(TipText.colorValues("Obrażenia 14 · DPS 11,9", Y)).toBe(`Obrażenia {y("14")} · DPS {y("11,9")}`)
		T.expect(TipText.colorValues("Odporność na zimno -6%.", Y)).toBe(`Odporność na zimno {y("-6%")}.`)
		T.expect(TipText.colorValues("<b>Siła</b> +5", Y)).toBe(`<b>Siła</b> {y("+5")}`)
		T.expect(TipText.colorValues("Topór x2 &lt; 30", Y)).toBe(`Topór x2 &lt; {y("30")}`)
	end)
end)
