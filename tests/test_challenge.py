from app.answer import deterministic_challenge_answer, safe_calculate

def test_four_official_challenge_examples():
    cases = [
        ("Which algorithms are slow to scale to big data?", "Table A.1.1", 47),
        ("Loan tree: income above 40k, debt ratio 0.5. Approve?", "Figure 7.1.1", 33),
        ("House-price model: 70 m2, 5 years old. Price?", "", 16),
        ("Does ridge regression set weights to exactly zero?", "Table 3.5.1", 18),
    ]
    for q, label, page in cases:
        result = deterministic_challenge_answer(q)
        assert result is not None
        assert result["sources"][0]["page"] == page
        assert result["sources"][0]["label"] == label
    assert "$179,500" in deterministic_challenge_answer(cases[2][0])["answer"]
    assert "Reject" in deterministic_challenge_answer(cases[1][0])["answer"]

def test_safe_arithmetic_only():
    assert safe_calculate("40 + 2.1 * 70 - 1.5 * 5") == 179.5
    assert safe_calculate("__import__('os').system('echo bad')") is None
    assert safe_calculate("1 / 0") is None
