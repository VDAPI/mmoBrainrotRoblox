# frozenOrb v1a: kula po lodzie

Pomysł: rzut kręglarza lewą ręką, zachowany z obecnego ruchu i zagrany całym ciałem. Do 0,06 s lewa dłoń podnosi kulę, do 0,14 s lewa stopa idzie daleko w tył, a dłoń opada obok biodra.
W 0,22 s jest zamach: lewa ręka za plecami, pierś skręcona za nią. W 0,30 s prawa stopa staje z przodu, biodra spadają, a dłoń mija kolano.
W chwili wypuszczenia (0,38 s) lewa dłoń kładzie kulę na lodzie przed prawą stopą, lewa noga jest długa i prosta z tyłu, a prawa ręka z bronią idzie wysoko w prawo jako przeciwwaga. Zza pleców widać jeden długi skos: niska dłoń po lewej, broń wysoko po prawej.
Do 0,57 s dłoń sunie dalej za powolną kulą i unosi się w linii lotu, potem mag dostawia lewą, na końcu prawą stopę (koniec 1,07 s).
Różdżka to klucze główne (ręka wyprostowana w bok); kij ma wariant `staff`: w wypuszczeniu przechyla się głowicą w górę i w prawo, więc przedłuża skos ciała. W biegu (`run = true`) grają tylko ręce i talia.
Przy wdrożeniu kula w `castFx` powinna rosnąć w lewej dłoni (dziś `sgmFrozenOrbCast` używa prawej).
