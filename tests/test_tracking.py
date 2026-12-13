"""UPU S10 takip numarası birim testleri (tracking.py)."""

import pytest

from app.tracking import (
    build_tracking_no,
    compute_check_digit,
    generate_tracking_no,
    is_valid_tracking_no,
)


def test_check_digit_standart_ornek():
    # UPU S10 dokümanındaki örnek: 47312482 -> kontrol hanesi 9
    assert compute_check_digit("47312482") == 9


def test_check_digit_10_ise_0_olur():
    assert compute_check_digit("00000008") == 0


def test_check_digit_11_ise_5_olur():
    assert compute_check_digit("00000000") == 5


def test_takip_numarasi_formati():
    assert build_tracking_no("47312482") == "KG473124829TR"


@pytest.mark.parametrize("serial", ["1234567", "123456789", "1234567A", ""])
def test_hatali_seri_numarasi_reddedilir(serial):
    with pytest.raises(ValueError):
        compute_check_digit(serial)


def test_uretilen_numaralar_her_zaman_gecerli():
    for _ in range(200):
        tracking_no = generate_tracking_no()
        assert len(tracking_no) == 13
        assert is_valid_tracking_no(tracking_no)


@pytest.mark.parametrize(
    "tracking_no",
    [
        "KG473124828TR",  # kontrol hanesi yanlış
        "KG47312482TR",  # eksik hane
        "KG4731248299TR",  # fazla hane
        "1G473124829TR",  # hizmet kodu harf değil
        "KG473124829T1",  # ülke kodu harf değil
        "",
    ],
)
def test_gecersiz_numaralar(tracking_no):
    assert not is_valid_tracking_no(tracking_no)
