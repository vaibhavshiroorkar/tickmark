from tickmark.search.glossary import expand_query


def test_net_profit_adds_report_wording():
    q = expand_query("What was the consolidated net profit?")
    assert q.startswith("What was the consolidated net profit?")
    assert "profit attributable to owners" in q
    assert "profit for the year" in q


def test_borrowings_adds_debt_free():
    assert "debt-free" in expand_query("total borrowings at year end")


def test_match_is_whole_word_and_case_insensitive():
    assert "earnings per share" in expand_query("Basic EPS?")
    assert expand_query("depsite the weather") == "depsite the weather"


def test_unrelated_query_is_unchanged():
    assert expand_query("employee attrition rate") == "employee attrition rate"
