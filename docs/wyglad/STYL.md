# Styl gry Vaelthorn: kierunek C „Chłodny zmierzch”

Właściciel 2026-12-15 12:34: „jestem zdecydowany zdecydowanie na klimat C”. Ten plik to biblia stylu dla wszystkich
obszarów (miasto, mapy, areny, UI). Każdy agent czyta go razem z `docs/zespol/GUST.md`. Rendery wzorcowe:
`/mnt/project-files/zespol/styl/R01/C_*.jpg` (wjazd, z lotu, brama, dom, jezioro). Scena: `art/zespol/styl/scena/`,
porównanie z A i B: `docs/zespol/styl/WZORZEC.md`.

## Nastrój w jednym zdaniu
Granatowy wieczór w górach: zimne niebo z chmurami i gwiazdami, ośnieżone szczyty widoczne na tle nieba, a cała
ciepła energia sceny pochodzi z okien, latarni i ognia. Poważne fantasy, czytelne bryły, zero kreskówkowej słodyczy.

## Światło (presety w kodzie)
- `Data/Maps` → `LIGHT.stylC` (wieczór) i `LIGHT.stylCNight` (noc). Mapy przechodzą na nie przy przebudowie
  (najpierw miasto). Długi wieczór robi `dayClock` (jak Mroczny Las), noc = `stylCNight`.
- Wartości wzorca: ClockTime 18.0, Brightness 1.8, ExposureCompensation 0.25, Ambient 70,78,95, OutdoorAmbient
  95,105,130, ColorShift_Top 255,170,120, EnvironmentDiffuse 0.6 / Specular 0.4.
- Atmosphere: density 0.30, offset 0.05, haze 1.4, glare 0.3, color 130,148,185, decay 80,90,130. Szczyty MUSZĄ być
  widoczne (density > 0.35 je chowa).
- MapLooks (post): ColorCorrection contrast 0.16, saturation -0.05, tint 228,234,255; Bloom 1.1 / 30 / próg 0.95
  (żeby świeciły okna i latarnie); SunRays 0.08; chmury cover 0.6, density 0.7, kolor 170,180,205.
- Na telefonie i niskiej grafice bloom słabiej, ale okna Neon zostają jasne.

## Paleta
| Rola | Kolor | Materiał |
|---|---|---|
| Tynk | #CFC7B6 | Plaster |
| Belki, ramy okien | #3B2A1F | Wood |
| Dach główny / drugi | #343B47 / #4B3A35 | Slate (listwy gontu = dach x0.72 jasności) |
| Kamień murów / ciemny / jasny | #8E8C88 / #5E5C59 / #A7A49D | Slate |
| Drzwi, okiennice | #2E2017 / #2F4652 | WoodPlanks |
| Okna, latarnie | #FFB35C | Neon + PointLight 255,186,110 (latarnia 20 studów, Brightness 2.2) |
| Metal (słupy, oprawy) | #1E1E22 | SmoothPlastic |
| Sztandar / złoto herbu | #1E2A44 / #C9A050 | Fabric / SmoothPlastic |
| Kwiaty w skrzynkach | #B5524A, #D9B44A | SmoothPlastic |
| Sosny (3 odcienie) | #24442F, #203C2A, #2B4C35 | SmoothPlastic |
| Teren: trawa / liściasta | #557A45 / #3F6136 | + Terrain.Decoration (wysoka trawa) |
| Teren: skała / łupek / śnieg | #5C6168 / #4E545B / #DCE5F0 | |
| Teren: bruk / ziemia / piasek | #7E7B76 / #5F5242 / #A79E86 | |
| Woda | #17585F, przezroczystość 0.3, odbicie 0.6, fale 0.06 | |

Akcenty ciepłe (okna, ogień, złoto) zajmują mało miejsca, ale są najjaśniejsze w kadrze. Nic poza nimi nie jest
nasycone. Czerwień tylko w kwiatach i drobnych akcentach.

## Język brył
- Budynki z prostych brył z wyraźnym konturem: ciemne belki na jasnym tynku, stromy ciemny dach z okapem 1.8 i listwami
  gontu, kamienna podmurówka, wysunięte piętro, komin z czapą. Skala: drzwi 3.6 x 6.4, parter 9, piętro 8.
- Każde okno: rama, jeden pionowy słupek (NIGDY krzyż ze szczeblin: zakaz właściciela), okiennice, parapet; część okien świeci (ok. 50–60%). Latarenka przy każdych drzwiach.
- Kamień: baszty z blankami, łuki z klińców (większy klucz), herb-romb, sztandary 5 x 12.
- Faktura tylko tam, gdzie widać z bliska (tynk Plaster, dach Slate, ziemia). Bez szarych pudełek, bez płaskich ścian
  bez belek, bez dachów bez okapu.

## Świat
- **Teren nigdy nie jest płaski** (właściciel 2026-12-15 12:35: „wszystko jest takie płaskie… nudne”). Każdy kadr ma
  różnice wysokości: wyżyny, tarasy, skarpy, wzgórza w środku mapy, nie tylko góry na horyzoncie. Osady stoją na
  zboczach i tarasach, droga wspina się i opada.
- **Dynamika i miejsca „wow”**: przełęcze między szczytami, przejścia pod górą (tunel, skalny łuk, dziura w skale),
  mosty nad wąwozami, wodospady, punkty widokowe. Każdy obszar ma co najmniej jedno takie miejsce na drodze gracza.
- **Gęsto zabudowane osady**: domy blisko siebie, w kilku rzędach i na różnych poziomach, uliczki, podwórka, płoty,
  szopy, stragany. Nie pojedyncze domki rozrzucone po trawie.
- **Mury idą za terenem**: wspinają się po zboczu, mają baszty na załomach i schodkowe blanki, nie stoją jako jeden
  płaski blok na równinie.
- Horyzont zamykają osobne ostre szczyty ze śniegiem (300–600 studów, śnieg od ok. 235), zalesione pogórze, dolina
  z drogą. Zero niewidzialnych ścian i kwadratowych krawędzi (zob. otwarty świat, `docs/zespol/swiat`).
- Drogi z bruku ok. 18 studów, latarnie co ok. 24 studia na zmianę po obu stronach.
- Las gęsty, kępami, z polanami; nie stoi na drogach ani w osadach. Wysoka trawa wszędzie poza brukiem.
- Woda ciemny turkus, brzeg piaskowy.

## UI (kierunek dla obszaru C)
- Te same barwy: granat i łupek jako tło, ciepłe złoto/bursztyn jako akcent i podświetlenie, kremowy tekst.
  Drewniane okna zostają (decyzja 2026-12-09), ale ciemniejsze, chłodniejsze drewno i bursztynowe akcenty zamiast
  zieleni tam, gdzie się da. Szczegóły ustali runda UI.

## Do sprawdzenia przy każdej rzeczy (dla krytyka)
1. Czy w kadrze wieczoru najjaśniejsze są ciepłe światła, a nie tynk czy niebo?
2. Czy sylwetka czyta się na tle granatowego nieba (kontur dachu, blanki, czubki sosen)?
3. Czy kolory mieszczą się w palecie wyżej (żadnych nowych nasyconych barw)?
4. Czy szczyty są widoczne z oczu gracza?
