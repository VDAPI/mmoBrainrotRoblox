#!/bin/bash
# R26: the 24 kit models whose beams were inside out, rebuilt right side out (build.py --beams-ok) and packed under their
# game names by tools/kit/town_models.py, into this folder.   bash belki.sh
H=$(cd "$(dirname "$0")" && pwd); M=$H/..; D=$(mktemp -d)
for x in "nabrzeze 7" "ogrody 5" "szyldy 3" "meble-ulic 3" "zapelniacze 3"; do set -- $x; mkdir -p $D/$1
	python3 $M/$1/build.py --variant $2 --out $D/$1 --beams-ok; done
python3 $M/../../../tools/kit/town_models.py --glb $H \
 city_quay_pier_01=$D/nabrzeze/v7_pomost.glb city_quay_barge_01=$D/nabrzeze/v7_lodz.glb city_quay_bollards_01=$D/nabrzeze/v7_slupki.glb \
 city_street_signpost_01=$D/meble-ulic/v3_drogowskaz.glb city_street_well_01=$D/meble-ulic/v3_studnia.glb city_street_trough_01=$D/meble-ulic/v3_koryto.glb city_street_rainbarrels_01=$D/meble-ulic/v3_beczki.glb city_street_peddlercart_01=$D/meble-ulic/v3_wozek.glb \
 city_garden_pergola_01=$D/ogrody/v5_pergola.glb city_garden_appletree_01=$D/ogrody/v5_drzewko.glb city_garden_beds_01=$D/ogrody/v5_grzadki.glb city_garden_compost_01=$D/ogrody/v5_kompost.glb \
 $(for k in purse backpack barber fish; do echo city_stallsign_${k}_01=$D/szyldy/v3_$k.glb; done) \
 $(for k in studnia pranie drewno ogrodek woz golebnik warsztat kurnik; do echo city_fill_$k=$D/zapelniacze/v3.glb; done)
rm -r $D
