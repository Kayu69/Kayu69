import base64
import json
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


ACCOUNTS = "https://accounts.spotify.com"
TOKEN_URL = f"{ACCOUNTS}/api/token"
REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPES = "user-read-currently-playing user-read-recently-played"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_request(request):
    return build_opener(NoRedirect()).open(request, timeout=20)


def request_json(request):
    with open_request(request) as response:
        if response.status == 204:
            return None
        return json.load(response)


def exchange_token(client_id, client_secret, **form):
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    request = Request(
        TOKEN_URL,
        data=urlencode(form).encode(),
        headers={
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    return request_json(request)


def player(endpoint, access_token):
    return request_json(Request(
        f"https://api.spotify.com/v1/me/player/{endpoint}",
        headers={"Authorization": f"Bearer {access_token}"},
    ))
