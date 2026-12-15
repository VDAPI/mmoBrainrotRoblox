local T=require("./Test") local p=require("@lune/process") for _,s in p.args do (require::any)("./"..s) end p.exit(if T.report()>0 then 1 else 0)
