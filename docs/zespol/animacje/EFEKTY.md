# Etap 2: umiejętności, które robią wrażenie (od 2026-12-23)
Właściciel: „Umiejętności muszą być wow, te aury, te efekty, wszystko musi być takie wow. Nie takie proste.” oraz „nie tylko aury i efekty,
ogólnie wszystko: jak się używa, to żeby było takie fajne”. Bez rund ocen: wybiera krytyk, potem prosto do gry.

## Sześć taktów każdej umiejętności
Oceniamy całe odczucie użycia, zgrane z ruchem w `Data/SkillKeys/<id>`:
1. **Zapowiedź** (od 0 do trafienia): moc zbiera się tam, gdzie ruch ją prowadzi (dłoń, ostrze, stopy). Narasta, nie stoi.
2. **Uwolnienie**: jedna mocna klatka w chwili `hit` / `release`. Kontrast: tuż przed nią ciszej, w niej najjaśniej.
3. **Droga**: pocisk ma ciało, ogon i światło; cios ma łuk zgodny z prawdziwym torem ostrza.
4. **Uderzenie**: duży, czytelny kształt główny + warstwa średnia + drobiny. Uderzony wróg reaguje (odchylenie, przytrzymanie klatki, błysk).
5. **Ślad**: coś zostaje na 0,6–2 s (żar, szron, pęknięcia, dym, opadające pióra) i gaśnie samo.
6. **Dźwięk i kamera**: głos zapowiedzi, uderzenie, ogon; wstrząs według wagi umiejętności.

## Hierarchia siły
- **Zwykła** (odnowienie do ok. 8 s): zwarta, szybka, jeden świetny pomysł. Nie męczy przy setnym użyciu.
- **Mocna** (8–30 s): pełne sześć taktów, ślad na ziemi, światło otoczenia.
- **Popisowa** (ponad 30 s, przełomy, „ostatnie” umiejętności pul): widowisko: zmiana skali (coś dużego nad głową lub pod stopami), wyraźna cisza przed ciosem, fala przez cały obszar.
- **Aura / wzmocnienie**: mocne wejście (0,5 s), potem spokojna, rozpoznawalna obecność przy postaci, widoczna z kamery gry, bez zasłaniania.

## Pomysł przed cząstkami
Każda umiejętność ma jeden obraz, który da się opisać zdaniem („młot ze światła spada i rozbija posadzkę na promienie”). Inny kształt, nie inny kolor. Dwie umiejętności tej
samej klasy nie mogą mieć tego samego kształtu głównego.

## Twarde zasady
- Poważne fantasy. Bez krwi i bez koloru, który wygląda na krew; czerwień idzie w żar. Bez symboli religijnych. Bez widocznych klocków Neon.
- Czasy trafień, obrażenia, zasięgi: bez zmian. Efekt pokazuje prawdziwy zasięg (promień, stożek, linia z `Data/Skills`).
- Budżet na rzucenie: `Config.Vfx.perCast` (16 emiterów, 8 wiązek, 3 światła, 4 obrazy na ziemi), wiązki ≤ 10 na umiejętność; niska grafika i telefon grają
  kształt główny. Nic nie zostaje po efekcie. Szybkie łuki wiązkami (`RibbonOpts.beams`), nie śladem Trail.
- Bloom: jasność ≤ 1,4 dla koloru, szerokie warstwy `LightEmission` ok. 0,5; środek może być biały tylko przez 1–2 klatki.
- Efekt nie zasłania telegrafów bossów ani celu dłużej niż 0,25 s.
- Tylko tekstury, które mają ID w `Data/VfxTextures`. Nowa tekstura = propozycja w notatce, nie wymóg.
- Fakty ze Studio: pamięć projektu „vaelthorn-vfx-fakty” (skrót w komentarzach `SgKit` i `Sg<Klasa>`).

## Rubryka krytyka (0–5 każde, przechodzi średnia ≥ 4 i nic poniżej 3)
pomysł · zapowiedź i uwolnienie · siła uderzenia · czytelność z kamery gry · zgodność z ruchem · styl gry · oszczędność
