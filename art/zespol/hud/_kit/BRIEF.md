# Brief dla projektanta jednego elementu HUD/UI (obszar `hud`, runda R01, 2026-12-15)

Właściciel (głosowo): każdy element gry ma swojego agenta, który sprawdza „co tam się dzieje, co się robi i jak to
zoptymalizować, żeby było czytelne, wygodne, ładne, funkcjonalne i miało faktyczny sens”. „Mamy miesiąc, ma być
zrobione jak najlepiej.” Ty odpowiadasz za JEDEN element (w zadaniu). Runda R01 = audyt + makiety. NIE zmieniasz kodu
gry, nie commitujesz, nie używasz Studio ani komputera właściciela.

## Przeczytaj najpierw
- `/home/user/mmobrainrotroblox/docs/zespol/GUST.md` (gust właściciela), `docs/wyglad/STYL.md` (styl C, sekcja UI),
  `docs/zespol/hud/KARTA.md` (ten obszar), `docs/UI-ZASADY.md` (§1, §2, §5–§7 i to, co dotyczy twojego elementu),
  `.claude/agents/projektant-ui.md` (twoja rola).
- Kod swojego elementu (ścieżki w zadaniu) i `src/shared/Logic/HudZones.luau` / `PhoneHud.luau` (gdzie stoi na ekranie).
  `docs/DECYZJE.md` jest duży: tylko grep po nazwie elementu.
- Decyzje właściciela, których się trzymasz: mało tekstu na wierzchu, szczegóły pod (i)/„Więcej ▸”/Alt; HUD żelazny,
  okna drewniane; nic nie zasłania niczego, wszystko się zwija; podglądy 3D nie kręcą się same; bez krwi na obrazach.
  Zmiana decyzji tylko jawnie: „(zmienia decyzję z <data>)”.

## Co robisz
1. **Audyt** z kodu: co gracz widzi i robi (PC i telefon), co jest nieczytelne, niewygodne, brzydkie, zbędne albo
   zepsute (z dowodem plik:linia). Porównaj słownie z dobrymi grami (WoW, Lost Ark, Albion, Margonem, Roblox RPG).
2. **Makiety** nowego wyglądu w zestawie `art/zespol/hud/_kit/` (kierunek C, rodzina A domyślnie). Masz być
   kreatywny i ambitny wizualnie: to ma wyglądać jak dobra, droga gra fantasy, nie jak strona www. Możesz dopisywać
   własny CSS w swoim HTML (gradienty, cienie, SVG inline, ozdobne narożniki), ale bazuj na zmiennych i klasach
   kit.css, żeby makieta działała w każdej rodzinie (?r=A|B|C). Ikony: emoji albo proste SVG inline.
   - `makieta_pc.html` → `makieta_pc.png` (1280×720, ekran gry z tłem `.screen`; twój element w prawdziwym miejscu,
     reszta HUD może być przygaszona/szkicowa) + 2–4 objaśnienia `.callout` (data-n="1"…), krótkie.
   - `makieta_tel.html` → `makieta_tel.png` (844×390, `.screen.phone`), jeśli element jest na telefonie.
   - `wariant_b.html` → `wariant_b.png`: inny pomysł na ten sam element (inny układ/kształt, nie tylko kolor).
   - opcjonalnie `zblizenie.html` → `zblizenie.png` (1280 × dowolna wys. ≤ 900, `.sheet`): stany elementu
     (np. pełny/pusty/odnowienie/najechany, wąski ekran) obok siebie, duże.
   Render: `bash /home/user/mmobrainrotroblox/art/zespol/hud/_kit/render.sh <plik.html> <plik.png> <szer> <wys>`
   (5. argument `ALL` daje _A/_B/_C). W HTML: `<link rel="stylesheet" href="../_kit/kit.css">` i na końcu body
   `<script src="../_kit/kit.js"></script>`. Tła: `.screen` (miasto nocą), `.screen.brama`, `.screen.lot`.
   **Każdy PNG obejrzyj narzędziem Read** i poprawiaj, dopóki nic się nie ucina, nie nachodzi, tekst jest czytelny
   i wygląda pięknie. Teksty po polsku, w limitach UI-ZASADY §2.
3. Sam oceń wynik rubryką `docs/ZESPOL.md` §5 (sylwetka, styl, wykonanie, budżet, miejsce) i popraw najsłabszy punkt.

## Pliki (tylko w swoim folderze `art/zespol/hud/<rzecz>/`)
- `AUDYT.md` (do ~6 KB, po polsku, prosto): **Teraz** (5–8 punktów) · **Problemy** (ranking, dowód) ·
  **Propozycja** (co zmienić w wyglądzie i działaniu, P1…P6, każda z wielkością S/M/L) · **Co zostawić** ·
  **Pytania do właściciela** (max 2, z rekomendacją) · **Wdrożenie** (pliki do zmiany, komponenty wspólne, ryzyka).
- `karta.json`: `{"id":"hud.<rzecz>","dzial":"Interfejs: HUD" lub "Interfejs: okna","tytul":"<2–4 słowa>",
  "autor":"Projektant UI","etap":"Koncepcja","wersja":"v1","opis":"<max 300 znaków: co to i co nowego widać>",
  "zmiana":"<max 400 znaków: najważniejsze poprawki względem gry teraz>","gdzie":"<gdzie w grze, max 100>",
  "obrazy":["makieta_pc.png","makieta_tel.png","wariant_b.png",…]}` (ścieżki względne, pierwsza = najlepsza).
- HTML i PNG makiet. Nic poza swoim folderem nie zmieniasz (kit tylko czytasz; brakujący wspólny styl dopisz u siebie).

## Odpowiedź końcowa (max 12 linii)
`rzecz / obrazy / 3 największe problemy teraz / 3 najważniejsze zmiany / pytania do właściciela / ryzyka wdrożenia`.
