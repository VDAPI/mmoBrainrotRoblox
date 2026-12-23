# Karta obszaru: ruch zwykłych potworów i elit

Właściciel 2026-12-23: „dopracowanie ogólnie animacji, np. potworów, jeśli jest to konieczne”. Najpierw sprawdzić,
co naprawdę słabe, i to naprawić. Bossowie (BossStyles, BossMotions, Vaelgrath, Hrimvald) należą do osobnego wątku.

## Co wyszło z filmów (50 potworów, prawdziwe rigi gry, 2026-12-23)
- **Bez kości, ślizgają się jak figurki** (nogi nigdy się nie ruszają): zając, ryś (i śnieżna pantera), bagienna
  ropucha, bazyliszek, salamandra, bagienny wąż, zgniły ent. → runda 1: szkielet + własny ruch.
- **Leśna zjawa** nie miała mapy stóp i po cichu grała stare klipy. → naprawione mapą w `BipedRigs`.
- **Drugi rzut** (działają, ale słabsze): śmierć mrozowego żmija (kończy jako obręcz w powietrzu), śmierć niedźwiedzia
  (zwłoki wiszą nad ziemią) i mamuta (zapadają się), ciosy dzika i mamuta (ledwo widać), chód wiwerny.
- Reszta (humanoidy, wilk, ptaki, nietoperz, pająk, skorpion, smok) trzyma poziom.

## Biblia ruchu
1. **Ciężar.** Duże ciało wolniej rusza i wolniej się zatrzymuje; miednica i klatka pracują na boki i w górę/dół.
2. **Łuk ciosu:** zapowiedź (czytelna sylwetka, ciało cofa się i napina) → uderzenie w 2–3 klatkach → dojazd i powrót.
   Zapowiedź mieści się w czasie serwera; kontakt DOKŁADNIE w chwili trafienia.
3. **Stopy nie ślizgają się** (`plant`, `duty`, `k` dobrane do prędkości) i nie wchodzą pod ziemię ani nie wiszą.
4. **Charakter gatunku:** każdy potwór rusza się jak swoje zwierzę, a nie jak wilk w przebraniu.
5. **Śmierć ma ciężar:** traci siłę, pada, układa się na ziemi; ciało leży NA ziemi, bez sztywnego obrotu figurki.
6. **Spoczynek żyje:** oddech, przeniesienie ciężaru, spojrzenie, uszy / ogon; nic nie drga.
7. **Opóźnienie:** ogon, uszy, szyja idą za ciałem.

## Twarde reguły
- Czasy serwera stałe (cios wręcz 0,55 s, zdolności wg `MonsterAbilities`), zasięgi i nazwy akcji z `abilities`
  dotychczasowego stylu zostają (te same klucze zdolności, `throw`, `aggro`, `spawn`, `fidgets`).
- Stary model bez kości ma dalej działać po staremu: nowy szkielet wybiera `remodel` (kości-znaczniki).
- Surowe siatki i FBX NIGDY do repo (publiczne). W repo tylko opis szkieletu, mapy i style.
- Najwyżej ok. 30 kości na potwora. Bez nowych rzeczy liczonych co klatkę poza istniejącym silnikiem.
- Wspólne silniki (`Logic/*Motion`, `Logic/*Pose`, `client/Anim`) zmieniaj tylko przez nowe, opcjonalne pola, które
  niczego innego nie ruszają; każdą taką zmianę opisz w raporcie.
