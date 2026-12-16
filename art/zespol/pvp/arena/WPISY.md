# pvp.arena v2 (runda pvp-R03): Ristalle jako koloseum, dwa warianty

Ocena v1 (pvp-R02, 19/100): „Wydaje się zbyt prosta, jakieś wzory, filary ciekawsze”. v2 robi bryłę od nowa
w Blenderze tą samą metodą co miasto (art/zespol/kit.py = pomocnicze z koszary v4, ocena 100).

- `python3 art/zespol/pvp/arena/build.py --variant a|b [--no-render] [--shots 1,2,3,4] [--samples 32] [--glb]`
  (bpy 5.3 z pip; ok. 2,5 min budowy + ok. 1 min na ujęcie przy 4 rdzeniach). Rendery: `v02a_N.png`, `v02b_N.png`.
- Układ jak w grze: ośmiobok, piasek 80 (apotema 40), starty y = ±25, osłony (2 kolumny, 2 złamane, podest 1,2,
  2 murki 1,6), 5 rzędów ław, powłoka do 34, 4 wieże bram 46, Latarnia Areny na wieży północnej (ogień ok. 62–64,
  dach do 71 w a, iglica do 77 w b).
- a „Cesarskie”: ciepły wapień, trzy porządki (półkolumny żłobkowane toskańskie, kolumny z kapitelami z liśćmi),
  fryz meandrowy, gzymsy z ząbkami, attyka z medalionami, marmurowi czempioni w łukach, welarium na skośnych bokach.
- b „Północny gotyk”: szary kamień, łuki ostre, przypora z pinaklem przy każdym filarze, brązowi rycerze w niszach
  z baldachimem, okna z maswerkiem (witraże bursztyn / błękit), krenelaż na fryzie z konsolek, strzeliste hełmy wież.
- Siatki: 218 tys. (a) / 207 tys. (b) trójkątów, 24–25 siatek (jedna na materiał Roblox). To za dużo na grę:
  po wyborze wariantu posągi i kolumny idą do osobnych MeshPartów z LOD, meander i balustrady upraszczamy do
  ok. 40–60 tys. Kod gry (Logic/TownGen/Specials) nie jest jeszcze zmieniony: czeka na ocenę właściciela.

## v03 (po krytyku, 2026-12-16): hybryda = gotyk v02b + wszystkie uwagi krytyka

`python3 art/zespol/pvp/arena/build.py --variant c` (rendery `v03_N.png`; ok. 3 min budowy + ok. 1 min na ujęcie).
- Okna i witraże w jednym ciepłym tonie (koniec niebieskich „dziur w niebo”), piasek chłodniejszy i ciemniejszy,
  słabsze słońce, więcej ognia: ciepłe plamy tylko od koszy.
- Pinakle o ok. 40% rzadziej: żadnych obok narożnych filarów (był podwójny „jeż”), dwa na zwykłym boku, przy wieżach
  bram zostają.
- Wieże bram z tego samego szarego kamienia co powłoka (bez ceglanego pudła): gzymsy, przypory narożne z uskokami,
  ślepa arkada ostrołuków nad bramą, okienka szczelinowe, wieża zamknięta od areny (koniec czarnych skrzyń).
- Posągi: klęczący rycerz z koszar miasta (ocena 100), mały w niszach przypór, duży (K 5) na cokołach przed każdą
  bramą z ciepłym światłem od dołu; w niszach bram herb i latarnia zamiast dawnych figur.
- Środek: zamiast złamanych kolumn 4 pełne filary wiązkowe (to samo miejsce i funkcja osłony) z liściastym
  kapitelem, misą ognia, chorągwią i łańcuchami na słupkach; loża honorowa nad bramą północną (czerwono-złoty
  baldachim, tron i dwa krzesła, kosze ognia).
- Teren: arena na kamiennym tarasie (mur oporowy z przyporami, balustrada), schody na południe, wschód i zachód;
  ulica z domami szachulcowymi po obu stronach schodzi w dół, domy na stokach wokół, teren wznosi się na północ.
- Trójkąty: ok. 298 tys. (posągi i łańcuchy dokładają). Do gry: posągi jako osobne MeshParty z LOD.

## v04 (pvp-R03, po krytyku v03: 2,7/5)
- Budowa: `python3 art/zespol/pvp/arena/build.py --variant d` (v03 + zmiany poniżej; `heroes.py` = kopia posągów
  z gałęzi plac-v2 3e69d47b).
- Posągi: wszystkie stare klockowe rycerze zastąpione posągami czempionów z `heroes.py` (ciemny brąz z patyną,
  złote brzegi): 8 stojących przed bramami (8,6 st., para klas na bramę, podświetlenie od dołu z przodu) i 48 małych
  w niszach przypór (4,1 st., klasy na zmianę); budowane raz na klasę i rozmiar, potem instancje.
- Teren: miasto na 4 tarasach wokół areny (pierścienie co 28 st.; na południe w dół, na północ w górę o 6 st.),
  mury oporowe z gzymsem, przyporami i latarniami, ulica na południe schodzi schodami; 260 domów w prostych rzędach
  frontem do ulicy, z otwartymi alejami przed bramami.
- Wnętrze: grubsze filary wiązkowe (trzon 1,45, 8 kolumienek z bazą i kapitelem, głowica z liśćmi, złote guzy),
  wzór na całym piasku (2 pasy płytek, 16 promieni, romby), mur areny z pilastrami, latarenkami i ażurową attyką.
- Światło: chłodniejszy kamień (niebieskoszary), okna 1,3 zamiast 7, witraże galerii 0,45, słońce 0,12,
  księżyc 0,85, ognie 1500: ciepło głównie przy ogniu.
- Słabe: dolne arkady galerii od środka wciąż jednolicie pomarańczowe; teren poza tarasami gładki; ~150 tys.
  trójkątów modelu + 56 posągów (2,5–9 tys.) — do gry potrzebne LOD.
