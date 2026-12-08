"""Zufallsgenerator stl_rng (Kopie der Vorlage): bekannte Ausgabe, Bereiche, Wiederholbarkeit. Die Lokalsuche hängt an diesem Strom."""

import math
from pathlib import Path

import pytest

from stl_rng import SplitMix64, exact_log


VORLAGE = Path(__file__).resolve().parents[2] / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_stl_rng_ist_die_unveraenderte_kopie_der_vorlage():
    if not VORLAGE.exists():                                              # in der CI liegt das Website-Repo nicht daneben
        pytest.skip("Vorlage nicht vorhanden (nur im Projektordner prüfbar)")
    kopf = "\n".join(Path(VORLAGE).read_text(encoding="utf-8").splitlines())
    assert (Path(__file__).resolve().parent.parent / "stl_rng.py").read_text(encoding="utf-8").splitlines() == kopf.splitlines()


def test_splitmix64_bekannte_ausgabe_zu_seed_0():
    r = SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]   # veröffentlichte Prüffolge von SplitMix64 mit Zustand 0


def test_gleicher_zufalls_seed_gleiche_folge_anderer_andere():
    a, b, c = SplitMix64(7), SplitMix64(7), SplitMix64(8)
    fa, fb, fc = [a.random() for _ in range(50)], [b.random() for _ in range(50)], [c.random() for _ in range(50)]
    assert fa == fb and fa != fc
    assert all(0.0 <= x < 1.0 for x in fa)


def test_below_trifft_alle_werte_und_bleibt_im_bereich():
    r = SplitMix64(3)
    werte = [r.below(7) for _ in range(2000)]
    assert min(werte) == 0 and max(werte) == 6 and set(werte) == set(range(7))


def test_exact_log_nahe_math_log():
    for x in (0.5, 1.0, 2.0, 10.0, 1e-9):
        assert abs(exact_log(x) - math.log(x)) < 1e-12
