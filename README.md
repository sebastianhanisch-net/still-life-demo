# Muster suchen: Still Life maximaler Dichte – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-still-life-demo.streamlit.app/)**. Repo: `github.com/sebastianhanisch-net/still-life-demo`.

Stück der Reihe „Zellularautomaten“ in der „Konzepte“-Linie der Website „Sebastian Hanisch – Operations Research und Machine Learning“. Es setzt die Lebensspiel-Regel (B3/S23) voraus und fragt nach ihren **Fixpunkten**: ein **Stillleben (englisch Still Life)** ist ein Muster, das sich im nächsten Schritt nicht ändert. Gesucht ist auf dem n × n-Brett das Muster mit den meisten lebenden Zellen. Das Vehikel ist die Suche selbst: eine exakte Zeilen-Dynamische-Programmierung, zwei Löser (HiGHS, CP-SAT) und eine Lokalsuche (Simulated Annealing).

## Warum dieses Problem

Man kann ein Stillleben prüfen, ohne zu suchen, aber das größte zu *finden* ist ein Optimierungsproblem mit scharfen Nebenbedingungen. Die Kernfrage der Demo: **Wann ist „gefunden“ auch „bewiesen“?** Ein Löser meldet einen Wert und eine obere Schranke; erst wenn beide übereinstimmen, ist das Maximum bewiesen. Was ein Löser beweist, hängt an seiner Einstellung, und eine Lokalsuche beweist nie etwas.

## Modell

* **Brett n × n**, Zelle lebt oder ist tot. Ohne Angabe gilt **Variante A** („Ebene“, so zählt die Literatur): alles außerhalb des Bretts ist tot, und die Zellen im Ring um das Brett dürfen nichts gebären (genau drei lebende Nachbarn sind dort verboten). **Variante B** prüft nur die Zellen im Brett; außerhalb wird tot *gehalten*. Jede Zahl nennt ihre Variante.
* **0-1-Modell:** x_ij binär; je geprüfte Zelle ist s die Zahl der lebenden Nachbarn im Brett. Lebend: 2 ≤ s ≤ 3. Tot: s ≠ 3, kodiert mit einer Hilfsbinärvariable d (s ≤ 2 oder s ≥ 4). Ziel: Summe der x. **Zwei Kodierungen desselben Modells:** CP-SAT mit bedingten Ungleichungen (`OnlyEnforceIf`), HiGHS mit Big-M-Zeilen. Der LP-Wert gehört zur Big-M-Fassung. Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.
* **Lokalsuche:** Flip einer Zelle, Energie = −(lebende Zellen) + λ · (verletzte geprüfte Zellen), Metropolis-Regel, geometrische Abkühlung von T = 1,5 auf 0,35, bestes zulässiges Muster gemerkt. Wert 0 heißt: kein nichtleeres zulässiges Muster gefunden.
* **Prüfer:** jedes Muster wird auf zwei Rechenwegen geprüft (Verschiebesummen und Schleife); die Tests rechnen einen dritten (Mengen-Schritt, Faltung).
* **Zähleinheiten:** lebende Zellen (Wert), **Konflikte** (CP-SAT), **Knoten** (HiGHS), **Schritte** (Lokalsuche) werden nie gegeneinander verglichen; Sekunden sind Einzelmessungen auf einem geteilten Rechner.

## Methodik

* **Live in der App** (jeweils unter 10 s je Klick, lokal gemessen): Zeilen-DP bis n = 8, Prüfer, Wahrheitstafel der Klauseln, eine Lokalsuche-Kette (höchstens 500 000 Schritte). **Eingefroren** (`referenz.json`): Löserläufe, LP-Werte, Zeilen-DP für n = 9, Verteilungen der Lokalsuche, Greedy. **Löser laufen nie in der App.**
* **Erzeugerskript** `tools/stl_make_tables.py` (nur Test-venv): `messen <gruppe>` schreibt Rohdaten nach `tools/rohdaten/`, `bauen` erzeugt `referenz.json`, `--check` prüft die Tabelle gegen Rohdaten und eine Neurechnung der billigen Teile. Die Entscheidungskriterien stehen im Skriptkopf und wurden **vor** den Läufen festgelegt.
* **Löser:** ein Faden (`num_workers = 1` bzw. `threads = 1`), Zeitgrenze 170 s bis n = 8, 600 s ab n = 9 (Variante B: 300 s ab n = 9), Zufalls-Seeds der Löser 0 bis 2 bei n = 8 und 9 in Variante A (B: nur 0), sonst 0; CP-SAT mit Standard-Parametern und mit `linearization_level = 2`; HiGHS mit `mip_rel_gap = 0`.
* **Lokalsuche:** 20 Zufalls-Seeds (100 bis 119), SplitMix64 (`stl_rng.py`, plattformfest), λ = 1, 2, 3 nebeneinander, 2·10^5, 2·10^6 und 10^7 Schritte (dort 6 Zufalls-Seeds). Die Abkühlung wurde grob abgestimmt (Vormessung, n = 8 und 10) und hier **nicht neu abgestimmt**.
* **Vergleichswert Greedy:** setzt Stücke einer Bibliothek aller zusammenhängenden Stillleben bis 4 × 4 zufällig, ein bewusst schwacher Vergleichswert, für diese Demo gebaut.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Windows 11, Python 3.14.6, OR-Tools 9.15.6755, highspy 1.16.1, SciPy 1.18.1, **ein Faden**, Wanduhr als Einzelmessung auf einem von anderen Prozessen mitbenutzten Rechner; Messdatum 2026-12-08. Konflikte (CP-SAT) und Knoten (HiGHS) sind verschiedene Einheiten und stehen nie gegeneinander. „Bewiesen“ heißt: Status optimal und obere Schranke gleich Wert (Auskunft des Lösers; die Zeilen-DP bestätigt es bis n = 9). Das Maximum ist die Höchstzahl lebender Zellen eines Stillebens.

| Frage | Befund | Test |
|---|---|---|
| Wie viele Zellen passen (Zeilen-DP, exakt)? | Variante A: 0, 4, 6, 8, 16, 18, 28, 36, 43 für n = 1 bis 9; Variante B: 0, 4, 6, 12, 16, 24, 30, 40, 48. Zahl optimaler Muster A: 1, 1, 2, 3, 1, 48, 2, 1, 76; B: 1, 1, 2, 1, 1, 1, 48, 1, 620. Gegen die Aufzählung aller Bretter bis n = 4, gegen beide Löser bis n = 7 und gegen die OEIS-Folge (Stufe K) bis n = 9 bestätigt. | `test_oracle_still_life.py`, `test_tables.py::test_zeilen_dp_eingefroren_gegen_literatur_und_live` |
| Wann sind A und B gleich? | Bei n = 1, 2, 3 und 5; bei den übrigen gemessenen n = 4 bis 10 verschieden (n = 4: 8 gegen 12, n = 8: 36 gegen 40; für n ab 11 gibt es keine Messung der Variante B). Der Ring 4 × 4 (12 Zellen) und das 6 × 6-Muster mit 24 Zellen sind in B optimal, in der Ebene (A) aber kein Stillleben (n = 6: A-Maximum 18). | `test_claims.py::test_a_gleich_b_genau_bei_n_1_2_3_5`, `::test_falle_b_bei_n6` |
| Welche Einstellung beweist was (A, ein Faden, 600 s)? | **HiGHS** beweist n = 9 (24 880 bis 31 827 Knoten, 78,8 bis 110,4 s, drei Zufalls-Seeds des Lösers) und n = 10 (86 054 Knoten, 304,5 s); n = 11 und 12 nicht (Schranke 70 bei Wert 64, Schranke 84 bei Wert 76). **CP-SAT mit Standard-Parametern** beweist bis n = 8 (13,3 bis 13,5 s, 355 306 bis 363 107 Konflikte), ab n = 9 nichts: die obere Schranke bleibt n² (81, 100, 121, 144). **CP-SAT mit `linearization_level = 2`** beweist n = 9 (62 674 bis 71 424 Konflikte, 102,1 bis 124,7 s, drei Zufalls-Seeds) und n = 10 (91 163 Konflikte, 198,1 s), n = 11 und 12 nicht (Schranken 72 und 86). | `test_claims.py::test_a_highs_beweist_bis_n10_und_nicht_n11_n12`, `::test_a_cpsat_standard_beweist_bis_n8_und_ab_n9_nichts`, `::test_a_cpsat_lin2_beweist_n9_und_n10_aber_nicht_n11_n12`, `::test_n9_drei_zufalls_seeds_der_loeser` |
| Gegenfall: Was beweist bei n = 8? | Alle drei Einstellungen, mit sehr verschiedenem Aufwand: CP-SAT Standard 355 306 bis 363 107 Konflikte, `linearization_level = 2` 1 178 bis 1 399 Konflikte (Standard braucht mindestens das 254-fache und höchstens das 308-fache der Konflikte, je nach Paarung der Zufalls-Seeds: 355 306 ÷ 1 399 und 363 107 ÷ 1 178; eine Zeitaussage folgt daraus nicht), HiGHS 1 463 bis 2 278 Knoten (drei Zufalls-Seeds des Lösers). Bei n = 9 bis 12 liegen keine Wiederholungen mit anderen Zufalls-Seeds vor, außer bei n = 9 (HiGHS, `linearization_level = 2`). | `test_claims.py::test_n8_alle_drei_beweisen_mit_sehr_verschiedenem_aufwand` |
| Wer findet den Literaturwert (Variante A)? | Bis n = 10 jeder Lauf aller drei Einstellungen. n = 11: alle drei finden 64 (HiGHS nach 10,9 s, CP-SAT Standard nach 40,1 s, `linearization_level = 2` nach 54,6 s), keiner beweist. n = 12: HiGHS und CP-SAT Standard finden 76 (nach 15,3 s und 23,2 s), CP-SAT mit `linearization_level = 2` bleibt bei 75. Je Zelle ein Lauf. | `test_claims.py::test_a_literaturwert_gefunden_n11_von_allen_n12_nicht_von_lin2` |
| Variante B | HiGHS beweist b(9) = 48 in 9,7 s (3 458 Knoten) und b(10) = 60 in 11,9 s (3 059 Knoten); in A brauchte er 78,8 bis 110,4 s (24 880 bis 31 827 Knoten) und 304,5 s (86 054 Knoten). CP-SAT mit `linearization_level = 2` beweist beides (7,1 s und 30,3 s), CP-SAT Standard findet 48 und 60, beweist nichts (Schranke 81 und 100). b(9) = 48 bestätigt die Zeilen-DP; b(10) = 60 ist nur die Auskunft der beiden Löser. Je Zelle ein Lauf, Zeitgrenze 300 s. | `test_claims.py::test_b_beweise_und_schranken`, `::test_b_ist_fuer_highs_leichter_als_a` |
| Lokalsuche, 2 000 000 Schritte, λ = 2, 20 Zufalls-Seeds (100 bis 119), Variante A | Mittel ÷ Literaturwert (Läufe ohne Muster als 0): n = 9: 0,979 (Maximum 43, Literaturwert in 4 von 20 Läufen), n = 10: 0,981 (Maximum 54, 7 von 20), n = 11: 0,930 (Maximum 62 gegen 64, 0 von 20), n = 12: 0,942 (Maximum 75 gegen 76, 0 von 20). Kein Lauf ohne Muster. Mit 10 000 000 Schritten (6 Zufalls-Seeds, 100 bis 105): n = 10 Mittel 53,5 (3 von 6 Läufen am Literaturwert), n = 12 Mittel 73,83. Etwa 8 bis 10 s je Lauf mit 2·10^6 Schritten (reine Python-Fassung). | `test_claims.py::test_lokalsuche_2_mio_schritte_lambda_2`, `::test_lokalsuche_zehn_mio_schritte_sechs_seeds` |
| Lokalsuche, kurze Kette (200 000 Schritte, die Live-Einstellung) | Viele Läufe finden gar kein zulässiges Muster: ohne Muster in 1, 4, 11, 12 und 16 von 20 Läufen bei n = 8, 9, 10, 11 und 12 (λ = 2); bei λ = 1 und n = 12 in 20 von 20. „Wert 0“ ist ein Ergebnis der Kette, kein Fehler. | `test_claims.py::test_lokalsuche_kurze_kette_viele_laeufe_ohne_muster` |
| Wie wichtig ist λ? | Bei 2 000 000 Schritten und n = 10: Mittel 53,25 (λ = 1), 52,95 (λ = 2), 51,3 (λ = 3). Bei n = 12: 36,6 (λ = 1, die Hälfte der Läufe ohne Muster), 71,6 (λ = 2), 70,7 (λ = 3). Bei n = 10 und 12 ist λ = 2 von der besten Einstellung nicht zu unterscheiden (20 Zufalls-Seeds); λ = 1 ist bei n = 12 deutlich schlechter, λ = 3 bei n = 10. Über andere n ist nichts gemessen; die Abkühlung wurde nicht neu abgestimmt. | `test_claims.py::test_lokalsuche_lambda_vergleich` |
| Lokalsuche, Variante B, 2 000 000 Schritte, λ = 2 | n = 9: Mittel 47,65, Maximum 48 (b(9) = 48); n = 10: Mittel 56,05, Maximum 58, der Wert 60 wird in keinem der 20 Läufe erreicht. | `test_claims.py::test_lokalsuche_variante_b` |
| Greedy (Stückebibliothek) | n = 12: Mittel 39,65, Maximum 47 über 40 Läufe (Literaturwert 76): ein schwacher Vergleichswert, für diese Demo gebaut. | `test_claims.py::test_greedy_schwacher_vergleichswert` |
| Wie fest ist die Schranke der Relaxation? | LP-Wert der Big-M-Fassung (A und B gleich) ÷ Optimum: n = 8: 45,81 ÷ 36 = 1,27; n = 9: 1,33; n = 10: 1,29; n = 11: 1,31; n = 12: 1,30 (n = 11 und 12 gegen den Literaturwert). Schranke von HiGHS nach dem Wurzelknoten: n = 6: 22 (Optimum 18), n = 8: 39 (36), n = 9: 49 (43), n = 10: 61 (54). Eine andere Kodierung gibt andere Werte. | `test_claims.py::test_lp_big_m_verhaeltnisse`, `test_tables.py::test_lp_und_wurzel` |
| Klauseln ohne Hilfsvariable | 134 je Zelle (70 + 8 + 56); von 512 Belegungen von Zelle und Nachbarn erfüllen 284 alle Klauseln, null Abweichungen von der Regel. | `test_claims.py::test_klauselzahl_ist_134_und_wahrheitstafel_stimmt` |
| Dichte und Rand | Streifenmuster n × n, n gerade: Fixpunkt auf dem Torus, Dichte 1/2, als Brett mit totem Rand kein Stillleben (Spaltenenden sterben); bei ungeradem n ist das Streifenmuster kein Fixpunkt. a(n) ÷ n² liegt in der Literaturtabelle meistens über 1/2 (n = 8: 36 ÷ 64 = 0,56), bei n = 4 und 6 genau bei 1/2, bei n = 1 darunter. | `test_claims.py::test_streifenmuster_*`, `::test_dichte_der_literaturtabelle` |

**Gilt nur** für diese beiden Kodierungen desselben Modells, **einen Faden**, die gemessenen Einstellungen (Standard und `linearization_level = 2`), die genannten Zeitgrenzen und Zufalls-Seeds. **Nicht** für mehr Fäden (nicht gemessen), weitere Parameter, Symmetriebrechung, Spezialkodierungen (Chu und Stuckey), n > 12 oder andere Ränder. Aus den Messungen folgt keine feste Rangfolge der Löser: bei n = 8 braucht CP-SAT Standard sehr viele Konflikte, mit `linearization_level = 2` wenige, bei n = 11 und 12 beweist keine Einstellung etwas.

### Befunde und Korrekturen (gegenüber den Erwartungen des Plans)

Der Plan nannte Vormessungen (Pythons `random`, anderes CP-SAT-Modell ohne festgelegte Hilfsvariable). Neu gemessen mit SplitMix64 und dem Modell dieser Demo; was nicht übereinstimmt, steht hier:

* **CP-SAT findet den Literaturwert bei n = 11 und 12.** Der Plan erwartete: nur HiGHS findet ihn (CP-SAT bleibe bei 63 und 75). Gemessen: bei n = 11 finden ihn alle drei Einstellungen (64), bei n = 12 HiGHS und CP-SAT Standard (76), nur `linearization_level = 2` bleibt bei 75. Die Botschaft „nur HiGHS findet ihn bei n = 11 und 12“ gilt nicht. Je Zelle ein Lauf; ob die Reihenfolge der Einstellungen vom Zufalls-Seed des Lösers abhängt, ist nicht gemessen.
* **Die Lokalsuche trifft den Literaturwert öfter als erwartet:** 4 von 20 Läufen bei n = 9 (Plan: 1) und 7 von 20 bei n = 10 (Plan: 0), bei n = 11 und 12 0 von 20 wie erwartet. Die Mittel liegen bei 93 bis 98 % des Literaturwerts (Plan: 92 bis 97 %). Der Unterschied zur Vormessung wurde nicht untersucht (andere Zufallsquelle, andere Zufalls-Seeds).
* **Bei n = 12 und 2·10^6 Schritten gab es keinen Lauf ohne zulässiges Muster** (Plan: 1 von 20). Bei der kurzen Live-Kette (2·10^5 Schritte) sind Läufe ohne Muster dagegen häufig (siehe Tabelle), und sie hängen stark an λ.
* **Variante B:** auch CP-SAT mit `linearization_level = 2` beweist b(9) und b(10) (im Plan nicht gemessen); CP-SAT Standard findet bei n = 10 die 60 (Plan: 58) und beweist nichts.
* **Zeiten und Zähler weichen im Rahmen der Einzelmessung ab:** HiGHS bei n = 10 304,5 s (Plan 288 s), `linearization_level = 2` 198,1 s (182 s); Schranke `linearization_level = 2` bei n = 12: 86 (Plan: 85). CP-SAT-Konflikte bei n = 8: Standard 355 306 bis 363 107 (Plan: 335 006 bis 335 481), `linearization_level = 2` 1 178 bis 1 399 (Plan: 903 bis 1 696); der Unterschied liegt vermutlich an der festgelegten Hilfsvariable d bei lebenden Zellen im Modell dieser Demo (nicht einzeln geprüft).
* **Zeilen-DP n = 9:** 6,3 s lokal (Plan: rund 8 s); Greedy n = 12: Mittel 39,65, Maximum 47 (Plan: 38,7 und 48).
* **Der Plan erwähnte eine „Gegenlage“** aus der Abstimmung der Vormessung (Streuung der Mittel zwischen 26,0 und 32,7 bei n = 8): nicht neu gemessen und in der App nicht verwendet; die Streuung steht stattdessen als Verteilung über 20 Zufalls-Seeds in der App.

## Ehrliche Grenzen

* **Einzelmessungen:** Löserläufe ab n = 10 liegen je Zelle nur einmal vor, n = 9 mit drei Zufalls-Seeds (HiGHS, `linearization_level = 2`) bzw. einem (CP-SAT Standard). Sekunden von einem geteilten Rechner; ein Vergleich zwischen Lösern in Sekunden ist keine Aussage über ihre Güte.
* **Plattform:** Konflikte, Knoten und Sekunden hängen an Plattform, Version und Last; sie wurden **nicht** auf Linux gemessen, und die Tests verlangen sie nie. Die Lokalsuche ist bitgleich wiederholbar (SplitMix64); zwei Ketten werden in den Tests neu gerechnet.
* **Literaturwerte** (OEIS A055397 bis n = 12 sowie n = 20 und 30; Elkies: Dichte höchstens 1/2 in der Ebene) sind nur als Kurzfassung gelesen und vor Veröffentlichung am Original zu prüfen. Nur n bis 12 sowie 20 und 30 stehen in der Demo.
* **Zeilen-DP:** exakt, aber der Aufwand wächst etwa mit 8^n; live bis n = 8, n = 9 eingefroren, darüber nicht gerechnet. Für n ≥ 10 kommt die Wahrheit nur von der Löserauskunft und der Literatur; b(10) = 60 hat keine zweite Quelle als die beiden Löser.
* **Modell, keine Aussage über Wirkliches:** Das Gitter ist ein Modell mit erfundenen Mustern; keine Beratung.

## Verifikation

* **Kern:** Life-Schritt auf zwei Wegen und gegen einen Mengen-Schritt in der Ebene (Handbeispiele: Block, Tub, Boat, Beehive, Ship, Loaf, Pond; Blinker und Gleiter als Gegenbeispiele); Randfälle n = 1, 2, 3; Ring 4 × 4 und das 6 × 6-Muster der Variante B (nur dort ein Stillleben); Prüfer gegen Mengen-Schritt auf 300 Zufallsfeldern je Variante (`tests/test_core.py`).
* **Orakel gegen die Definition** (`tests/test_oracle_still_life.py`): Höchstzahl und Zahl der Optima der Zeilen-DP gegen die Aufzählung **aller** Bretter bis n = 4 (Stabilität per `scipy.ndimage.convolve`, nicht der Schritt der App), gegen HiGHS und CP-SAT bis n = 7, gegen die CP-SAT-Aufzählung der optimalen Muster bis n = 6 und gegen die OEIS-Folge A055397 (Stufe K) bis n = 8.
* **Lokalsuche** (`tests/test_sa.py`): die schnelle Fassung gegen eine langsame Referenz mit den Einheiten aus `stl_core` und voller Neubewertung; Akzeptanzregel, Abkühlung, Energie von Hand.
* **Verdikte** (`tests/test_verdicts.py`): jede Regel eine reine Funktion, jeder Zweig mit Mini-Eingaben; Zahlenformat, Zähleinheiten.
* **Aussagen** (`tests/test_claims.py`, `tests/test_tables.py`): jede Zahl dieser README, die nicht in der Live-Rechnung entsteht, steht in der eingefrorenen Tabelle, und die Tabelle ist innerlich widerspruchsfrei (Muster besteht den Prüfer, Wert ≤ Schranke, bewiesen heißt Wert gleich Schranke, Zeilen-DP und Literatur stimmen überein). Plattformabhängiges (Konflikte, Knoten, Sekunden) wird nie verlangt.
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler an beiden Rändern), Szenarien mit Verdikt-Texten, Presets, Layout (Schnellstart oben, fester Kopf, jede Regleränderung hebt die Markierung auf), Footer, Laufzeit-Importe.
* **Zufallsgenerator:** `stl_rng.py` ist die unveränderte Kopie der Vorlage (Kopier-Test, im Projektordner).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Einleitung, sechs Experimente mit Verdikt, 🚧 Annahmen, 📐 Formulierung |
| `modul_frisch.py` | lädt nach einem Update der Streamlit Cloud geänderte Hilfsmodule neu |
| `referenz.json` | eingefrorene Messungen (Löser, LP, Zeilen-DP n = 9, Lokalsuche, Greedy) |
| `requirements.txt` | Laufzeit-Bibliotheken (Streamlit, numpy, Plotly) |
| `requirements-dev.txt` | Laufzeit plus pytest, OR-Tools, highspy, SciPy (feste Versionen, nur für Tests und Erzeugerskript) |
| `stl_constants.py` | Grenzen, feste Annahmen, Literaturwerte, Beispielmuster, Presets, Farben |
| `stl_core.py` | Kern: Life-Schritt (zwei Wege, Torus), Prüfer, Zeilen-DP, Klauseln, Energie der Lokalsuche |
| `stl_sa.py` | Lokalsuche (Simulated Annealing, schnelle Fassung) |
| `stl_rng.py` | SplitMix64 (Kopie der Vorlage) |
| `stl_evaluation.py` | Kennzahlen, Verdikte als reine Funktionen, Texte aus den eingefrorenen Zahlen |
| `stl_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `stl_layout.py` | Fester Kopf (Stylesheet) |
| `stl_presets.py` | Permalink, Presets in der Seitenleiste, Zufalls-Seed-Button |
| `tools/stl_models.py` | Löser-Modelle (CP-SAT, HiGHS, LP, Greedy), nur Test-venv |
| `tools/stl_make_tables.py` | Erzeugerskript der Tabelle (`messen`, `bauen`, `--check`) |
| `tools/rohdaten/` | Rohmessungen (Zeilen-DP, Löserläufe, Lokalsuche als JSON) |
| `tests/` | Tests wie unter „Verifikation“ |

## Bewusst nicht umgesetzt

* **Löser live in der App:** unter 10 s je Klick nicht zu halten; deshalb eingefroren.
* **Mehr Fäden, weitere CP-SAT-Parameter, Symmetriebrechung, Spezialkodierungen** (Chu und Stuckey): nicht gemessen; die Aussagen über die Löser gelten nur für die gemessenen Einstellungen.
* **Bretter über n = 12 und Randvarianten jenseits von A und B** (Torus, offener Rand): nicht gemessen.
* **Neu abgestimmte Lokalsuche:** die Abkühlung wurde nicht neu abgestimmt.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy. Die eingefrorenen Messungen entstanden mit OR-Tools, highspy und SciPy (Versionen in `requirements-dev.txt`). Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde automatisiert (Tests) und in Stichproben.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
