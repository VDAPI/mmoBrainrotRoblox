# Brief: zarost na głowie B

Najpierw `BRIEF-FRYZURA.md` (cel, lekcje, zasady, budżet, raport obowiązują). Tu tylko różnice.

- Plik na każdy zarost: `tools/postac/glowa/zarost/<id>.py` z `build() -> Kit`. Kształt robisz na twarzy środkowej
  (`rzezba.Sculpt()`, tak jak `wlosy.HEAD`); podgląd i gra same przesuwają i zwężają go do każdej z 8 twarzy
  (`dopasowanie.py`), a skóra wypada wtedy do ±0,016 studa obok. Dlatego nasady i brzegi chowaj 0,025–0,035 POD skórą, a
  powierzchnia ma wystawać co najmniej 0,02 nad nią (tam, gdzie ma być widać zarost).
- `Kit.cap` jest dla czaszki. Na żuchwę zrób własną cienką skorupę: siatka punktów (kąt wokół żuchwy × wysokość) rzucona
  `HEAD.shoot` / `HEAD.snap`, z grubością malejącą do zera pod skórą na brzegach, i postrzępiony brzeg z pasm. Wspólną
  skorupę napisz raz u siebie i importuj między swoimi plikami.
- Usta mają zostać widoczne (dolna warga co najmniej zarysem), nic nie wchodzi w nos ani na oczy. Bokobrody dochodzą do
  linii włosów przed uchem, nie kończą się nagle w połowie policzka.
- Role: hair, hairdark, hairlight, a na ozdoby leather, silver, gold. ≤ 1500 trójkątów na zarost, a zwykłe ≤ 1000.
- Czyta się z przodu i z 3/4 (kreator, rozmowy, portret); z tyłu wystają najwyżej duże brody.
- Podgląd: `podglad.py --beard <id> --hair hair_short --views broda --size 330` pokazuje cztery różne twarze po 5 ujęć (także
  od dołu). Długie brody sprawdź ze strojem: `--views karta --outfit …baza_mag…` i `…baza_wojownik…`: broda leży NA piersi i kołnierzu.
- Obrazy końcowe: `/mnt/project-files/zespol/kreator/R02/<id>/<id>_broda.png` (i `_karta.png` dla długich).
- Komplet ma się czytać jako różne zarosty: każdy ma jedną cechę, po której poznasz go w miniaturze.
