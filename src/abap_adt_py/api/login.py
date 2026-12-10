from ..exceptions import AuthenticationError, error_from_response
from ..http_request import HttpRequestParameters, request


def login(http_request_parameters: HttpRequestParameters) -> str:
    """Start a session and return its CSRF token."""

    # always ask for a new token, the current one may belong to an expired session
    http_request_parameters = {
        **http_request_parameters,
        "csrf_token": "fetch",
        "refresh_csrf_token": None,
    }
    def fetch():
        return request(
            http_request_parameters=http_request_parameters,
            uri="/sap/bc/adt/compatibility/graph",
            method="GET",
            body="",
            params={},
        )

    response = fetch()

    # The session still sends the cookies of the expired session, among them the logon ticket (MYSAPSSO2, valid for
    # some hours). SAP checks an expired ticket before the basic credentials and refuses with 401 although user and
    # password are right; without the cookies the same request logs in. Retried only when cookies were sent, so a wrong
    # password still counts as one failed logon.
    cookies = getattr(http_request_parameters.get("session"), "cookies", None)
    if response.status_code == 401 and cookies:
        cookies.clear()
        response = fetch()

    if response.status_code == 200:
        csrf_token = response.headers.get("x-csrf-token")
        if csrf_token is None:
            raise AuthenticationError(
                "Login failed: CSRF token not found in response headers.",
                status_code=response.status_code,
                response_text=response.text,
            )
        return csrf_token
    else:
        raise error_from_response(response, "Login failed", AuthenticationError)
