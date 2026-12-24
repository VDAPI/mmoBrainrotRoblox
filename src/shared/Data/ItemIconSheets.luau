--!strict
-- Asset ids of the item icon atlases art/icons/items_<n>.png (S35), in sheet order. Filled in by hand after
-- the upload in Studio (docs/ASSETS.md, "Ikony przedmiotów"). An empty string means "not uploaded yet": for the
-- code-drawn sheets 1..SVG_SHEETS the UI keeps the old glyph icons; for picture sheets (S52, tools/icons/import_png.py
-- writes "" here for every sheet it changed) it keeps the code-drawn icons. The game works before and after the upload.

return table.freeze({
	"rbxassetid://104431147179940", -- items_1.png
	"rbxassetid://113622747165970", -- items_2.png
	"rbxassetid://103992189653299", -- items_3.png
	"rbxassetid://111417845866840", -- items_4.png
	"rbxassetid://139897076075734", -- items_5.png
	"rbxassetid://117926630651247", -- items_6.png
	"rbxassetid://129205418481378", -- items_7.png
	"rbxassetid://76697927327269", -- items_8.png
	"rbxassetid://93507370283730", -- items_9.png
	"rbxassetid://78046841359629", -- items_10.png
	"rbxassetid://101800263499100", -- items_11.png
	"rbxassetid://75500894912478", -- items_12.png
	"rbxassetid://124280231872005", -- items_13.png
	"rbxassetid://87491382726722", -- items_14.png
	"rbxassetid://119257042297303", -- items_15.png
	"rbxassetid://95970492499349", -- items_16.png
	"rbxassetid://82818867020616", -- items_17.png
	"rbxassetid://112373489064147", -- items_18.png
	"rbxassetid://83233953379254", -- items_19.png
	"rbxassetid://111401020647758", -- items_20.png
	"rbxassetid://81412994643505", -- items_21.png
})
