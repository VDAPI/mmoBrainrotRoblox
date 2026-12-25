# Nocne testy płynności (24/25.12)

Laptop jest słaby i w Studio liczy serwer razem z klientem, więc liczą się porównania, nie same FPS. Skrypty: `tools/diag/` (kopie: pliki projektu,
folder `plynnosc-noc`, więc nie trzeba przenosić kodu do Studio). Wszystkie działają tylko w Play i same po sobie sprzątają.

Zasady: tryb testowy (`/testmode`) przed wszystkim, `/god` w walce, okno Studio na wierzchu i tej samej wielkości, jakość „wysoka”, o ile krok nie mówi
inaczej. Każdy pomiar w mieście i na Łąkach w tym samym miejscu i z tą samą kamerą (zapisać pozycję postaci i `CFrame` kamery). Poza częścią 1 czekać na
koniec budowy świata w tle. Nic nie kasować i nie zapisywać miejsca. Test, który dwa razy padnie, pominąć i zapisać błąd.
Wyniki: `/mnt/project-files/plynnosc-noc/wyniki-809.txt` i `wyniki-po-paczce.txt`, dopisywane po każdym teście.

## Część A: zapis 809, przed paczką świata

1. **Wejście do gry** (20 min). Świeży Play. Zmierzyć czas ekranu wejścia i czy budynki obok stoją od razu. `/walkperf start`, 60 s chodzenia po mieście, gdy krainy
   się budują, `/walkperf stop`. Zapisać wszystkie linie `[S1 pomiar]`. Powtórzyć po końcu budowy. Skok z nazwą to nasz skrypt, bez nazwy: serwer, silnik albo
   skrypt bez pomiaru.
2. **Pamięć, punkt startu** (5 min). `memory_diff.luau` z `LABEL = "start"` na kliencie i na serwerze, w mieście po końcu budowy. Osobno w trybie edycji, tylko
   odczyt: czy istnieje `ServerStorage.RBX_ANIMSAVES` i ile ma obiektów (`#x:GetDescendants()`).
3. **Miasto i Łąki** (25 min). W mieście, potem na Łąkach przy 13–15 potworach w 60 studach: `client_stats.luau` (klient), `script_profile.luau` (serwer).
   Na Łąkach także `physics_server.luau` (serwer) i `physics_ab.luau` (klient). Porównać z pomiarem 3.
4. **Walka z efektami** (30 min). `watch.luau` (klient, `SECONDS = 30`) podczas: a) Auto Polowania na Łąkach w grupie, b) tego samego z klasą, która ma najwięcej
   efektów obszarowych (Mag), umiejętności bez przerwy, c) bossa (`/boss spawn grimrok`) z jego atakami. Przy b i c także `script_profile.luau`.
5. **Co kosztuje obraz** (15 min). `render_ab.luau` w mieście na placu i na Łąkach. W pomiarze 3 karta laptopa potrzebowała w mieście ok. 30 ms na klatkę, więc tu widać, co
   odchudzić dla telefonów i słabszych kart.
6. **Ustawienia jakości** (15 min). Miasto, to samo miejsce: `client_stats.luau` przy jakości niskiej, średniej i wysokiej, po 20 s od zmiany. Przy każdej zrzut ekranu.
   To zastępuje telefon: Studio pokaże układ telefonu, ale nie jego szybkość.
7. **Wycieki** (60 min). `memory_diff.luau` (klient i serwer, `LABEL` z nazwą kroku) po każdym: a) 5 razy wejście i wyjście z tej samej jaskini, b) kolejne 5 razy,
   c) 3 razy sala bossa z walką, d) 10 śmierci i odrodzeń, e) 5 teleportów miasto–Łąki. Zawsze mierzyć w mieście, 60 s po powrocie. Wyciek to wzrost, który
   powtarza się po b tak samo jak po a.
8. **Okna** (15 min). `windows.luau` (klient, konto admina). Szukamy otwarcia powyżej 100 ms i „left” większego od zera w drugiej rundzie.
9. **Tłum w mieście** (15 min). Ubrać postać w strój warstwowy ze śladem lub aurą i zwierzakiem, potem `crowd.luau`. Mierzy tylko rysowanie postaci. Jeśli pamięć laptopa pozwoli:
   Test > Clients and Servers z 2 graczami i `watch.luau` w mieście.
10. **Długa gra** (60 min, na koniec). Auto Polowanie na Łąkach przez godzinę bez przerywania Play. `memory_diff.luau` (obie strony) i `watch.luau` na początku, po 30 i po 60 min.

## Część B: po wejściu paczki świata (`swiat/paczka-12-24`), z `Packages`

1. Punkt A1 od nowa: czas ekranu wejścia, czas budowy świata z logu `[S1 pomiar]`, skoki w trakcie budowy.
2. Punkt A3 od nowa, te same miejsca i podobna liczba potworów.
3. Marsz przez granice krain z `/walkperf`: miasto, Łąki, Mroczny Bór i miasto, Łąki, Wybrzeże. Raz od razu po wejściu, raz po końcu budowy. Zapisać miejsca skoków.
4. Punkt A2 i krok a z A7: czy pamięć po budowie jest taka sama jak na 809.

Gdy zabraknie nocy: A1–A5, A7 i B1–B2 są najważniejsze. A1–A5 muszą być przed paczką, bo potem nie będzie z czym porównać. A6–A10 można zrobić po niej.
