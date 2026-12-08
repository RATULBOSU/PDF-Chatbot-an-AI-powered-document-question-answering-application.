# Test report — execution required on your machine

**Status: the 20-question content evaluation has not been run. No accuracy score is claimed.**
The 20 required questions and expected answers are stored in `tests/evaluation_questions.json`, grouped as 4 text, 4 table, 4 figure, 4 calculation and 4 out-of-book/false-premise questions.

## Offline unit checks
Run `pytest -q`. These verify arithmetic safety and the four exact challenge examples with their source metadata. They do not evaluate embedding retrieval or arbitrary LLM responses.

## Content evaluation
Start the API and submit all 20 questions from the JSON file. Record actual answer, actual sources, pass/fail, and notes. Compute accuracy from observed results only.

## Three observed mistakes
This section must be completed after running the evaluation. Record three actual failures and their causes. Do not invent mistakes or claim tests passed without running them.
