# postac.kaplan_switu: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/kaplan_switu.py` (stroje, malowanie, budowa), `kaplan_switu_kit.py` (wagi, atlas, rendery,
test przebić, poza „run”), `kaplan_switu_geo.py`, `kaplan_switu_paint.py` (zestaw z Astrologa v4, dodane motywy
`sun`, `rays`, `lace`). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/kaplan_switu.py --templates <szablony> --out <dir> --variant v3`
(`v1a`, `v1b`, `v2` też; `--no-render --fast` = tylko liczby i test przebić).

## Świecenie aureoli (Roblox nie ma emisji w layered clothing)
- Warstwa `L5_Aureola` to osobny, sztywny akcesoryjny MeshPart (nie layered clothing: ma się nie deformować), spawany
  do `UpperTorso` przez `BodyBackAttachment` (środek tarczy ok. 0.80 za plecami, 2.44 nad środkiem tułowia ciała B).
- W środku guza aureoli (bursztynowy kamień) mała część `Neon` (kolor #FFB35C, kula r ≈ 0.09) + `PointLight`
  (Range 6, Brightness 1.2, Color 255,190,110, Shadows false). Opcjonalnie drugi `PointLight` Range 3 na kadzielnicy
  (lewe biodro, ok. 0.6 nad rąbkiem) z delikatnym dymem (`ParticleEmitter`, Rate 3) – efekt, nie tekstura.
- Render kontrolny bez emisji i sheen: `v3_roblox_mapy.png` (kolor, normal, MR).
- v3: aureola pochylona 15° do tyłu (środek tarczy bez zmian), promienie bez metaliczności (MR: G 0.5, B 0), obręcz
  ~0.09 studa; PointLight jak wyżej.

## Paleta (biblia stylu)
Len #E2DBCB / alba #E9E3D5, jedwab kapy #DCD0B4, jedyny chłodny ton #2F4652 (stuła, mankiety, podszewki, pas rąbka,
emalia), złoto nici #D9B45E, złoto metalu #D2AE5C, mosiądz #B08A4A, bursztyn #FFB35C, skóra #5A3D28 / #3B2A1F.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `kaplan_switu`, klasa Kapłan, nazwa PL „Kapłan Świtu”, EN „Dawn Priest”
  (klucze Localization do nadania przy integracji).
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Tekstury (v3)
- Atlas koloru 1024 (`v3_atlas.png`) i normal 1024; mapa MR 512 (`v3_mr.png`: R sheen, G szorstkość, B metal)
  zostaje w 512: to mapa płatów materiału (jednolite pola na kawałek), 1024 nie da nic widocznego. W Roblox
  `SurfaceAppearance.MetalnessMap` / `RoughnessMap` przyjmują 512 obok ColorMap 1024. Połysk jest tylko w MR;
  w kolorze tylko AO, fałdy (grzbiety prawie nie rozjaśniają) i jasne krawędzie, bez pikseli powyżej ~0.93.
- Atlas pakowany gilotyną (nie półkami): ~77% pola zajęte (v2 ~60%), gęstość 85.7 px/stud (v2 78), stuła ×1.35,
  plecy kapy ×1.15.

## Pomiary sylwetki (v3)
- `szerokosci_studs` liczy cały obrys z rękami (w talii decydują zwisające rękawy: 2.43). `szerokosci_bez_rak_studs`:
  barki 2.06, talia 1.54, dół 2.73 (litera A). Dół z rękami też 2.73 > barki 2.30.

## v4 (po ocenie krytyka 3.8)
- Rękaw a tułów: pacha rękawa wypchnięta z `UpperTorso` (punkty sprawdzane skinningiem w pozach rest/walk/run,
  `push_out_body` w `kaplan_switu_kit.py`); bark zaokrąglony elipsą (bez prostokątnego „boxa” z przodu).
  Test przebić raportuje grupy (`pomiary.json` → `przebicia.grupy`): `rekaw>tulow` 0 w każdej pozie.
- Pozostałe przebicia (16, wszystkie zakryte): alba/szata w pasze (pod rękawem, nakładanie się ramienia i tułowia
  ciała B), spodnie w kroku w biegu (pod spódnicami).
- Poły: przednie i boczne 30% mniej ciągnięte przez udo i goleń (tył bez zmian), szersze mieszanie lewo/prawo;
  kapa: łagodniejsze zagięcie na plecach i głębsza podszewka (bez prześwitów podszewki w biegu).
- Podszewka szaty i nowa podszewka alby: jedwab #DCD0B4 z lekkim AO (bez szarej dziury w „bieg tył”); kapa ma
  nadal podszewkę w kolorze #2F4652.
- Emalia aureoli: szorstkość 0.65 w MR (`v4_mr.png`, kanał G).
- Bransolety i koronkowe mankiety dopasowane do nadgarstka; wagi 100% `LowerArm` (bez zmian).
- Atlas: szwy, cień pod lamówką, przetarcia przy dole, ostre załamania; jaśniejsze złote lamówki stuły.
