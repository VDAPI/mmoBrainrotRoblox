# postac.wiedzma_ksiezyca: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v4** (`tools/postac/stroje/wiedzma_ksiezyca.py --variant v4`, pomocnik `wiedzma_ksiezyca_kit.py`).
Modelowane i skinowane na ciele B v3, oceniane na kobiecie `k3`. Rendery i GLB:
`/mnt/project-files/zespol/postac/K02/wiedzma_ksiezyca/` (nie w repo).

## Strój
Nowy skin Maga, kobiecy. PL „Wiedźma Księżyca”, EN „Moon Witch”. Podpis zza pleców: kapelusz z czubem opadającym na lewy
bok, z którego zwisają na sznurkach trzy srebrne księżyce (pełnia, pół, sierp), i szal w kształcie ćmy z czterema oczami.

## Wersje
- **v1a / v1b** warianty (czub na bok / do tyłu); wybrany v1a. **v2** = v1a z większymi księżycami. Kod v1–v2: commit `e40ba99d9`.
- **v3** po uwagach krytyka: kapelusz 0,11 niżej z opaską w środku, rondo po stronie broni wywinięte do góry i spięte srebrnym
  sierpem, spódnice skinowane jak jedna tkanina, trzy większe księżyce z ciemnym brzegiem, spokojniejsza ćma z większymi oczami.

- **v4** (szlif): halka to falbana na punktach atramentowej spódnicy (nie wychodzi spod niej w biegu), dół między nogami bez strzępów,
  rondo ciaśniej przy czubie, szpilka i zioła przesunięte na prawy bok (kostur ich nie dotyka), dwa dolne księżyce o 25% większe,
  gładsze zgięcie czuba i brzeg pełni, tylne skrzydła są zwykłym materiałem na `UpperTorso`. Kod v3: commit `1e41698ce`.

## Import (Roblox)
- 11621 trójkątów (limit 11700): `L1_Spodnia` 448, `L2_Suknia` 3628, `L3_Szal` 2207, `L5_Pas` 2386, `L6_Buty` 886, `L7_Kapelusz` 2066.
- 6 warstw, atlas 1024 + normal 1024 + MR 512 (G szorstkość, B metal). GLB zawiera `Body_*` (bez głowy): nie importować.
- Sztywna: tylko `L7_Kapelusz` (głowa, z księżycami). Włosy: `hair: "low"`.
- Warstwy luźne (`loose`): `L2_Suknia`, `L3_Szal`. Bez `cage_skip`, bez wycinania „box”.
- Świecenie: brak (bez Neon, bez PointLight).
- Jedna część ruchoma, na własnej kości w GLB: `MoonChain` (część `Head`), zawias w Blenderze (1,917; 0,308; 3,033) = koniec czuba,
  3 księżyce ze sznurkami; `amp` 1,3, `most` 0,5 (`Config.Cloth.pitch` 0,32: bieg ok. 24°, chód ok. 14°). Bez kołysania też wygląda dobrze.
- Kość `HindWings` usunięta: skrzydła idą za tułowiem, nie dodawać `extract` ani drugiego `swing`.

Wpis do `tools/postac/roblox_b.py`:
```python
# OWN_BONES fills itself from the GLB (nearest R15 ancestor of each extra bone)
"wiedzma_ksiezyca": {
    "glb": "v4_wiedzma_ksiezyca.glb",
    "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
    "layers": ["L1_Spodnia", "L2_Suknia", "L6_Buty", "L5_Pas", "L3_Szal"],
    "loose": ["L2_Suknia", "L3_Szal"],
    "fit": "strict",
    "rigid": ["L7_Kapelusz"],
    "swing": {"MoonChain": {"amp": 1.3, "most": 0.5}},
    "hair": "low",
},
```
Wpis sprawdzony: `roblox_b.py` i `roblox_k.py` przechodzą z nim bez błędów i dają w `Data/OutfitsB` i `Data/OutfitsK` ten sam wiersz:
`lb_wiedzma_ksiezyca_kapelusz__MoonChain = { hinge = { -1.9168, 0.4961, 0.3095 }, amp = 1.3, most = 0.5 }` (z `rigid = true`, część `Head`).
Poza klatką: ciało B 5 punktów sukni (do 0,018), kobieta 12 punktów szala (do 0,043). Nieuruchomione w Studio.

## Włosy (`v4_wlosy.png`, 12 fryzur, tył i przód)
- Nad włosami nie widać skóry przy żadnej fryzurze. Czysto: bob, warkocz-korona, niski kucyk, warkocz na bok, kok niski, pixie, grzywka, dwa warkocze, fale.
- **Wysoka kitka → podmienić na niski kucyk**: nasada kitki chowa się pod rondem, ale z tyłu zostaje odsłonięty bok głowy.
- Loki i półupięcie wchodzą w kołnierz szala (jak w v2): podmienić na bob i niski kucyk.
- Dzisiejsze `never` w `HeadB.OUTFIT_STYLES` ukrywa fryzurę w całości, więc pod rondem byłaby łysa głowa: nie używać. Potrzebna reguła
  zamiany (ta sama co przy `zelazna_pani` i `pani_nocy`), np. `wiedzma_ksiezyca = { swap = { hair_k_highpony = "hair_k_lowpony",
  hair_k_halfup = "hair_k_lowpony", hair_k_curls = "hair_k_bob" } }`. Do tego czasu bez wpisu.
- Fale, grzywka i półupięcie zasłaniają część górnych oczu ćmy.

## Broń (`v4_bron.png`, `v4_kostur.png`)
- Kostur w dłoni liczony chwytem z gry (`WeaponLooks.REST_POSES.upright`, długość 5,8) i pionowo przy biodrze. Odstęp od kapelusza (v3 → v4):
  spoczynek 0,28 → 0,34; chód w przód 0,10 → 0,15, w tył 0,53 → 0,57; bieg w przód −0,03 → 0,07, w tył 0,64 → 0,68; przy biodrze 0,11 → 0,17.
- Zamach barku w biegu przyjęty jako ±15° (35% kroku zostaje w barku, `RestShare`).
- Na plecach środek broni w y: buzdygan 0,91 (w biegu 0,86, v3: 1,10), kostur 1,00, topór 1,30.

## Barwienia (`v4_maska.png`, 1024)
- Białe = szałwiowa suknia i filc kapelusza (baza #7C8674, filc #666E5C). Bez zmian: szal, liliowe tkaniny, atrament, len, skóra, srebro.
- Wzór podglądu: `atlas * (1 - m) + atlas * (nowy / #7C8674) * m`. W grze mapa z `barwniki.py`: plik `wiedzma_ksiezyca_maska.png` i wpis na końcu
  `OUTFITS`: `"wiedzma_ksiezyca": {"name": "Wiedźma Księżyca", "mask": 0, "calm": 0.55},` (`calm` do obejrzenia na planszy).

## Rejestry (propozycja)
- `Data/Cosmetics`: nowy wpis Maga, tylko kobieta; cena do decyzji. Localization: nazwa i opis jak wyżej w obu językach.
- `docs/zespol/postac/KARTA.md`: `postac.wiedzma_ksiezyca` | modelarz-postaci | `tools/postac/stroje/wiedzma_ksiezyca.py`;
  `zespol/postac/wiedzma_ksiezyca-v1` | v4 | do krytyka. Podpis: kapelusz z księżycami na sznurkach + szal-ćma.

## Znane słabości v4
- W biegu udo cofniętej nogi wchodzi w wewnętrzną stronę halki (pary trójkątów pończocha x halka ok. 100, v3 ok. 50), od zewnątrz zasłonięte.
- W spoczynku prawy mankiet styka się z suknią na biodrze (13 par), w drugim kroku biegu jeden kwiat lawendy dotyka skrzydła (6).
