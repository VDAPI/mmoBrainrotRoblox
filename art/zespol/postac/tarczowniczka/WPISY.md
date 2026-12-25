# postac.tarczowniczka: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v4 (`v4_tarczowniczka.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`, `v4_maska.png`).
Źródło: `tools/postac/stroje/tarczowniczka.py` + `tarczowniczka_kit.py`; uruchomienie w nagłówku pliku.

## Co to jest
Wojowniczka z fiordów, para dla Najemnika Północy. Podpis zza pleców: dwa złożone krucze skrzydła z grzbietem
okutym brązem ponad barkami, pióra schodzą po łopatkach na ciężki szary płaszcz z plecionką. Pod nimi łuskowy
gorset, kolczuga do uda, błękitna tunika z krajką, buty z futrem, opaska z brązu i bursztynu.

- v1a: skrzydła nisko, jak pelerynka; z 35 studów czytały się jak ciemna narzuta.
- v1b: grzbiety skrzydeł ponad barkami; sylwetka skrzydeł widoczna z tyłu i z przodu. Wybrany.
- v2: v1b po poprawkach: skrzydła rozdzielone, jaśniejszy płaszcz, postrzępione lotki, rzędy łusek gorsetu jako osobne
  pasy (w v1 między rzędami były czarne szczeliny), krótszy płaszcz, 0 przebić.
- v3: ta sama koncepcja po uwagach krytyka. Wagi jak w grze (bez kości Cape), długie pióra gładkie i zaokrąglone,
  jaśniejsze końce i brzegi, wnętrze skrzydeł jaśniejsze, cieńsze i niższe okucie z przodu, węższe barki, ciemne boki
  gorsetu, tkana plecionka i sól na płaszczu, klamra jako mała rdzawa tarcza (#A2442F, wspólny kolor z Najemnikiem).
- v4: długie pióra w całości na `UpperTorso` (skrzydła stoją równo w chodzie i biegu), wewnętrzne krótsze o ok. 0,3 studa;
  płaszcz i tył tuniki unoszą się ok. 30 % mniej, brzeg wyżej o 0,18 (w środku o 0,38), łydka go nie przecina; wełna w jodełkę
  z miękkimi fałdami zamiast plecionki, sól tylko przy brzegu, wytłaczany karczek.

## Import (Roblox)
- 8 warstw = 8 obiektów GLB, skin do szkieletu ciała B v3, wspólny atlas 1024 + normal 1024 + MR 512. GLB jest na
  ciele B, bez głowy; wersję na kobietę robi `roblox_k.py`. Bez `cage_skip` i wycinania „box”.
- `L5_Plaszcz` (płaszcz, skrzydła, okucia, brosze) to jedna warstwa luźna: wpis w `OUTFITS[..]["loose"]`
  (`tools/postac/roblox_b.py`). Bez kości `Cape`: pióra mają `UpperTorso` (te na barku i z przodu częściowo `UpperArm`);
  płaszcz do bioder `UpperTorso`, niżej w 70 % `LeftUpperLeg` / `RightUpperLeg`, z przejściem między udami w środkowej
  jednej trzeciej. Tył tuniki i kolczugi ma te same wagi. Nie zamieniać płaszcza na sam `UpperTorso`: łydka w biegu
  przeszłaby przez niego.
- `L8_Opaska`: sztywna, waga `Head`; w grze najlepiej zwykły Accessory na `HatAttachment` / `FaceFrontAttachment`.
- `L6_Pas`: klamra-tarcza, toporek, róg, tabliczki, sakiewka i łańcuszki z bursztynem mają wagi tułowia.
- Światło i efekty: brak.

## Farbowanie (`v4_maska.png`)
- R: tunika z rękawami, kolor bazowy #5F7280. G: płaszcz, kolor bazowy #8F877A. Pióra, metal i skóra poza maską.

## Fryzury i broń
- Działa z wszystkimi 10 fryzurami kobiecymi (liczby w `v4_pomiary.json`, obraz `v4_wlosy.png`). Najlepiej: korona, kok, niski kucyk.
- Uwaga przy długich rozpuszczonych: półupięcie i fale leżą na skrzydłach i zasłaniają ich górę (kilka punktów
  włosów wchodzi w pióra); warkocz boczny i dwa warkocze leżą na barkach i broszach.
- Broń na plecach i w dłoni nie przecina stroju (`v4_bron.png`).

## Rejestr strojów i Localization
- Proponowane id: `outfit_b_tarczowniczka`, klasa Wojownik, wersja kobieca, para z Najemnikiem Północy.
- pl: „Tarczowniczka Północy”; en: „Shield-Maiden of the North”.
- opis pl: „Krucze skrzydła na barkach, łuski na piersi i sól fiordów na płaszczu.”; en: „Raven wings on the shoulders,
  scales on the chest and fjord salt on the cloak.”
