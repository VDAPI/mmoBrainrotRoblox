# Stroje z bossów: Grimrok i Vaelgrath (brief, 2026-12-27)

Właściciel: „chciałbym, żeby każdy boss dropił oddzielny, pasujący do regionu klimatem i uzbrojenia”. Osiem strojów, po jednym na klasę i
bossa, dla mężczyzny i kobiety. Wzór techniczny: `NAGRODY.md` (gotowe warstwy stroju źródłowego bez części, nowa mapa koloru 1024 i jedna
nowa sztywna ozdoba na `UpperTorso`), `tools/postac/nagrody.py`, przykłady w `nagrody_stroje.py`.

**Poprzeczka.** Te stroje to trofeum. Gracz ma z 35 studów od tyłu poznać, z którego bossa jest strój, i nie może pomyśleć „to ten strój ze
sklepu w innym kolorze”. Dlatego: ozdoba może być większa niż w `NAGRODY.md` (do 1500 trójkątów, cały strój do 12 000), ma zmieniać
sylwetkę (tył i bark), a mapa ma mieć nowy rysunek i podział jasne/ciemne, nie samo przebarwienie. Własna normalna, gdy znika znak źródła.
Dwa, trzy duże kształty zamiast wielu drobnych. Bez krwi, ran i mięsa; kości czyste, zwierzęce, stylizowane. Bez ludzkich czaszek.

## Grimrok, Wódz Goblinów (Szepczące Łąki, 20 poziom)
Obejrzyj: `art/ui/single/bossowie__boss_grimrok.jpg`, `/mnt/project-files/zespol/bossy/R06-w-grze/grimrok_wejscie.jpg`.
Zardzewiałe, nitowane blachy z odzysku, kościane rogi i kły, lina, podarte mszystozielone płótno, malowane pasy kość słoniowa + ochra,
topór wodza. Wspólny znak: **trzy ukośne pasy** (jasna kość) i rogi. Prosty, dziki, wczesny komplet: bogaty kształt, żadnego blasku.
Ma się różnić od kompletu Boru (tam zieleń i drzewo): tu rządzi rdza i kość, zieleń tylko w szmatach.

| Plik / look | Id | Klasa | Źródło | Zdjęte (propozycja) | Nazwa pl / en | Ozdoba |
|---|---|---|---|---|---|---|
| `nag_wodz_wojownik` | `outfit_warrior_meadows` | Wojownik | `pogromca` | kapelusz, peleryna | Zdobywca Topora / Axe-Taker | na lewym barku czaszka dzika z rogami na rdzawej blasze, na plecach krótka żerdź z podartym sztandarem wodza |
| `nag_wodz_mag` | `outfit_mage_meadows` | Mag | `druid_jesieni` | barki, liscie | Szaman Kopca / Mound Shaman | za karkiem czaszka jelenia z szerokim porożem, na nim sznury z kościanymi talizmanami |
| `nag_wodz_kaplan` | `outfit_cleric_meadows` | Kapłan | `straz_switu` | skrzydla | Strażnik Bębna / Drumkeeper | duży bęben wojenny ze skórą i liną na plecach, namalowane trzy pasy |
| `nag_wodz_lowca` | `outfit_hunter_meadows` | Łowca | `straznik_lasu` | peleryna, kolczan | Goblini Tropiciel / Goblin Stalker | prawy bark i kark z wielkich kłów i futra, z tyłu szczęki sideł; zostaw miejsce na kołczan |

## Vaelgrath, Smok Mrozu (Lodowe Szczyty, 100 poziom)
Obejrzyj: `art/ui/single/bossowie__boss_vaelgrath.jpg`, `/mnt/project-files/zespol/bossy/R06-w-grze/vaelgrath_gniazdo.jpg`.
Jasnoszare popękane łuski, ostre grzbiety z lodu w chłodnym błękicie, ciemna stal, biel szronu, zimny błękit oka. Wspólny znak: **grzebień
lodowych kolców i duża łuska**. Najbogatszy komplet w grze: kształt i materiał, światło tylko w małych akcentach. Ma się różnić od Maga
Szronu i Strażnika Szronu (tam płatki śniegu i granat): tu rządzi smok, czyli łuska, kolec, pazur, skrzydło.

| Plik / look | Id | Klasa | Źródło | Zdjęte (propozycja) | Nazwa pl / en | Ozdoba |
|---|---|---|---|---|---|---|
| `nag_smok_wojownik` | `outfit_warrior_frostpeak` | Wojownik | `rycerz_zmierzchu` | latarnia, peleryna | Smocza Straż / Wyrmguard | lewy bark z paszczy smoka, grzebień kolców lodu wzdłuż kręgosłupa |
| `nag_smok_mag` | `outfit_mage_frostpeak` | Mag | `popielny_arcymag` | maska, ozdoby | Szept Lodowca / Glacierwhisper | wysoki kołnierz z czterech, pięciu lodowych kolców jak grzywa smoka, na piersi oko smoka |
| `nag_smok_kaplan` | `outfit_cleric_frostpeak` | Kapłan | `wyrocznia` | glowa, welony | Kapłan Zimnego Płomienia / Priest of the Cold Flame | za barkami obręcz z sześciu smoczych pazurów, w środku mały zimny płomień |
| `nag_smok_lowca` | `outfit_hunter_frostpeak` | Łowca | `cien` | kaptur, szal, koniecl, koniecr | Łowca Smoków / Dragonstalker | złożone smocze skrzydło jako półpeleryna z lewego barku, pazur na szczycie; miejsce na kołczan |

Źródło i zdjęte części wolno zmienić, gdy inne dają lepszy kształt (nie z listy już użytych w `NAGRODY.md` ani w tej tabeli; źródło musi
mieć wpis w `Data/OutfitsK`). Zmianę podać w raporcie.

## Co robi agent jednego stroju
- Pracuje w `/home/user/wt/nagrody-kod`, ale tworzy **tylko** `tools/postac/nagrody_boss/<look>.py` (z `OUTFIT = ("<id>", {look, name, base, off,
  paint, ornament})`, jak wpisy `OUTFITS`). Wspólnych plików nie zmienia, niczego nie commituje. Brak w narzędziu = do raportu.
- Wyniki: `/mnt/project-files/zespol/postac/K05/<look>/`: arkusz (`sheet`, mężczyzna i kobieta: przód, bok, tył, 3/4, bieg, kamera gracza 1x od
  tyłu), `obok_zrodla.png`, pliki `pack` w `pliki/`. Każde polecenie z `--only <id>`.
- Najpierw mały szkic (`draft`) w dwóch kierunkach, wybór, potem gotowa wersja; sam ogląda render 1x od tyłu i poprawia, zanim odda.
- Sprawdza: ozdoba nie wchodzi w głowę ani włosy, w biegu nie przecina rąk, u łowcy kołczan się mieści, kobieta ma ozdobę na miejscu.
