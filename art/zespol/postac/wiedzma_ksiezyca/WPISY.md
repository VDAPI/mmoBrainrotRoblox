# postac.wiedzma_ksiezyca: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v3** (`tools/postac/stroje/wiedzma_ksiezyca.py --variant v3`, pomocnik `wiedzma_ksiezyca_kit.py`).
Modelowane i skinowane na ciele B v3, oceniane na kobiecie `k3`. Rendery i GLB:
`/mnt/project-files/zespol/postac/K02/wiedzma_ksiezyca/` (nie w repo).

## Strój
Nowy skin Maga, kobiecy. PL „Wiedźma Księżyca”, EN „Moon Witch”. Podpis zza pleców: kapelusz z czubem opadającym na lewy
bok, z którego zwisają na sznurkach trzy srebrne księżyce (pełnia, pół, sierp), i szal w kształcie ćmy z czterema oczami.

## Wersje
- **v1a / v1b** warianty (czub na bok / do tyłu); wybrany v1a. **v2** = v1a z większymi księżycami. Kod v1–v2: commit `e40ba99d9`.
- **v3** po uwagach krytyka: kapelusz 0,11 niżej z opaską w środku, rondo po stronie broni wywinięte do góry i spięte srebrnym
  sierpem, spódnice skinowane jak jedna tkanina, trzy większe księżyce z ciemnym brzegiem, spokojniejsza ćma z większymi oczami.

## Import (Roblox)
- 6 warstw, atlas 1024 + normal 1024 + MR 512 (G szorstkość, B metal). GLB zawiera `Body_*` (bez głowy): nie importować.
- `L7_Kapelusz`: sztywna ozdoba głowy (`rigid`). Włosy: `hair: "low"`.
- Warstwy luźne (`loose`): `L2_Suknia`, `L3_Szal`. Bez `cage_skip`, bez wycinania „box”, bez Neon i świecenia.
- Dwie części ruchome, każda na własnej kości w GLB (mechanizm `swing`, jak latarnie i końce szali):

| Kość | Część R15 | Zawias (Blender, ciało B) | Co | amp / most |
|---|---|---|---|---|
| `MoonChain` | `Head` | (1,856; 0,306; 3,006) (koniec czuba) | 3 księżyce ze sznurkami, z warstwy `L7_Kapelusz` | 1,3 / 0,5 (chód ok. 14°, bieg 24°) |
| `HindWings` | `UpperTorso` | (0,000; 0,538; 1,360) (pod przednimi skrzydłami) | tylne skrzydła, z warstwy `L3_Szal` | 0,65 / 0,24 (chód ok. 7°, bieg 12°) |

Wpis do `tools/postac/roblox_b.py`:
```python
# OWN_BONES fills itself from the GLB (nearest R15 ancestor of each extra bone)
"wiedzma_ksiezyca": {
    "glb": "v3_wiedzma_ksiezyca.glb",
    "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
    "layers": ["L1_Spodnia", "L2_Suknia", "L6_Buty", "L5_Pas", "L3_Szal"],
    "loose": ["L2_Suknia", "L3_Szal"],
    "fit": "strict",
    "extract": {"L3_Skrzydla": {"from": "L3_Szal", "bones": ["HindWings"]}},
    "rigid": ["L7_Kapelusz", "L3_Skrzydla"],
    "swing": {"MoonChain": {"amp": 1.3, "most": 0.5}, "HindWings": {"amp": 0.65, "most": 0.24}},
    "hair": "low",
},
```
`roblox_k.py` przesuwa zawias `HindWings` sam (idzie za `UpperTorso`), `MoonChain` zostaje (głowa bez zmian). Nieuruchomione w Studio.

## Włosy (`v3_wlosy.png`, 12 fryzur, tył i przód)
- Nad włosami nie widać skóry przy żadnej fryzurze. Czysto: bob, warkocz-korona, niski kucyk, warkocz na bok, kok niski, pixie, grzywka, dwa warkocze, fale.
- **Wysoka kitka → podmienić na niski kucyk**: nasada kitki chowa się pod rondem, ale z tyłu zostaje odsłonięty bok głowy.
- Loki i półupięcie wchodzą w kołnierz szala (jak w v2): lepiej inna fryzura. Wpis do `HeadB.OUTFIT_STYLES`:
  `wiedzma_ksiezyca = { never = { "hair_k_highpony", "hair_k_curls", "hair_k_halfup" } }`.
- Fale, grzywka i półupięcie zasłaniają część górnych oczu ćmy.

## Broń (`v3_bron.png`, `v3_kostur.png`)
- Kostur w dłoni liczony chwytem z gry (`WeaponLooks.REST_POSES.upright`, długość 5,8) i pionowo przy biodrze.
  Odstęp od kapelusza: spoczynek 0,28; chód 0,10 (w przód) i 0,53 (w tył); bieg 0,64 (w tył) i −0,03 (w przód); pionowo przy biodrze 0,11.
- Zamach barku w biegu przyjęty jako ±15° (35% kroku zostaje w barku, `RestShare`); przy pełnych 15° w przód kostur ociera o
  wywinięte rondo na ok. 0,03. Do sprawdzenia na prawdziwej animacji; w razie potrzeby większy `RestShare.rShoulder` dla kosturów.
- Na plecach środek broni w y: buzdygan 0,92 (w biegu 1,10), kostur 1,01, topór 1,30 (v2: 0,85 / 0,91 / 1,11). W biegu tylne skrzydła odchylają się do broni: z bronią na plecach `most` 0,12.

## Barwienia (`v3_maska.png`, 1024)
Białe = szałwiowa suknia i filc kapelusza (baza #7C8674, filc #666E5C). Bez zmian: szal, liliowe tkaniny, atrament, len, skóra.

## Rejestry (propozycja)
- `Data/Cosmetics`: nowy wpis Maga, tylko kobieta; cena do decyzji. Localization: nazwa i opis jak wyżej w obu językach.
- `docs/zespol/postac/KARTA.md`: `postac.wiedzma_ksiezyca` | modelarz-postaci | `tools/postac/stroje/wiedzma_ksiezyca.py`;
  `zespol/postac/wiedzma_ksiezyca-v1` | v3 | do krytyka. Podpis: kapelusz z księżycami na sznurkach + szal-ćma.
