# ballLightning v1a: rozładunek

Pomysł: kula rośnie na głowicy broni i jest tak ciężka, że mag musi ją dźwignąć, a potem przelać na nią cały ciężar ciała. Do 0,15 s broń idzie w górę w prawo, a nogi stają szeroko i uginają się.
W 0,25 s kula wisi wysoko po prawej: ciało odchyla się od niej w lewo i do tyłu, prawa stopa jest w powietrzu, a lewa dłoń podpiera z drugiej strony. W 0,325 s całe ciało przewraca się za kulą.
W chwili wypuszczenia (0,38 s) prawa stopa tupie szeroko w bok, tułów jest najdalej pochylony, głowica podaje kulę w stronę celu, a lewa dłoń z góry spycha ją w dół. Zza pleców widać, jak lewa ręka w ok. 0,06 s spada znad głowy na bok; to odróżnia ruch od `tempest` v1a, gdzie obie ręce zostają w górze.
Do 0,46 s odciążona broń odskakuje w górę, a dłoń schodzi jeszcze niżej za powolną kulą (0,56 s); potem mag dostawia stopę, koniec 1,05 s.
Różdżka to klucze główne (w wypuszczeniu ok. 27° nad poziomem, prosto w cel), kij ma wariant `staff` (ok. 46°, dłoń na wysokości pasa). W biegu (`run = true`) grają tylko ręce i talia.
Przy wdrożeniu kula w `castFx` powinna rosnąć na głowicy, a nie między dłońmi.
