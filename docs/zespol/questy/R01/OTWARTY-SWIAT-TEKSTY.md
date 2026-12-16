# Teksty z kierunkami i portalami do przepisania po złączeniu świata (Q-otwarty-swiat, 2026-12-16)

Lista dla wątku świata (`docs/zespol/swiat/PLAN.md`, etap S2 i przebudowy krain S4). **Teraz nic tu nie zmieniamy**:
teksty dalej mówią prawdę o dzisiejszych mapach. Każdy wpis przepisuje się w tym samym commicie, w którym znika portal
albo przesuwa się miejsce, o którym mówi. Zasada na nowe teksty (audyt `teksty.md`): kierować przez nazwę miejsca
(strzałka, mapa i znacznik pokażą resztę), nie przez stronę świata ani portal.

Skąd lista: `src/shared/Data/Localization/pl.luau`, klucze `quest.*` i `npc.*`, wzorce „portal”, „brama/za bramą”,
„na zachód/wschód/północ/południe” i przymiotniki stron świata.
Razem 133 teksty (audyt policzył 8 o portalu i 49 z kierunkami węższym wzorcem; tu szerzej, żeby nic nie umknęło).
Odpowiedniki w `en.luau` mają te same klucze.

## 1. Portale (13) — przepisać razem z usunięciem portali krain (S2)

Quest `portal` (id zostaje, bo to klucz zapisu postaci) zmienia treść na „wyjdź wschodnią bramą na trakt do Łąk”.
`npc.portalmaster` zostaje, jeżeli Mistrz Portali obsługuje dalej jaskinie, arenę i kamienie (PLAN §2: „co zostaje
osobno”); inaczej zostaje woźnicą albo zarządcą kamieni (decyzja wątku świata).

| Klucz | Tekst (pl) |
|---|---|
| `quest.portal.text` | Przejdź przez portal przy wschodniej bramie na Szepczące Łąki. Czeka tam Zwiadowczyni Mira. |
| `quest.portal.bark.accept1` | Brama na wschodzie, za nią portal. Gobliny przyszły stamtąd, sprawdź, skąd. |
| `quest.portal.p1` | Gobliny nie wzięły się znikąd. Za wschodnią bramą stoi portal na Szepczące Łąki. |
| `quest.toDuskwood.bark.accept1` | Trakt do Boru zaczyna się za portalem. Szukaj niebieskich latarni. |
| `quest.ashen.bark.accept1` | Brama z Żeber stoi zaraz za portalem. Czekam pod żebrami. |
| `quest.side_ash_salve.bark.accept1` | Kesra stoi przy portalach. Trzymaj słój prosto, maść lubi się rozlewać. |
| `quest.side_ash_glands.bark.done1` | Kopce widać aż od portali. Wracaj, mam dla ciebie coś jeszcze. |
| `quest.side_ash_den.p3` | Stadem rządzi Matka Hien, stara i sprytna. Padnie ona, rozbiegnie się reszta, i na drodze od portali będzie spokój. |
| `npc.portalmaster.name` | Mistrz Portali Teodor |
| `npc.portalmaster.role` | Mistrz Portali |
| `npc.oblivion_monk.where` | przy wschodniej bramie, naprzeciw Mistrza Portali |
| `quest.portal.goal` | Przejdź przez wschodni portal na Szepczące Łąki. |
| `quest.portal.hook` | Za wschodnią bramą stoi portal na Szepczące Łąki. Po drugiej stronie czeka Zwiadowczyni Mira. |

## 2. Bramy (51) — sprawdzić przy przebudowie miasta i krain

Miasto zostaje z 4 bramami = 4 drogami (PLAN §2), więc większość zostaje prawdziwa. Sprawdzić teksty o bramach krain
(„brama z Żeber”, „za bramą Boru”): w ciągłym świecie bramą krainy jest przełęcz albo posterunek.

| Klucz | Tekst (pl) |
|---|---|
| `npc.teacher.greeting.info` | Zwoje zapomnienia sprzedaje teraz Mnich Ignacy przy wschodniej bramie. |
| `npc.stablemaster.where` | w stajni przy bramie |
| `npc.farmer_bartosz.where` | na farmie za bramą Łąk |
| `quest.side_granary.p1` | Spichlerz świeci pustkami, a zima nie pyta, czy zdążyliśmy. Bartosz z farmy za bramą miał przysłać zboże dwa tygodnie temu. |
| `quest.side_granary.progress` | Bartosz czeka na zamówienie. Farma leży tuż za bramą Łąk. |
| `quest.side_stable_ride.p2` | Masz go na postronku. Odprowadź go do Radosza, do stajni przy bramie miasta. On go osiodła. |
| `quest.side_stable_ride.progress` | Odprowadź ogiera do stajni przy bramie miasta i porozmawiaj z Radoszem. |
| `quest.goblinCamp.bark.accept1` | Obóz leży za wzgórzem na wschodzie. Dym widać z bramy. |
| `quest.side_granary.bark.accept1` | Farma stoi za bramą, na zachód od kapliczki. Bartosz jest uparty, ale słowny. |
| `quest.frostRuins.bark.accept1` | Przy bramie czeka Mira. Powiedz jej, że to ode mnie. |
| `quest.frostSign.bark.accept1` | Dobiesław stoi przy wschodniej bramie. Nie daj mu się rozgadać o musztrze. |
| `quest.frostSign.comp.back1` | Zgubić się we własnym mieście? Czekam przy bramie. |
| `quest.toDuskwood.p2` | Jeśli gdzieś szukać jego ludzi, to tam. Za Bramą Zmierzchu trakt pilnuje Zwiadowca Borin. Znajdź go. |
| `quest.cult.bark.accept1` | Osada jest za palisadą na północnym wschodzie. Nie idź główną bramą. |
| `quest.cryptGate.p1` | Pod Bramą Krypty kult zawiesił pieczęć. Od tej pory widma wychodzą na urwiska, nawet w dzień. |
| `quest.cryptGate.bark.done1` | Wracaj. Nie stój pod tą bramą dłużej, niż musisz. |
| `quest.warcampCages.say.gate` | Wejdę bramą. |
| `quest.runesOfBinding.p3` | Przynieś mithril i pokonaj magmowe golemy, które pilnują Serca. Brokk czeka przy Bramie z Żeber. |
| `quest.azgor.p1` | Przed bramą Paleniska Kajdany grzeją się dalej. Dopóki Azgor płonie, stop się nie zatrzyma. |
| `npc.runesmith_brokk.where` | przy Bramie z Żeber, obok Kesry |
| `quest.iceWatch.p2` | Przed bramą stoją zamarznięci wartownicy. Nie wpuszczają nikogo, kto nie należy do Straży. |
| `quest.iceWatch.bark.accept1` | Weź pieczęć. Wartownicy przy bramie nie pytają o imię. |
| `npc.huntress_wanda.where` | przy Bramie Zmierzchu w Mrocznym Borze |
| `npc.gravedigger_bogumil.where` | przed bramą cmentarza w Nawiedzonych Ruinach |
| `quest.side_moonOil.p2b` | A w Borze to znaczy, że droga przestaje być drogą. Zanieś olej Myśliwej Wandzie przy Bramie Zmierzchu. |
| `quest.side_moonOil.progress` | Baryłka oleju dla Myśliwej Wandy przy Bramie Zmierzchu w Mrocznym Borze. |
| `quest.side_lampLighter.done` | Jego latarnia. Zapalę ją przy bramie, dziś w nocy. Słyszysz, jak wyją w Ostępach? Wataha nie wie jeszcze, że została sama. |
| `quest.side_apprentice.p1` | Ludzie w szarości brali kamieniarzy do roboty przy Bramie Krypty. Płacili dobrze. Leszek poszedł, bo chciał kupić własne dłuta. |
| `quest.side_apprentice.bark.accept1` | Krypta jest pod Bramą, na końcu drogi. Idź ostrożnie. |
| `npc.scout_ashen.where` | przy Bramie z Żeber na Spalonych Pustkowiach |
| `quest.side_ash_glands.p3` | Trzy miejsca: przy płytach, na których salamandry się wygrzewają, nad Żarzącym Lejem i pod Bramą z Żeber. |
| `npc.skald_ragnvald.where` | przy Bramie Olbrzymów na Przełęczy |
| `npc.squire_asmund.where` | przed bramą Lodowej Strażnicy |
| `quest.side_fp_spurs.p2` | Połóż je przed zaryglowaną bramą i zapal świece. Niech brama zobaczy, że wróciłem. |
| `quest.side_fp_spurs.progress` | Złóż ostrogi i zapal świece przed bramą Lodowej Strażnicy, przegoń sześć lodowych żywiołaków przy Strażnicy. |
| `npc.portalmaster.where` | przy wschodniej bramie, naprzeciw stajni |
| `npc.trainer.where` | przy stajni koło wschodniej bramy |
| `quest.miraTaken.p2` | Mira zostaje z nami przy bramie. Utrzymaj obóz, dopóki nie padnie ostatni z nich. |
| `quest.miraTaken.done` | Kiedy walczyliśmy przy bramie, przeszli od tyłu. Miry nie ma. Na piasku został szron i jej wisior. |
| `quest.miraSign.say.watchers.reply` | Szare płaszcze. Od tygodnia stoją przy bramie i udają, że zbierają chrust. |
| `quest.side_granary.goal` | Zanieś zamówienie Bartoszowi na farmę za bramą. |
| `quest.side_moonOil.goal` | Zanieś olej Myśliwej Wandzie przy Bramie Zmierzchu. |
| `quest.side_lastLight.goal` | Obroń latarnię przy Bramie Zmierzchu przed watahą. |
| `quest.side_fp_spurs.goal` | Złóż ostrogi przed bramą i przegoń żywiołaki. |
| `quest.side_lampLighter.done.save2` | Jeśli wróci, wróci do światła. Postawię ją przy bramie. Bądź tu o zmierzchu. |
| `quest.side_lanternTrail.bark.accept1` | Zacznij od latarni przy bramie. Krople są świeże. |
| `quest.side_lastLight.p1` | Latarnia Stacha płonie przy bramie. Wataha bez przywódcy idzie za jej zapachem: oleju i brata, którego im zabrałeś. |
| `quest.side_lastLight.p2.save` | Zamknęłam go w starej chacie latarnika przy bramie. Wataha chce go z powrotem. |
| `quest.side_lastLight.progress` | Obroń latarnię przy Bramie Zmierzchu przed watahą: trzy fale, ostatnią prowadzi Wilczyca Mgieł. |
| `quest.side_fp_watchNight.title` | Warta przy bramie |
| `quest.side_fp_watchNight.p1` | Tamtej nocy stałem na warcie przy bramie. Kiedy przyszedł mróz, rzuciłem włócznię i uciekłem. |

## 3. Strony świata w krainie (69) — sprawdzić po przebudowie danej krainy (S4)

Krainy rosną 3–7× i dostają nowe drogi, ale układ wewnątrz krainy zostaje podobny; przepisać tylko te, w których
strona świata przestała się zgadzać (narzędzie: `lune run tools/quest_places.luau list` + mapa krainy).

| Klucz | Tekst (pl) |
|---|---|
| `quest.boars.text` | Dziki opanowały las na północ od pól. Przegoń je. |
| `quest.werewolves.text` | Wilkołaki polują w zachodnim lesie. Zapoluj na nie pierwszy. |
| `quest.morvane.done` | Umarli znów odpoczywają. Ale ognie na wschodzie płoną jaśniej. |
| `quest.side_granary.p3` | Zanieś mu to zamówienie z pieczęcią spichlerza. Farma stoi przy trakcie, na zachód od kapliczki pod starym dębem. |
| `quest.side_father.progress` | Koszyk z chlebem dla Wita. Chata rybaka stoi na północnym brzegu Żabiego Oczka. |
| `quest.side_smugglers.p1` | Ten przemytnik ma kryjówkę w jaskini na południu Łąk. Wszyscy o niej wiedzą i nikt nic nie robi. |
| `quest.side_totem.p1` | Gobliny w obozie na północnym wschodzie Łąk przestały się chować. Zwiadowcy widzieli totem i bębny. |
| `quest.side_venom.say.where.reply` | Na zachód od mojej chaty, przy wodzie. Zaznaczę ci, gdzie kumkają najgłośniej. |
| `quest.side_father.bark.accept1` | Chata ojca stoi na północnym brzegu oczka. Pewnie siedzi przy sieciach. |
| `quest.side_smugglers.bark.accept1` | Kryjówka jest w jaskini na południu. Przynieś księgę, nic więcej mi nie trzeba. |
| `quest.side_ore.bark.accept1` | Wyrobisko jest na wschodzie. List oddaj do rąk własnych, nie przez koboldy. |
| `quest.side_totem.bark.accept1` | Obóz na północnym wschodzie. Najpierw zwiadowcy, potem totem. Taki jest rozkaz. |
| `quest.warCouncil.done` | Krasnoludzka stal, łuska czegoś zimnego i kapłan, który odszedł na północ. Ilvar zniknął w Mrocznym Borze. Tam pójdziesz. |
| `quest.warCouncil.blacksmith` | Runy na tym toporze są krasnoludzkie, stal też. Taką kuje się tylko w Kuźni Głębin, daleko na wschodzie. Gobliny nie miały za co jej kupić. |
| `quest.werewolves.p2` | Przerzedź je w zachodnim lesie, zanim pełnia zrobi z nich armię. |
| `quest.werewolves.bark.accept1` | Zachodni las. Słuchaj wycia, ono cię zaprowadzi. |
| `quest.moonstone.say.believe.reply` | Polana na północ od obozu. Patrz na kamień, nie na wilki. |
| `quest.ents.bark.accept1` | Serce Puszczy leży w kotlinie na północy. Uważaj na korzenie. |
| `quest.cult.p1` | Kultyści mroku mają osadę na północnym wschodzie, za palisadą, z kręgiem kamieni i fioletowym ogniem. To oni nosili trumnę. |
| `quest.witchCounsel.say.way.reply` | Zachodni brzeg Trollego Bagna, przy chatach na palach. |
| `quest.queensLegacy.p3` | Potem idź do Ysolde. Chciała z tobą mówić o czymś na wschodzie. Mnie nie powiedziała, o czym. |
| `quest.queensLegacy.done` | Anzelm długo patrzył na pierścień. Ród Vael miał drugą gałąź, ukrytą na wschodzie. Mira jest ostatnią z rodu. Ilvar o tym wie. |
| `quest.queensLegacy.done2` | Drzewce masz w ręku. Ysolde mówi, że na wschodzie ognie płoną jaśniej. Jeśli kult szuka grotu, szuka go w ogniu. |
| `quest.queensLegacy.alchemist` | Na wschodzie ognie płoną jaśniej. Moi dostawcy ze wschodu nie wracają, a ci, którzy wrócili, mówią o krasnoludach, które kują dla obcych. |
| `quest.queensLegacy.say.east` | Co jest na wschodzie? |
| `quest.ashen.p2` | Od miesiąca nie przyszła stamtąd żadna karawana, a nocą łuna na wschodzie jest jaśniejsza niż kiedykolwiek. |
| `quest.warcampCages.say.cages.reply` | Po zachodniej stronie obozu, przy płocie z kości. |
| `quest.mineDepths.done` | Spis mówi wprost: zimne żelazo idzie szybem w głąb, do Kuźni Głębin, a stamtąd na północ, do przełęczy. |
| `quest.burntTemple.p1` | Na południu, za Ognistą Żyłą, było miasteczko. |
| `quest.burntTemple.p2` | To pustelnik, Brat Kaspar. Chcę wiedzieć, co widział, bo nikt z miasteczka nie uciekł na zachód. |
| `quest.burntTemple.done2` | Kaspar mówi, że płomień spadł z nieba w jedną noc, a rano tych, którzy przeżyli, wyprowadzono łańcuchem na wschód, ku Kuźni. |
| `quest.wyvernLair.p1` | Wywerny z Turni latają teraz nocą, na północ, i wracają bez ciężaru. |
| `quest.wyvernLair.say.north.reply` | Na północ. To chcę wiedzieć dokładniej. |
| `quest.deepforge.p1b` | Renegaci kują w środku broń ze znakiem smoczego pazura, a skrzynie czekają na wysyłkę na północ. |
| `quest.coldFire.p4` | Północny wiatr niesie śnieg w środku lata. Tam zabrali Mirę. Na Lodowych Szczytach czeka Zwiadowca Halvar. |
| `quest.mammothTundra.p1` | W obozie łowieckim olbrzymów, na południe od cmentarzyska mamutów, leżą zbroje. Nie olbrzymie. Rycerskie, zdarte z oszronionych ciał. |
| `quest.mammothTundra.bark.stuck1` | Obóz łowiecki jest na południe od cmentarzyska. Szukaj dymu. |
| `quest.side_lampLighter.bark.accept1` | Nora jest na północnym skraju Ostępów. Idź, zanim się rozmyślę. |
| `quest.side_lampLighter.bark.stuck1` | Wilcza Nora jest na północy Ostępów, na końcu bocznej drogi, przy skałach. |
| `quest.side_falseMarks.bark.stuck1` | Znaki stoją przy samej drodze do osady, od wschodniej strony. |
| `quest.side_cultCages.say.where.reply` | Na podwórzu, po zachodniej stronie. |
| `quest.side_witchCauldron.bark.stuck1` | Chata stoi na palach na zachodnim skraju moczarów. |
| `quest.side_ash_partners.say.way.reply` | Na północnym grzbiecie. Zaznaczę ci sztolnię. |
| `quest.side_ash_heirlooms.p3` | Resztę pamiątek skorpiony zawlokły do gniazd pod wschodnimi zaspami. Przynieś je, ile zdołasz. |
| `quest.side_ash_heirlooms.say.drifts.reply` | Wschodnie zaspy. Uważaj na ogony. |
| `quest.side_ash_altar.p1` | Na ołtarzu wschodniego dziedzińca przez trzysta lat paliło się kadzidło za królów. Zgasło, kiedy umarł ostatni kapłan. |
| `quest.side_ash_altar.progress` | Kadzidło zapalone na ołtarzu wschodniego dziedzińca w Grobowcach Pustyni i mumie odparte od ołtarza. |
| `quest.side_ash_masks.p4` | Od kiedy w Kuźni na wschodzie znów płonie, piasek nie śpi. Może po tej nocy zaśnie choć na trochę. |
| `quest.side_ash_masks.p4.faces2` | Od kiedy w Kuźni na wschodzie znów płonie, piasek nie śpi. Może po tej nocy zaśnie choć na trochę. |
| `quest.side_ash_avenue.bark.accept1` | Aleja jest na zachód od wozów. Posągi zobaczysz z daleka. |
| `npc.skald_ragnvald.line3` | Zimą słowa zamarzają w ustach. Dlatego na północy sagi są krótkie. |
| `npc.scholar_vigdis.line1` | Przyszłam z południowego archiwum. Książki o smokach pisali ludzie, którzy smoka nie widzieli. |
| `quest.side_fp_howl.p2` | Od jesieni nikt tego nie zrobił, a ja jestem za stara na tę drogę. Skała stoi na północy, przy szlaku nad Jeziorem Harpii. |
| `quest.side_fp_howl.say.road.reply` | Na północ, wzdłuż potoku. Zaznaczę. |
| `quest.side_fp_verse.done2` | Krótko. Na północy sagi muszą być krótkie. Weź coś za trud. |
| `quest.side_fp_hoard.p1` | Kiedy jezioro zamarzło, wzięło też rzeczy wioski. Leżą w lodzie przy zachodnim brzegu: skrzynia, tarcza, miecz. |
| `quest.side_fp_tusks.p3` | Bierz tylko od tych, które musiały paść. Potem przywiąż słup u zachodniej stopy łuku. |
| `quest.side_fp_shields.progress` | Połóż jałowiec pod trzema tarczami na zachodnim murze Strażnicy i zdobądź cztery pieczęcie od zamarzniętych rycerzy. |
| `quest.side_fp_shields.bark.accept1` | Trzy tarcze na zachodnim murze. Ich imiona są wyryte na umbach. |
| `quest.side_fp_letter.p1` | Od lat piszę z uczoną Vigdis z południowego archiwum. |
| `quest.side_fp_letter.say.who.reply` | Uczoną z południowego archiwum. Upartą, jak wszyscy uczeni. |
| `npc.arenamaster.where` | przy południowym wejściu Ristalle |
| `quest.boars.goal` | Przegoń dziki z lasu na północ od pól. |
| `quest.goblinCamp.goal` | Rozbij obóz goblinów na wschodzie. |
| `quest.werewolves.goal` | Zapoluj na wilkołaki w zachodnim lesie. |
| `quest.miraTrail.done` | Kurier mówi, że dziewczynę zabrały wywerny. Na północ, na Lodowe Szczyty, „do Ilvara, zanim zima dojrzeje”. |
| `quest.miraTrail.say.wagons.reply` | Nic. Wozy były przynętą. Prawdziwy ładunek poszedł na północ. |
| `quest.miraTrail.bark.half1` | Kierują się na północ. Ku górom. |
| `quest.side_fp_watchNight.bark.accept1` | Wrota są na zachodzie. Stań pod nimi i nie cofaj się. |

## Poza listą

- `quest.journal.dir.*` (4): nazwy kierunków róży wiatrów w trackerze (UI), nie opis drogi.
