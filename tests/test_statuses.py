"""Durum geçiş kuralları birim testleri (statuses.py)."""

import pytest

from app.statuses import (
    ALLOWED_TRANSITIONS,
    DAGITIMA_CIKTI,
    IADE_EDILDI,
    KABUL_EDILDI,
    TESLIM_EDILDI,
    TESLIM_EDILEMEDI,
    TRANSFER_MERKEZINDE,
    can_transition,
)


@pytest.mark.parametrize(
    "current, new",
    [
        (KABUL_EDILDI, TRANSFER_MERKEZINDE),
        (TRANSFER_MERKEZINDE, TRANSFER_MERKEZINDE),
        (TRANSFER_MERKEZINDE, DAGITIMA_CIKTI),
        (DAGITIMA_CIKTI, TESLIM_EDILDI),
        (DAGITIMA_CIKTI, TESLIM_EDILEMEDI),
        (TESLIM_EDILEMEDI, DAGITIMA_CIKTI),
        (TESLIM_EDILEMEDI, IADE_EDILDI),
    ],
)
def test_izin_verilen_gecisler(current, new):
    assert can_transition(current, new)


@pytest.mark.parametrize(
    "current, new",
    [
        (KABUL_EDILDI, TESLIM_EDILDI),  # aşama atlanamaz
        (KABUL_EDILDI, DAGITIMA_CIKTI),
        (TRANSFER_MERKEZINDE, KABUL_EDILDI),  # geri dönülemez
        (DAGITIMA_CIKTI, IADE_EDILDI),
    ],
)
def test_izin_verilmeyen_gecisler(current, new):
    assert not can_transition(current, new)


@pytest.mark.parametrize("final_status", [TESLIM_EDILDI, IADE_EDILDI])
def test_son_durumlardan_cikis_yok(final_status):
    assert ALLOWED_TRANSITIONS[final_status] == set()
    for status in ALLOWED_TRANSITIONS:
        assert not can_transition(final_status, status)
