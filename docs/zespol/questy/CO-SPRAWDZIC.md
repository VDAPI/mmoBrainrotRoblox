# Questy: co sprawdzić w grze (2026-12-16, main 8a1f8b1c)

Wszystko z 13 kart audytu „audyt-questy2” jest na main. Nic nie było oglądane w Studio, więc tu lista do Twojego testu.

## Start gry (poz. 1–15)
1. Napad na placu, Mira odprowadza Cię do bramy (2. minuta), Heroiczna broń.
2. Pola z królikami: oszronione truchło wilka i scenka „Szron? W lipcu?”.
3. Lekarka nazywa się teraz Hedwiga; pierwsza mikstura przychodzi w queście z wilkami.
4. Basior (poz. 7, Wilcze Wzgórza) i Herszt bandytów (poz. 12, obóz przy trakcie): czy są wyzwaniem.
5. Zasadzka `banditRoad`: Mira prowadzi wóz od kamienia mapy Kupieckiego Traktu; rozstaje: przewrócony wóz, bandyci z krzaków, pasek wozu, porażka = powrót na ostatni postój. Szczegóły: docs/zespol/questy/R01/TEST-ZASADZKI.md.

## Okna i HUD
6. E przy NPC: jedno okno „Rozmowa” (duży portret, cel i nagroda od razu, „Przyjmij” w 2 kliknięciach, „Zapytaj” nie blokuje, oddanie i następny quest bez zamykania).
7. Dziennik (L): zakładka „Teraz”, liczniki, „Prowadź”/„Śledź”, Kronika, telefon lista → szczegóły.
8. Tracker Cele: linia „TERAZ · 84 m” z kompasem, klik w nazwę = prowadzenie, złoty błysk po ukończeniu kroku, linia „Łowy · Osiągnięcia”, na telefonie pigułka.
9. Znaczniki nad NPC: tarcza (fabuła), koło (poboczne), niebieski żeton (powtarzalne), zielony „?”; romb celu z metrami po poz. 15; obrys strefy na minimapie i „Jesteś w strefie”; opcja „Pełne prowadzenie questa” w ustawieniach.
10. Tablica ogłoszeń: zakładki Dziś/Tydzień/Łowy, nagroda wg trudności, seria z ochroną, Szlak dnia.

## Fabuła i poboczne
11. Obrona Lodowej Strażnicy (`iceWatch`, 3 fale + Komtur) i Stary Poganiacz z mamutami (Mamucia Tundra).
12. Łuk Miry: porwanie w obozie Kesry (~60), odbicie w kaplicy Twierdzy (~85).
13. Ilvar na szczycie: walka w 3 fazach; finał bez wymogu poz. 100.
14. Wybór 1 z 3 przy oddaniu `ruins` (poz. 24); `queensLegacy`: wybór heroiczny i karta końca rozdziału.
15. Łuk latarni (wybór zmienia zakończenie i tytuł), tytuły za łuki, ramki krain w Garderobie.
16. Zabijanie w drużynie lub obok obcego gracza: zabójstwo liczy się obu.

## Wiadomo, że brakuje
- Model wozu (dziś proceduralny; `Assets.Npcs.quest_wagon` go zastąpi), koła się nie kręcą.
- Okno rozmowy na telefonie zajmuje cały ekran (niski pas wymaga zmian w oknach).
- Okno gniazd Ciernia Vaela, 3 kolejne łuki flagowe, warianty tekstów zleceń łowieckich.
- Teksty z kierunkami/portalami czekają na otwarty świat (lista OTWARTY-SWIAT-TEKSTY.md).
