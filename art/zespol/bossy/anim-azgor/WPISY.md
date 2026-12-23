# bossy.anim-azgor v2: wpisy do wspólnych plików

Ruchy: `src/shared/Data/AzgorStyle.luau` (styl `azgor`, rejestruje `Data/BossStyles`). Pozy liczy `build.py` z `spec.py`
(gdzie dłonie, dokąd ostrze); zmiana ruchu = zmiana `spec.py` albo `head.luau` (postawa, chód, stany),
`python3 art/zespol/bossy/anim-azgor/build.py`, `stylua`. Film: `lune run art/zespol/bossy/anim-azgor/film.luau` (nagłówek).
Filmy: `/mnt/project-files/zespol/bossy/R05-animacje/azgor/` (v2), `R03-animacje/azgor/` (v1, `przed/` stare).

## docs/DECYZJE.md
- (bossy.anim-azgor) Azgor chodzi na chodzie liczonym (`procedural` w stylu) zamiast mocapu: stopy płasko na ziemi, barki
  kołyszą się nad nogą podporową, w pogoni tułów pochylony. `runAt` jest pod prędkością pogoni, bo tylko wtedy ruch
  tułowia z chodu widać spod postawy bojowej.
- (bossy.anim-azgor) Efekty ruchu Azgora są w `Data/MotionFx` (`AZGOR`): ślad ostrza, pęknięcie przy wbiciu, ładowanie
  w dłoni; pierścienie, słupy i skały zostają w `Data/BossMotions`.

## Braki w silniku (nie ruszane)
- Wejście: przejście 0,1 s (`BOSS_IN`) pokazuje na starcie ułamek postawy stojącej, zanim uklęknie.
- Dłonie nie mają sterowania palcami: szpon w `meteor` i `fireballs` zostaje w kształcie z modelu.
- `guardControls` nakłada postawę na tułów w ruchu (35% w pogoni), więc obrót barków w lewo i prawo w biegu jest mały.
