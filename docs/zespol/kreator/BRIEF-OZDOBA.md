# Brief: ozdoby głowy i malunki na głowie B

Najpierw `BRIEF-FRYZURA.md` (cel, lekcje, zasady, raport obowiązują) i `KONTRAKT-GLOWA.md`. Tu różnice.

## Ozdoba (jedna na agenta)
- Plik `tools/postac/glowa/detale/<id>.py` z `build() -> Kit`, kształt na twarzy środkowej (`wlosy.HEAD`). Ozdoby przy
  oczach (`detail_eyepatch`, `detail_monocle`) idą za twarzą (`dopasowanie.FOLLOWS`), reszta stoi w miejscu: nasady
  chowaj 0,02–0,03 pod skórą, żeby pasowały do 8 twarzy.
- Role: gold, silver, leather, cloth, gem, lens, quill, tip oraz hair, hairdark. Bez tekstury: kształt i podział na role
  muszą dać szczegół (szlif kamienia, obrzeże, nity, sploty, fałdy). ≤ 1200 trójkątów, prosta ≤ 700.
- Musi pasować do wszystkich 15 fryzur: nie przebija włosów dziwnie, a gdy włosy ją częściowo zakrywają, wygląda to
  naturalnie. Co najmniej jedna strona jest widoczna przy długich włosach.
- Nie zasłania oczu (poza opaską) i czyta się w miniaturze oraz w kamerze rozmowy. Poziom szczegółu jak w nowych strojach.
- Podgląd: `podglad.py --detail <id> --views ozdoba --size 330` (3 twarze i fryzury × 5 ujęć), pojedyncze inne fryzury:
  `--hair hair_curls --views glowa`. Obrazy końcowe: `/mnt/project-files/zespol/kreator/R03/<id>/<id>_ozdoba.png`.

## Malunki (wszystkie w `malunki.py`)
- Funkcja na malunek, wpis w `PAINTS`: 1024 RGBA, biel z odcieniami szarości i alfą; gra barwi go kolorem malunku i
  kładzie NA twarzy, na każdej z 8 tak samo. Układ jak `malarz.face_texture` (narzędzia `Paint`).
- Wygląda jak farba położona palcem albo pędzlem: nierówne brzegi, smugi, przetarcia, prześwity skóry; alfa ≤ 0,9.
- Omija białka i tęczówki, wargi i nozdrza (z zapasem na różnice twarzy) i kończy się przed bokiem głowy (|x| ≤ 0,42), bo
  dalej obraz się rozciąga.
- Podgląd: `podglad.py --paint <id> --views malunek --size 420` (4 twarze, 4 kolory). Obrazy końcowe:
  `/mnt/project-files/zespol/kreator/R03/<id>/<id>_malunek.png`. Bez krwi, ran i czaszek.
