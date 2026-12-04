"""Keep expected failures actionable and free of private provider details."""


class Problem(Exception):
    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.status = status
        self.error = {"code": code, "message_key": code, "message": message}


class LLMOutputError(Problem):
    def __init__(self):
        super().__init__("provider_output", "The tutor could not read that response. Please retry.", 503)


RECOVERABLE_PROVIDER_ERRORS = {"provider_busy", "provider_quota", "provider_timeout", "provider_output"}
