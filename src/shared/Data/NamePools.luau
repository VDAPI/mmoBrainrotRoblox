--!strict
-- Fantasy name parts for the creator's "Roll a name" (audit start-R01 "kreator", P4): a name is a start and an ending
-- of the same voice (Logic/NameGen), so a few dozen parts give thousands of names, and names are unique in the whole
-- game. ASCII letters only, read the same in Polish and English; every built name passes Logic/NameRules
-- (tests/namegen.spec). `whole` are ready names tried first now and then.

local NamePools = {}

-- the voice of a name: "low" sounds male, "high" female; the creator rolls either
-- stylua: ignore
NamePools.starts = table.freeze({
	low = table.freeze({
		"Al", "Bar", "Cor", "Dar", "Ed", "Fen", "Gar", "Hal", "Is", "Jor", "Kael", "Lor", "Mar", "Nor", "Os", "Rag",
		"Ser", "Tor", "Ul", "Var", "Wil", "Bran", "Cal", "Dren", "Gav", "Hro", "Ker", "Thal", "Vor", "Ald",
	}),
	high = table.freeze({
		"A", "Bri", "Ce", "Da", "E", "Fi", "Gwen", "Is", "Ka", "Li", "Mae", "Ne", "O", "Ri", "Se", "Ta", "Vi", "Ys",
		"Ael", "El", "Iri", "Lyr", "Mi", "Nim", "Rhi", "Sel", "Tir", "Wen", "Ama", "Che",
	}),
})

-- stylua: ignore
NamePools.ends = table.freeze({
	low = table.freeze({
		"ric", "dor", "win", "mund", "gar", "eth", "vald", "ran", "ion", "rik", "ard", "bert", "gorn", "mir", "red",
		"thor", "wen", "las", "dan", "kar", "rim", "von", "ulf", "ros",
	}),
	high = table.freeze({
		"ra", "lia", "wen", "nna", "lyn", "ria", "ssa", "dra", "mira", "elle", "na", "vira", "thea", "rin", "sha",
		"lis", "ndra", "wyn", "ela", "riel", "nia", "lune", "ira", "dis",
	}),
})

-- stylua: ignore
NamePools.whole = table.freeze({
	"Aldric", "Selvira", "Branwen", "Kaelith", "Morwen", "Thalion", "Isolde", "Garrick", "Elowen", "Darian",
	"Rhiannon", "Corvin", "Lyra", "Torvald", "Neris", "Edmund", "Maelis", "Halvard", "Ysolde", "Varian",
})

return table.freeze(NamePools)
