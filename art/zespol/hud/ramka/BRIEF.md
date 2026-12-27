# Brief: ramka gracza (`hud.ramka`), 2026-12-27, trzy wersje do wyboru

Właściciel o dzisiejszej ramce (`_wspolne/dzis_w_grze.png`, 387 x 116): „Cała ta oprawa jakaś taka niemrawa, nie wiem”,
potem: „Nie chodziło o to, że jest bez wyrazu, po prostu nie podoba mi się”. Czyli NIE „to samo, tylko z większą liczbą
ozdób”, tylko inny pomysł: kształt, układ, materiał. O znaczku zwierzaka: „daj żeby to bardziej wyglądało jak zwierzak,
a nie fioletowe nic”. Każda wersja to inny pomysł; robisz tylko swoją i nie zaglądasz do pozostałych.

## Co ramka musi pokazać (nic nie dodawaj, nic nie gub)
- popiersie postaci (`_wspolne/postac.png`, zrzut z gry; w grze to nieruchomy ViewportFrame w kole albo prostokącie),
- nick (do 20 znaków) i poziom (1–100), przy VIP mała plakietka po nicku,
- życie: najważniejsze, z liczbą „2 194 / 2 194”; na nim jasny odcinek tarczy; przy niskim życiu ramka czerwienieje,
- jeden zasób: mana (niebieska) albo energia (złota), z liczbą, wyraźnie mniejszy od życia,
- znaczek klasy (`klasa_*.png`), tarcza PvP (klikana, min. 32 px), przycisk Auto (okrągły, 36 px, klikany; symbol
  dwóch strzałek w kole i 3 kropki),
- zwierzak: pyszczek (`pet_*_b.png`), jego poziom i postęp PD (dziś kółko kropek), klikany (pole dotyku 44 px). Gdy gracz
  nie ma zwierzaka, ramka wygląda na skończoną także bez niego.

## Granice
- Najwyżej 300 x 94 px (rysowane 1:1; PC pokazuje x1,18, telefon ok. x0,75). Wersja może mieć inny kształt, byle nie
  większe pole i nie szersza niż 300 ani wyższa niż 120. Środek ekranu wolny.
- Życie i mana czytelne kątem oka w walce, na jasnym niebie i na ciemnym tle. Najmniejszy tekst 12–13 px przy 1:1.
- Reszta HUD-u (`_wspolne/tlo_gra_dzien.jpg`): granat/łupek, mosiężne obwódki, okrągła minimapa. Nowa ramka ma obok
  tego pasować. Poważne fantasy, nie kreskówka. Czcionki: Merriweather (nick), Open Sans (liczby).
- Wykonalne w Roblox: prostokąty z zaokrągleniem, gradienty, obwódki, obrócone prostokąty, obraz z atlasu (jeden nowy
  malowany obraz do 1024 x 256 jest dozwolony, ale narysuj go w SVG/Pillow sam), maska koła. Żadnych filtrów rozmycia
  ani backdrop-filter. Nic nie działa co klatkę.
- Bez emoji: rysuj symbole w SVG.

## Pliki: tylko `art/zespol/hud/ramka/<litera>/`
- `ramka.html` + `ramka.png`: 1280 x 900, na górze ramka w grze (wycinek `_wspolne/tlo_gra_dzien.jpg` lewy górny róg,
  dzisiejsza ramka zakryta twoją) ok. x3; pod spodem stany w x2: zwykły (kapłan, mana), wojownik z energią i niskim
  życiem, z tarczą, bez zwierzaka, długi nick + VIP + poziom 100, oraz telefon 1:1 w skali 0,75 i PC w skali 1,18.
- `czysta.png`: sama ramka (stan zwykły, zwierzak smok poz. 3) x3 na przezroczystym tle, 900 px szer.
- `OPIS.md` do 25 linii: pomysł, wymiary (px przy 1:1), z czego to w Roblox, NAJSŁABSZY PUNKT uczciwie jednym zdaniem.
Render: `bash art/zespol/hud/_kit/render.sh <html> <png> <szer> <wys>` (albo playwright, deviceScaleFactor wg potrzeby).
Każdy PNG obejrzyj narzędziem Read i poprawiaj, aż nic się nie nachodzi, nie ucina i wygląda na skończone. Nie zmieniaj
kodu gry ani innych folderów, nie commituj, nie pushuj, nie uruchamiaj podagentów. Przeczytaj też `docs/zespol/GUST.md`.
Odpowiedź końcowa: do 8 linii (pomysł, wymiary, najsłabszy punkt, ryzyka wdrożenia).
