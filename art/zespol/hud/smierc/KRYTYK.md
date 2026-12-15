Przegląd 2

rzecz: hud.smierc  wersja: v1
sylwetka: 5  styl: 5  wykonanie: 4  budzet: 4  miejsce: 4  srednia: 4.4
werdykt: NA STRONĘ
poprzednie poprawki: 1 zrobiona (żelazna płyta z 4 nitami, „Wstań teraz za 5” jako ciemny bursztyn z diamentem, rycinowe ikony wieży i latarni zamiast emoji), 2 zrobiona (stopka „1 HP · 10 s ochrony” i saldo ok. 13 px, (i) czytelne), 3 zrobiona (łupkowa tablica z fakturą i fazą, plakietki „Tu poległeś” / „Mirela · 14 m” ze słupem, latarnia na wczytywaniu powiększona). Emoji brak, tekst ≥12 px (telefon ≥11).
poprawki:
1. Wariant B (`wariant_b.png`, drogowskaz „3 Wstań teraz”): zamiast ikony jest pusty odstęp 22 px (`wariant_b.html:59`), przez co rząd wygląda na niedokończony obok wieży i latarni w 1 i 2. Wstawić rycinowy symbol (klepsydra albo diament) 20 px w kolorze bursztynu.
2. `makieta_pc.png`: objaśnienie „1” (y ok. 96–146) dotyka dolnej krawędzi pustego, przygaszonego panelu w lewym górnym rogu (y do ok. 104). Opuścić dymek o 16 px; przy okazji przygaszone resztki HUD (lewy górny panel, minimapa) mają tak niski kontrast, że wyglądają jak błąd renderu: albo wyraźnie 25–30 % krycia z zarysem, albo całkiem ukryć.
3. Ekran wczytywania (`zblizenie.png`): latarnia (ok. 80×150 px) stoi teraz dobrze, ale pas postępu i porada kończą się na y ok. 640, a dolne 80 px to pusta ciemność, a etapy „POŁĄCZENIE / ŚWIAT / POSTACIE” mają 12 px kapitalikami bez kontrastu dla zakończonych. Zakończone etapy kremowe, bieżący bursztynowy 13 px; blok latarnia + pasek przesunąć ok. 30 px niżej albo dodać pod nim drugą linię porady, żeby kompozycja nie wisiała.
