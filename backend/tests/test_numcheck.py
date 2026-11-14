from tickmark.answer.numcheck import find_numbers, normalize_number, unverified_numbers


def test_normalize_indian_grouping():
    assert normalize_number("1,53,670") == "153670"


def test_normalize_parentheses_mean_negative():
    assert normalize_number("(1,234.5)") == "-1234.5"


def test_normalize_drops_trailing_decimal_zeros():
    assert normalize_number("22.00") == normalize_number("22") == "22"
    assert normalize_number("64.50") == "64.5"


def test_find_numbers_ignores_trailing_punctuation():
    assert find_numbers("Revenue was 1,62,990, up 6.1% in 2025.") == ["1,62,990", "6.1", "2025"]


PAGES = {
    1: "Revenue from operations 1,62,990 1,53,670 6.1",
    3: "Profit attributable to owners 26,713 26,233",
}


def test_figure_on_a_cited_page_passes():
    assert unverified_numbers("Net profit was ₹26,713 crore.", PAGES, [3]) == []


def test_figure_only_on_an_uncited_page_is_flagged():
    assert unverified_numbers("Net profit was 26,713 crore.", PAGES, [1]) == ["26,713"]


def test_computed_figure_is_flagged():
    # 1.8% is (26,713 - 26,233) / 26,233, worked out by the model, not printed.
    assert unverified_numbers("Profit rose 1.8% to 26,713.", PAGES, [3]) == ["1.8"]


def test_years_and_cited_page_numbers_are_not_figures():
    assert unverified_numbers("In fiscal 2025 (see page 3), profit was 26,713.", PAGES, [3]) == []


def test_sign_is_ignored_for_matching():
    # Reports print a fall as (35.5); answers say "fell 35.5%".
    pages = {2: "Other income 4,782 7,417 (35.5)"}
    assert unverified_numbers("Other income fell 35.5%.", pages, [2]) == []
