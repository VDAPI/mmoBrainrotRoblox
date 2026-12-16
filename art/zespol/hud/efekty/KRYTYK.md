# Krytyk: hud.efekty (R01), Przegląd 2

```
rzecz: hud.efekty  wersja: v1
sylwetka: 4  styl: 4  wykonanie: 4  budzet: 4  miejsce: 4  srednia: 4.0
werdykt: NA STRONĘ
poprawki:
1. Ramka celu na makieta_pc.png, makieta_tel.png i wariant_b.png to płaski prostokąt „Wilkołak z Mgieł / Lv 39” bez portretu, inny niż cel z medalionem w hud.uklad; podmienić na cel z uklad (cz_cel), a rząd efektów celu zaczepić pod jego klinem.
2. Plakietki stosów nachodzą na sąsiada: „5” nad Podpaleniem celu (505–525/86–102 PC, 375–392/62–78 tel.) wchodzi w górną krawędź listwy, a „+2” na telefonie (245–268/92–108) w ramkę licznika; dać listwie 8 px wolnego od góry albo plakietki w prawy dolny róg ikony.
3. makieta_pc.png: lista „Dobre · 4 więcej” kończy się na y ≈ 340 (limit z przeglądu 1 to 330) i jej lewa krawędź (218) styka się z objaśnieniami 1–3 (22–205); skrócić listę o 1 wiersz albo przesunąć objaśnienia pod y ≈ 440, żeby między listą a dymkami było ≥ 12 px.
```

Poprzednie poprawki: (1) jedna lista na raz, tuż pod rzędem, szer. ≈ 220, przerywana linia usunięta — zrobione. (2) Ramka postaci = medalion + klin z hud.postac, liczby „1240 / 2000” czytelne — zrobione. (3) Jeden zestaw rycinowych ikon SVG z obrysem, złe 34 px ośmiokąt / dobre 28 px zaokrąglone, liczniki ≥ 12 px, Furia jako „7/10” zamiast kresek — zrobione; bez emoji. Telefon ma teraz „×” 44 px przy liście dobrych. Zbliżenie (dobre/złe, wersja bez koloru, stany czasu, kapsuła 24m/2m) jest czytelne i przekonujące. Wariant B (złe 40 px z paskiem i liczbą zawsze) dobrze pokazuje alternatywę.
