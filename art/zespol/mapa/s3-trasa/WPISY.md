# s3-trasa: wpisy do plików wspólnych (producent przenosi)

## DECYZJE
- 2026-12-17 (audyt nawigacja P3–P6, S3): przy włączonym otwartym świecie „Idź do” liczy najkrótszą trasę w studach
  (Logic/MapRoute.route: Dijkstra po mapach) od samej postaci: do wejścia na drogę (pierwszy punkt drogi, a z jej
  korytarza najbliższy punkt przed graczem), zakrętami drogi przez przełęcz, dalej resztą drogi w krainie celu.
  Jaskinie, lochy i mapy poza światem dalej portalem. Wyłączony przełącznik: stara trasa po portalach bez zmian.
- Marsz idzie zakręt po zakręcie (ścieżka do następnego punktu drogi), zmiana krainy na drodze go nie przerywa; pył
  ciągnie się dalej po kolejnych zakrętach. Pasek: „Kowal Dorgan · 1,2 km · ~2 min” (metry poniżej 1 km, nazwa
  skracana do 32 znaków), czas z szybkości postaci (wierzchowiec się liczy).
- Miękka bramka: przełęcze nie mają własnego poziomu w danych, więc ostrzeżenie bierze minLevel krainy za drogą (Data/Maps):
  trasa prowadzi dalej, tekst paska w kolorze ostrzeżenia, dymek „Uwaga: <kraina> od poz. N”, jeden toast na cel.
- Przycisk „Wóz” w pasku (gdy odblokowany posterunek w tej krainie i w krainie celu, a dojście + przejazd + dojście
  jest szybsze o Config.Nav.wagonGain s): prowadzi do woźnicy tej krainy (bezpieczniejsze niż otwieranie okna wozu z
  daleka: bez nowego remote, serwer sprawdza jak dotąd). Zastępuje cel prowadzenia woźnicą.

## SESJE
- s3-trasa (2026-12-17): Logic/MapRoute (worldRoute, firstExit, wayLevel, JOIN_REACH), Controllers/NavController,
  UI/NavRoute (nowy), Hud/NavBar, Config.Nav (routeEvery, wagonLoad, wagonGain), Localization nav.barTail*, nav.km,
  nav.m, nav.passWarn, nav.barWarn, nav.wagon, nav.wagonTip; tests/maproute.spec (świat S3).

## Na później
- Cel w tej samej krainie, ale gracz stoi na korytarzu drogi (np. w kanionie): odcinek idzie prosto (pathfinding), bez
  dołączania do reszty drogi. Wóz nie pamięta celu po przejeździe (gracz ustawia „Idź do” od nowa).
