
from app.agents.research_retrieval import is_usable_result


def test_accepts_clean_search_result():

    assert is_usable_result(
        "Customer Complaint Management Guide",
        "Businesses should resolve customer complaints promptly."
    ) is True


def test_rejects_contaminated_search_result():

    assert is_usable_result(
        "Customer Complaint StrategyJSTORScribd",
        "Learn complaint management. See full list on example.com."
    ) is False


def test_rejects_empty_title():

    assert is_usable_result(
        "",
        "Businesses should resolve customer complaints."
    ) is False


def test_rejects_empty_snippet():

    assert is_usable_result(
        "Customer Complaint Management",
        ""
    ) is False


def test_rejects_excessively_long_snippet():

    assert is_usable_result(
        "Customer Complaint Management",
        "A" * 500
    ) is False


def test_rejects_excessively_long_title():

    assert is_usable_result(
        "Customer Complaint Management " * 5,
        "A useful complaint management guide."
    ) is False

