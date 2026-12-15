# Wzorzec stylu Vaelthorn (obszar `styl`, runda R01)

Stan: 3 kierunki na stronie odbioru (runda `styl-R01`), czeka na ocenę właściciela. Po wyborze zwycięzca (albo
mieszanka z notatek) przechodzi do `docs/wyglad/STYL.md` i do presetów światła w `src/shared/Data/MapLooks.luau`.

## Skąd ten wygląd (co robi „dobra gra Roblox fantasy”)
1. **Duży, prawdziwy teren zamiast płaskiej mapy.** Osobne ostre szczyty (300–600 studów) ze śniegiem od ok. 235
   studów, skalne zbocza, zalesione pogórze 400–700 studów od środka, dolina z drogą. Góry zamykają horyzont, więc nie
   ma niewidzialnych ścian ani kwadratowych krawędzi.
2. **Atmosfera Roblox** (`Atmosphere` z Haze 0.9–1.4): dalekie góry robią się niebieskawe, scena ma głębię.
3. **Wysoka trawa = dekoracja terenu** (`Terrain.Decoration`), rusza się sama. Zero kosztu modeli.
4. **Proste bryły, czytelne kolory**: domy i brama z części (bloki, kliny), 3–4 kolory na budynek, ciemne belki na
   jasnym tynku, mocny kolor dachu. Faktura tylko na ziemi (bruk, trawa) i tam, gdzie z bliska widać.
5. **Ciepłe światła na chłodnej scenie**: świecące okna (Neon), latarnie z PointLight co ok. 24 studia wzdłuż drogi.
6. **Gęste lasy z polanami**: setki prostych sosen (piramidki z 4–5 pięter, 3 odcienie), kępy według szumu.

## Kierunki (wartości dokładnie jak na renderach)

| | A Jasna alpejska baśń | B Złota godzina | C Chłodny zmierzch |
|---|---|---|---|
| Godzina / szerokość | 13.8 / 38 | 16.8 / 30 | 18.0 / 30 |
| Brightness / Exposure | 3.2 / 0.15 | 2.8 / 0.1 | 1.8 / 0.25 |
| Ambient / OutdoorAmbient | 95,100,115 / 140,150,170 | 125,110,100 / 165,145,130 | 70,78,95 / 95,105,130 |
| ColorShift_Top | 255,244,225 | 255,205,150 | 255,170,120 |
| Atmosphere density/offset/haze/glare | 0.28 / 0.08 / 1.2 / 0.25 | 0.33 / 0.1 / 2.0 / 0.7 | 0.30 / 0.05 / 1.4 / 0.3 |
| Atmosphere color / decay | 205,225,245 / 110,145,190 | 232,205,175 / 160,120,100 | 130,148,185 / 80,90,130 |
| ColorCorrection contrast/sat/tint | 0.10 / 0.15 / 255,253,248 | 0.12 / 0.18 / 255,243,228 | 0.16 / -0.05 / 228,234,255 |
| Bloom int/size/thr | 0.7 / 24 / 1.3 | 0.8 / 28 / 1.2 | 1.1 / 30 / 0.95 |
| Chmury cover/density | 0.45 / 0.55 białe | 0.35 / 0.5 kremowe | 0.6 / 0.7 sine |
| Woda | #1F8593, przezr. 0.35 | #23808A, 0.35 | #17585F, 0.3 |
| Trawa / trawa liściasta | #7DA64B / #5D8C3E | #8FA34E / #6F8238 | #557A45 / #3F6136 |
| Skała / łupek / śnieg | #707680 / #646B73 / #F4F7FB | #7A7166 / #6B6258 / #FBF3E6 | #5C6168 / #4E545B / #DCE5F0 |
| Bruk / ziemia / piasek | #9A958A / #7E6B50 / #CDBF97 | #9C8E7A / #806445 / #D4BE8E | #7E7B76 / #5F5242 / #A79E86 |
| Tynk / belki | #EFE6D2 SmoothPlastic / #5B3B26 Wood | #E6D3AE Plaster / #4A2D1B Wood | #CFC7B6 Plaster / #3B2A1F Wood |
| Dach / dach 2 | #3F587A / #A2442F (gładkie) | #8E4A2E / #6E4A3A (Slate) | #343B47 / #4B3A35 (Slate) |
| Kamień / jasny kamień | #B3AEA4 / #D6D1C6 (gładkie) | #A89A86 Slate / #CBBCA4 Limestone | #8E8C88 / #A7A49D (Slate) |
| Okiennice / sztandar | #3F6B5A / #22305A | #7A3B2A / #6B1F24 | #2F4652 / #1E2A44 |
| Okna (Neon) / latarnie | #F4C36A / x0.8 | #FFB347 / x1.0 | #FFB35C / x1.4 |
| Sosny (3 odcienie) | #2F5B3C #29513A #386846 | #44663A #3B5C34 #4E7341 | #24442F #203C2A #2B4C35 |

## Język budynków (wspólny dla kierunków)
- Skala: drzwi 3.6 x 6.4, kondygnacja 9 (parter) i 8 (piętro), piętro wysunięte o 1 studs, dach stromy (spadek ok.
  1.05–1.25 x połowa głębokości), okap 1.8.
- Belki 0.8–1 grube, wystają 0.15–0.3 przed tynk; zastrzały w skrajnych polach; belka środkowa na 0.42 wysokości.
- Każde okno: rama, krzyż, okiennice, parapet; na parterze skrzynka z kwiatami. Przy drzwiach kamienne węgary,
  daszek, latarenka.
- Dach: płyta + 5 listew gontu + deska okapowa + kalenica; kolor listew = dach x0.72 jasności.
- Kamień bramy: baszty 11x31 z blankami, łuk z 13 klińców (klucz większy), herb-romb, sztandary 5x12.
- Nie: płaskie pudełka bez belek, czyste szare bloki, dachy bez okapu, okna bez ram, białe ściany bez podmurówki.

## Teren i kompozycja
- Droga z bruku 18 studów (Cobblestone 9 od osi, pas Ground do 13), prowadzi od wjazdu przez bramę w góry.
- Las nie stoi na drodze (22 studia wolne) ani w osadzie; polany tam, gdzie szum < -0.25.
- Woda: jezioro przy osadzie + rzeka wpadająca z gór; brzeg piaskowy.
- Teren w Studio: przed zrzutem przesuń prawdziwą kamerę Studio i odczekaj ok. 5 s (daleki teren ma niski LOD).

## Pliki
- Scena: `art/zespol/styl/scena/teren.luau`, `budowa.luau`, `kierunki.luau` (uruchamiane przez Studio MCP; scena stoi
  w `workspace._StylTest` na x≈3000 i jest kasowana po zdjęciach, teren też).
- Rendery: `/mnt/project-files/zespol/styl/R01/{A,B,C}_{wjazd,lot,brama,dom,jezioro}.jpg`, karty `R01/karty.json`.
