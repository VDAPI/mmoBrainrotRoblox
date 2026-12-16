# postac.kaplan_switu: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/kaplan_switu.py` (stroje, malowanie, budowa), `kaplan_switu_kit.py` (wagi, atlas, rendery,
test przebić, poza „run”), `kaplan_switu_geo.py`, `kaplan_switu_paint.py` (zestaw z Astrologa v4, dodane motywy
`sun`, `rays`, `lace`). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/kaplan_switu.py --templates <szablony> --out <dir> --variant v2`
(`v1a`, `v1b` też; `--no-render --fast` = tylko liczby i test przebić).

## Świecenie aureoli (Roblox nie ma emisji w layered clothing)
- Warstwa `L5_Aureola` to osobny, sztywny akcesoryjny MeshPart (nie layered clothing: ma się nie deformować), spawany
  do `UpperTorso` przez `BodyBackAttachment` (środek tarczy ok. 0.80 za plecami, 2.44 nad środkiem tułowia ciała B).
- W środku guza aureoli (bursztynowy kamień) mała część `Neon` (kolor #FFB35C, kula r ≈ 0.09) + `PointLight`
  (Range 6, Brightness 1.2, Color 255,190,110, Shadows false). Opcjonalnie drugi `PointLight` Range 3 na kadzielnicy
  (lewe biodro, ok. 0.6 nad rąbkiem) z delikatnym dymem (`ParticleEmitter`, Rate 3) – efekt, nie tekstura.
- Render kontrolny bez emisji i sheen: `v2_roblox_mapy.png` (kolor, normal, MR).

## Paleta (biblia stylu)
Len #E2DBCB / alba #E9E3D5, jedwab kapy #DCD0B4, jedyny chłodny ton #2F4652 (stuła, mankiety, podszewki, pas rąbka,
emalia), złoto nici #D9B45E, złoto metalu #D2AE5C, mosiądz #B08A4A, bursztyn #FFB35C, skóra #5A3D28 / #3B2A1F.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `kaplan_switu`, klasa Kapłan, nazwa PL „Kapłan Świtu”, EN „Dawn Priest”
  (klucze Localization do nadania przy integracji).
- GLB w repo jest bez głowy-szablonu (repo publiczne).
