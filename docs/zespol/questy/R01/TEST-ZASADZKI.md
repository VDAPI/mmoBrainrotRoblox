# Zasadzki na eskortach: co sprawdzić w Studio (Q-zasadzki, 2026-12-16)

1. **Stary trakt (`banditRoad`, poz. 10, Mira)**: weź quest u Miry przy bramie Łąk, idź do kamienia mapy Kupieckiego
   Traktu (ok. x -40, z 128). Mira rusza z wozem i mułem na wschód. Sprawdź: wóz jedzie płynnie za nią (bez skoków,
   obraca się z drogą, lekko się kołysze), zwalnia na zakrętach, przy oddaleniu > 25 studów Mira staje z „Zaczekam!”.
2. **Rozstaje (x 300, z 370)**: wóz się przewraca z kurzem, nad nim pasek HP; z krzaków po obu stronach drogi wyskakują
   bandyci (4 solo, +2 na gracza), dwóch krzyczy. Połowa idzie na wóz (bije go, aż ich uderzysz), reszta na ciebie.
   Tracker: „Chroń wóz · fala 1/2 · wóz 80%”. Po 2. fali wóz staje na kołach, zwiadowca ucieka w stronę obozu.
3. **Porażka**: odejdź > 60 studów na 20 s (albo daj rozbić wóz): komunikat o wycofaniu, Mira z wozem czeka na ostatnim
   minionym punkcie trasy (strzałka trackera tam wskazuje), zasadzka zaczyna się od nowa.
4. **Pogrzebany Król (`side_ash_king`, poz. 64, Ezra, Popielne Pustkowia)**: na wydmach (x 420, z 360) mumie wychodzą z
   kopców piasku, pasek HP nad Ezrą, 2 fale.
5. Do oceny na oko: wysokość paska nad wozem, wielkość krzaków/kopców, czy okrzyki nie zasłaniają walki. Model wozu
   właściciela: `ReplicatedStorage.Assets.Npcs.quest_wagon` (pivot w środku dna, przód -Z) zastąpi proceduralny.
