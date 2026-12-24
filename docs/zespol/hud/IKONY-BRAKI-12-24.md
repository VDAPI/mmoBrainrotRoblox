# Brakujące ikony (2026-12-24): zasady dla agentów

Właściciel: „nie wszystkie elementy miały grafiki, np. gdy wyskoczyło powiadomienie ukończenia czegoś w bestiariuszu,
była domyślna emotka, nie ikonka w naszym stylu”. Cel: gracz nigdzie nie widzi znaku z czcionki emoji ani znaku
typu ◆ ❖ ★ w miejscu, gdzie powinna być ikona.

## Kod
- Ikona = `UI/Components/ArtIcon` (`Key` z `Logic/UiArt`, `Glyph` = zapas) albo `UI/Components/IconLabel` (ikona + tekst
  w jednym wierszu, zamiast znaku wklejonego w napis). Bez Fusion: `UiArtState.decorate / retarget`.
- Klucze: `UiArt.hudIcon(<nazwa>)` (kolorowe; lista `UiArt.HUD.icons`, podgląd art/ui/ui_hudicons_*.png), `UiArt.menu`,
  `UiArt.title`, `UiArt.effect`, `UiArt.skill`, `UiArt.cosmetic`, `UiArt.shop`, `UiArt.achCategory`, `UiArt.mapIcon`,
  `UiArt.service`, `UiArt.boss`, `UiArt.banner`. Rodzina potwora: `hudicons/crest_<rodzina>`.
- Nowe nazwy z tej rundy (obrazki powstają równolegle, używaj śmiało): alchemy bestiary cave coins craft feast glory
  heart herb luck mana mining npc parcel recall revive ship star stats swap trade unlock upgrade wagon; cząsteczki
  emotek fx_clap flex heart laugh moon note puff sleep snow sparkle tear wolf; herby gildii `UiArt.banner(id)`.
- Najpierw użyj istniejącej ikony; nowej nazwy nie dodawaj sam, tylko zgłoś w raporcie.
- `Glyph` zapasu: nigdy znak emoji (tests/noemoji: ⚔ ☠ ⚒ ⚖ ❄ ☘ ♥ ✉ ⚠ ⚗ też rysują się kolorowo), tylko zwykły
  (★ ◆ ▲ ■ ● ≡ ◈ » !). Strzałki ›, ▲▼ rozwijania, ✓ przy odhaczeniu i × zostają tekstem: to nie są ikony.
- Napis w Locale się nie zmienia. Nie zmieniaj układu bardziej, niż wymaga ikona; na telefonie nic nie może się uciąć.
- Płynność: bez nowych pętli i bez Computed na klatkę; w listach jedna ikona na wiersz.

## Obrazki
- Bez krwi, ran, gore (moderacja). Poważne fantasy. Czytelne w 24–32 px: mocna sylwetka, ciemny kontur.
- Nowe rysunki idą na NOWE arkusze (wgrane arkusze mają się nie zmienić, tests/uiart pilnuje sum).
