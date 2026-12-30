import pytest

from arm_universities.translations import check_translation, source_language, translated


@pytest.mark.parametrize("source, answer, lang", [
    ("Աշտարակ", "What is the meaning of life?", "en"), ("Եկամուտներ", "Եկամուտներ", "ru"), ("Եկամուտներ", "Income", "ru"),
    ("Եկամուտներ", "Translate the following text: Income", "en"), ("2023 թ.", "2024", "en"), ("Հարկ", "", "en"),
    ("Հարկ", "Tax " * 40, "en")])
def test_bad_answers_are_rejected(source, answer, lang):
    with pytest.raises(ValueError):
        check_translation(source, answer, lang)


def test_good_answer_loses_the_added_full_stop():
    assert check_translation("Եկամուտներ 2023", "Доходы 2023.", "ru") == "Доходы 2023"


def test_missing_translation_is_visible():
    assert translated({}, "Հարկ", "hy") == "Հարկ"
    assert translated({}, "Հարկ", "en") is None
    assert translated({}, "01.2", "en") == "01.2"
    assert source_language("Հարկ") == "hy"
