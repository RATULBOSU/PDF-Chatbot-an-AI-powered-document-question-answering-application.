from pydantic import ValidationError
from app.schemas import AskRequest

def test_valid_question_schema():
    payload = AskRequest(question="What does the book say about ridge regression?")
    assert payload.question.startswith("What")

def test_empty_question_schema_rejected():
    try:
        AskRequest(question="")
        assert False, "empty question should be rejected"
    except ValidationError:
        assert True

def test_missing_question_schema_rejected():
    try:
        AskRequest()
        assert False, "missing question should be rejected"
    except ValidationError:
        assert True
