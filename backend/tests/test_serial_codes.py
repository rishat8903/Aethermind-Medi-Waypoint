import pytest

from apps.scheduling.codes import (
    find_code_in_text,
    new_booking_code,
    normalise_phone,
    spoken_digits,
    valid_booking_code,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("01716151567", "01716151567"),
        ("+8801716151567", "01716151567"),
        ("8801716151567", "01716151567"),
        ("০১৭১৬১৫১৫৬৭", "01716151567"),
        ("017-1615-1567", "01716151567"),
        ("০১৭১৬ ১৫১ ৫৬৭", "01716151567"),
        ("০১৫ তারপর ১৫ আর ৬৭ তারপর হচ্ছে ডাবল ফাইভ আর লাস্টে ৭১", "01515675571"),
    ],
)
def test_normalise_phone_variants(raw, expected):
    assert normalise_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "0171615156", "01216151567", "hello"])
def test_normalise_phone_rejects(raw):
    assert normalise_phone(raw) is None


def test_codes_are_valid_and_6_digits():
    for _ in range(500):
        code = new_booking_code()
        assert len(code) == 6
        assert code.isdigit()
        assert valid_booking_code(code)


def test_one_wrong_digit_fails_check():
    code = new_booking_code()
    for i in range(6):
        wrong = str((int(code[i]) + 1) % 10)
        mutated = code[:i] + wrong + code[i + 1 :]
        assert not valid_booking_code(mutated)


def test_find_code_in_bangla_speech():
    code = new_booking_code()
    bn_code = code.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    assert find_code_in_text(f"আমার কোড {bn_code[:3]} {bn_code[3:]}") == code


def test_find_code_ignores_phone_numbers():
    assert find_code_in_text("আমার নম্বর 01716151567") is None


def test_spoken_digits():
    assert spoken_digits("01716151567", "bn") == "০ ১ ৭ ১ ৬, ১ ৫ ১, ৫ ৬ ৭"
    assert spoken_digits("01716151567", "en") == "zero one seven one six, one five one, five six seven"
