local P=require("../src/shared/Logic/PassTerrain")
local p=P.get("szlak_olbrzymow") :: any
local s=p.at({11,0})
print(p.floorAt(s-70*1.42), 80-8.4*1.42)
for y=-130,170,10 do io=y print(y,string.format("%.1f half %.0f",p.floorAt(s+y),p.halfAt(s+y))) end
