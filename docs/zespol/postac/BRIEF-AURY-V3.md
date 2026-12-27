# Aury v3: mają być widoczne i „wow” (właściciel, 27.12: „Aury wydają się nic nie zmieniać”)

Wcześniej: „efekty i aury wow, nie takie proste”. Kod działa, za słabe są dane. Zmienia się tylko `Data/CosmeticStyles`
(wpisy `aura_*` swojej grupy) i, gdy trzeba, kolory tych aur w `Data/Cosmetics`. Bez nowych tekstur i bez nowego kodu.

Każda aura ma trzy piętra, które działają razem:
1. **Znak** (podpis): jeden duży kształt nazwany jednym słowem, widoczny z przodu na starcie garderoby, z tyłu i z kamery
   gracza (35 studów). Najczęściej stoi za plecami (`back`, `locked`, długie życie, `tilt` 0, 3–5,5 studa) albo nad głową.
2. **Ziemia**: wyraźny krąg, pieczęć albo plama pod stopami, 4,5–7 studów, stale obecna (`locked`, życie 5–8 s, zakładka
   dwóch–trzech naraz, żeby nie migała), wolny obrót tam, gdzie pasuje.
3. **Ruch**: drobiny własnego kształtu wokół całej postaci, po obu stronach sylwetki, także z przodu na bokach, z rytmem.

Zasady: twarz i środek stroju zostają czyste (nic dużego i jasnego przed torsem); barwa mocna i czysta, nie szara mgła;
żywych najwyżej 60, emiterów najwyżej 5, krycie 12–45; znak i ziemia z `keep`; 24 aury różne w sylwetce, nie tylko kolorem.
Nic nie może wyglądać jak krew. Każdą da się odróżnić od „bez aury” na miniaturze wysokiej na 150 px, w dzień i w nocy.
