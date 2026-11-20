class EvaluationError(Exception):
    """Base exception for evaluation infrastructure errors."""
    pass


class MissingFixtureError(EvaluationError):
    """No fixture matches the requested tool arguments."""
    pass