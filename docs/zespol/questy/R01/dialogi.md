# questy.dialogi: okno rozmowy z NPC, okno questa, kroki „porozmawiaj” (R01, audyt)

Autor: projektant-ui + pisarz. Makieta: `img/dialogi.png`.

## Jak jest teraz

- **Dwa okna tej samej wielkości 1080×700** (`Logic/WindowFrame.luau:51`): „Rozmowa” (`NpcDialog`) i „Quest” (`QuestDialog`).
  Klik w wiersz questa zamyka pierwsze i otwiera drugie (`QuestController.luau:65-71`).
- **NpcDialog**: portret 3D 120×140 (telefon 88×104, `WorldLayout.luau:347`), imię, rola, jedna losowa kwestia
  (`NpcDialog.luau:111-139`), potem lista: kroki „»” rozmowy (`:314-361`), questy ? ! … · (`:362-428`), usługi (`:474-488`).
  E zawsze otwiera listę, także gdy jest w niej jedna sprawa (`NpcController.luau:317-329`).
- **QuestDialog**: portret tylko 84×96 (`WorldLayout.luau:303`), strony p1..pN po 140 znaków z „Dalej ›”, cele
  i nagrody dopiero na ostatniej stronie (`QuestDialog.luau:423`), stopka „Nie teraz / Przyjmij” (`:753-790`).
- **Dane** (policzone w Lune): 70 questów fabuły (wszystkie ze stronami), 113 pobocznych: 25 × 2 strony, 74 × 3, 14 × 4
  (średnio 2,9) + 24 strony ciągu („p1b”). 119 questów ma stronę odpowiedzi (`Logic/Dialogue`): 217 odpowiedzi bez
  efektu, 55 `focus`, 25 `hint`, 19 `item`.
- **Kroki „porozmawiaj/przekaż”**: 43 w grze. Zawsze 3 odpowiedzi, 1 dobra (`QuestTalk.luau:167-192`). Własną dobrą
  odpowiedź ma 25, własną złą 24; reszta to 6 ogólnych wypełniaczy („Nie widziałeś mojego konia?”, `pl.luau:11710-11715`).
- **Kliknięcia** (typowy poboczny, 3 strony, odpowiedzi na p2): E → wiersz → Dalej → odpowiedź → Dalej → Przyjmij =
  **6 kliknięć, 2 okna**. Oddanie i następny quest: E → ? → Oddaj → [okno znika, czekanie do 1,8 s,
  `QuestController.luau:61,194-199`] → ! → Dalej ×2 → odpowiedź → Przyjmij ≈ **9**.

## Problemy

1. **[duży] Krok „porozmawiaj” to zgadywanka bez stawki.** 18 z 43 kroków ma dobrą odpowiedź „Przychodzę w sprawie:
   {quest}.”, obok „Gdzie tu można coś zjeść?”. Wybór jest oczywisty, zła odpowiedź tylko daje burę NPC
   (`offReply`, `pl.luau:11716-11718`). Gracz klika 3 razy zamiast 1 i nic nie wybiera. Wypełniacze psują ton poważnego fantasy.
2. **[duży] Za długa droga do „Przyjmij”.** 6 kliknięć, 2 okna, do 420 znaków fabuły, zanim gracz zobaczy cel
   i nagrodę (`QuestDialog.luau:423`). Przeczy zasadzie „krótki tekst, szczegóły pod (i)”.
3. **[duży] Odpowiedzi to loteria i blokada.** Efekt (◎ znacznik, prezent, „najpierw”) jest ukryty, a wybrać można tylko
   jedną na zawsze (`Dialogue.luau:151-152`). Bez odpowiedzi „Dalej” jest wyłączone (`QuestDialog.luau:324,779`). Gracz
   zgaduje, która odpowiedź da znacznik, i traci resztę kwestii NPC.
4. **[średni] Łańcuch „zamknij–czekaj–otwórz” po oddaniu.** Okno znika, toast „Quest ukończony” (`QuestController.luau:412`),
   po 0,3–1,8 s to samo okno otwiera się ponownie. Na łańcuchu fabuły 1–10 miga to co minutę.
5. **[średni] Zbędna lista przy jednej sprawie.** Gdy NPC ma tylko „?” albo fabułę, E i tak otwiera listę, potem drugie okno.
6. **[średni] Portret za mały i niespójny.** W oknie questa (tam, gdzie jest najwięcej tekstu NPC) portret ma 84×96 px na 1080 px okna.
   Nie ma twarzy NPC w kadrze, jest mała figurka.
7. **[średni] Telefon.** Okno 1080×700 przykrywa cały ekran razem z HUD. Główny przycisk ma 230 px, ale stoi w stopce
   pod listą, którą trzeba przewijać. Odpowiedzi mają 44 px, wiersze 52 px, czyli w porządku.
8. **[mały] Dwa słowa na jedno okno** („Rozmowa” / „Quest”) i dwa przyciski wstecz („Wróć” / „Nie teraz”).
9. **[mały] Brak skrótów**: 1–3 dla odpowiedzi, E/Spacja dla akcji głównej.

## Propozycja

1. **Jedno okno „Rozmowa”** z dwiema kolumnami: duży portret-popiersie (ok. 200×240, światło latarni z boku) z imieniem i rolą;
   po prawej sprawa. „Inne sprawy” i usługi pod portretem.
2. **E otwiera od razu najważniejszą sprawę**: ? → fabuła ! → krok rozmowy → poboczne ! → lista. Bez dodatkowego okna.
3. **Oferta na jednym ekranie**: haczyk ≤140 znaków (nowy klucz `.hook`), pod nim karta CEL + NAGRODA, „Przyjmij”.
   Strony p1..pN idą pod „Opowieść ▸” (ten sam wzór co `QuestCard`). Przyjęcie = **2 kliknięcia**.
4. **Odpowiedzi jako „Zapytaj (nie musisz)”**: można kliknąć każdą, odpowiedź NPC pojawia się pod pytaniem, nic nie blokuje.
   Efekt ma znaczek (◎ na mapie, ✚ prezent, ➜ najpierw). Prezent jest jeden na postać, jak dziś.
5. **Krok „porozmawiaj” bez quizu**: jeden wiersz „» Powiedz: <własna kwestia>”, a po nim `line` NPC. Gdzie jest własna zła
   kwestia, staje się **wyborem tonu** (np. uprzejmie / twardo): obie zaliczają krok, różni się tylko odpowiedź NPC. Usunąć `quest.talk.off1-6`.
   Brakuje 18 własnych kwestii (praca pisarza).
6. **Oddanie w tym samym oknie**: po „Oddaj” pasek nagrody (+EXP, złoto, przedmiot) błyska 1 s, NPC mówi następną kwestię
   i od razu pokazuje kolejną ofertę. Bez zamykania i bez osobnego toastu (jedna treść w jednym miejscu, UI-ZASADY §1).
   Oddanie + następny = **3 kliknięcia**.
7. **Telefon**: niski pas na dole ekranu (portret 56 px, kwestia, 1 rząd odpowiedzi, przycisk pod prawym kciukiem), HUD i świat widać nad nim.
8. **Klawisze**: 1–3 odpowiedzi, E/Spacja akcja główna, Esc „Nie teraz”. Kwestia NPC wpisuje się szybko, dotknięcie pokazuje ją od razu.
9. **Ładność**: portret w żelaznej ramce z bursztynową poświatą, kwestia NPC kursywą w dymku, przycisk główny bursztynowy
   (STYL C: bursztyn zamiast zieleni), plakietka „Lv N” zamiast zdania o niskim poziomie (szczegół pod (i)).

## Szybkie wygrane vs Duże zmiany

Szybkie (<1 h każda):
- Zdjąć blokadę „Dalej” przy odpowiedziach (`mustAnswer`).
- Znaczek efektu przy odpowiedzi (◎/✚/➜) z `Dialogue.option(...).effect`.
- Portret w `questDialog` taki sam jak w `npcDialog` (120×140).
- Klawisze 1–3 i E w obu oknach.
- Krok rozmowy z jedną sprawą: od razu otwierać wymianę, gdy NPC nie ma nic innego.
- Wyrzucić najbardziej absurdalne wypełniacze („konia”, „pogoda”).

Duże:
- Scalenie NpcDialog + QuestDialog w jedno okno z trybem telefonu.
- Klucze `.hook` dla 183 questów, czyli przepisanie ofert. Robi pisarz, partiami po łańcuchach.
- Wiele odpowiedzi na quest: zmiana `said` z jednej wartości na zbiór i `canSay` na serwerze, z migracją zapisu.
- Kroki rozmowy z wyborem tonu i 18 brakujących kwestii.
- Oddanie i kolejna oferta w jednym oknie (zamiast `continueAt`).

## Otwarty świat

- Okno nie zależy od map, ale teksty tak: `npc.<id>.where`, plotki karczmarza („w mieście”, „za bramą”) i `hint` z
  `map`, x, z (25 odpowiedzi, `Data/Quests/Side.luau:337`) wskażą złe miejsca po przebudowie regionów.
- Zablokować na czas planu świata: pisanie `.hook` i nowych `hint` dla regionów, które się przesuną. Zacząć od miasta
  w dolinie Łąk i od fabuły 1–10. Samo okno (pkt 1–4, 6–9) można robić od razu.

## Ryzyka i testy

- `tests/dialogue.spec.luau` (61 testów: strony, odpowiedzi, `recall`, limity 140 znaków) przy zmianie `said` na zbiór
  i przy kluczach `.hook`.
- `tests/questtalk.spec.luau`: test „3 answers, exactly one right” trzeba przepisać pod jedną kwestię lub ton.
- Specy UI-ZASADY §9 (TextCaps `dialogPage`, `dialogAnswer`, WorldLayout `npcDialog`/`questDialog`), test układu telefonu.
- Ryzyko: wiele odpowiedzi z `item` może dać kilka prezentów. Zostaje limit „jeden prezent na quest” na serwerze.
- Ryzyko: E od razu na sprawie może ukryć sklep. Dlatego „Inne sprawy” i usługi stoją zawsze pod portretem.

## Pytania do właściciela

1. Czy fabułę questa (dziś 2–4 strony) chowamy pod „Opowieść ▸”, a na wierzchu zostaje 1 zdanie? Rekomendacja: tak.
2. Krok „porozmawiaj”: zostawić wybór, ale tylko tonu (każda odpowiedź zalicza), czy jeden klik? Rekomendacja: wybór tonu tam, gdzie jest dobra kwestia, inaczej jeden klik.
