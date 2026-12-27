# postac.lew_wagi v1: wpisy do plików wspólnych

- **Kod gry (`src`)**: bez zmian. Kości, nazwy, rodzice i ramki lwa te same, więc `Data/QuadRigs.mount_azgor`, styl `lion` i siodło zostają.
- **docs/DECYZJE.md**: „Lew Azgora (`mount_azgor`), wagi skóry (2026-12-27): prawa przednia łapa schodzi z kości tylnej nogi (do 58% wagi) na własny
  nadgarstek i goleń, tak jak lewa. Ogon nie ma kości, więc wisi na ciele, a kita bierze 22% obrotu obu ud (po połowie): macha za zadem w galopie i nie traci
  kształtu. Zmienione tylko wagi, przez `tools/mountgear/lew_wagi.py` i skrypt Studio, bez pliku modelu w repo (publiczne).”
- **docs/PROGRESS.md** (niedokończone): lew czeka na `lew_wagi_studio.luau` w Studio (R26/lew_wagi/IMPORT.txt) i na przegląd w grze.
- **Popiół Azgora**: do importu i do `art/mounts/gear/gear_mountskin_cinder.glb` idzie plik z R26/lew_wagi, nie z R26/lew_popiol (kamienna płytka prawej łapy
  miała skopiowane złe wagi; reszta pliku bajt w bajt ta sama).
- **Po podmianie lwa w grze**: zrzucić od nowa `art/mounts/dump/mount_azgor.txt` (najlepiej z 4 kośćmi na wierzchołek; dzisiejszy zrzut trzyma dwie, więc na
  plakatach pierś i pachy lwa mogą pękać tam, gdzie w grze nie pękają). Do tego czasu nowe rzędy lwa budują się na starych wagach.
- **Gdzie jeszcze jest ten model**: tylko wierzchowiec `mount_azgor` (`Data/Mounts.assets`, `Data/QuadRigs`). Boss Azgor to osobny model
  `Assets.Monsters.azgor` na szkielecie dwunożnym (`Data/MonsterAssets`, `Data/BipedRigs`); poprawka go nie rusza.
