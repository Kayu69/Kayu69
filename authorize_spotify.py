import getpass
import os
import secrets
import shutil
import subprocess
import sys
import time
import warnings
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit

from spotify_api import ACCOUNTS, REDIRECT_URI, SCOPES, exchange_token


REPOSITORY = "Kayu69/Kayu69"


def receive_code(client_id):
    state = secrets.token_urlsafe(32)
    result = {}
    redirect = urlsplit(REDIRECT_URI)

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self):
            target = urlsplit(self.path)
            values = parse_qs(target.query)
            if target.path != redirect.path:
                self.send_error(404)
                return
            supplied = values.get("state", [""])[0]
            if not secrets.compare_digest(state.encode(), supplied.encode()):
                self.send_error(400)
                return
            result["code"] = values.get("code", [""])[0]
            message = "Respuesta recibida. Cierra esta pestaña y vuelve a la terminal."
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(message.encode())

        def log_message(self, *_):
            pass

    query = urlencode(dict(
        client_id=client_id, response_type="code", redirect_uri=REDIRECT_URI,
        state=state, scope=SCOPES,
    ))
    with HTTPServer((redirect.hostname, redirect.port), Callback) as server:
        server.timeout = 1
        if not webbrowser.open(f"{ACCOUNTS}/authorize?{query}"):
            raise RuntimeError
        deadline = time.monotonic() + 180
        while "code" not in result and time.monotonic() < deadline:
            server.handle_request()
    return result.get("code")


def main():
    gh = shutil.which("gh")
    if not gh or not sys.stdin.isatty():
        print("Usa una terminal interactiva con GitHub CLI instalado.", file=sys.stderr)
        return 1
    environment = os.environ.copy()
    environment.pop("GH_DEBUG", None)
    environment["GH_HOST"] = "github.com"
    gh_options = dict(env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if subprocess.run([gh, "auth", "status", "--hostname", "github.com"], **gh_options).returncode:
        print("Inicia sesión primero con gh auth login --hostname github.com.", file=sys.stderr)
        return 1
    print("La tarjeta hará públicos la canción, el artista, la portada y el estado de reproducción.")
    if input(f"Para autorizar y guardar los secretos en {REPOSITORY}, escribe SI: ").strip() != "SI":
        return 1
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            client_id = getpass.getpass("Client ID: ").strip()
            client_secret = getpass.getpass("Client Secret: ").strip()
        if not client_id or not client_secret:
            raise ValueError
        code = receive_code(client_id)
        if not code:
            print("No se concedió la autorización o venció el tiempo de espera.", file=sys.stderr)
            return 1
        tokens = exchange_token(
            client_id, client_secret, grant_type="authorization_code",
            redirect_uri=REDIRECT_URI, code=code,
        )
        refresh = tokens["refresh_token"]
        if not refresh or set(tokens["scope"].split()) != set(SCOPES.split()):
            raise ValueError
        for name, value in (
            ("SPOTIFY_CLIENT_ID", client_id),
            ("SPOTIFY_CLIENT_SECRET", client_secret),
            ("SPOTIFY_REFRESH_TOKEN", refresh),
        ):
            subprocess.run(
                [gh, "secret", "set", name, "--repo", REPOSITORY],
                input=value.encode(), check=True, **gh_options,
            )
    except subprocess.CalledProcessError:
        print("GitHub rechazó un secreto. Comprueba tus permisos y repite la autorización.", file=sys.stderr)
        return 1
    except HTTPError as error:
        error.close()
        print(f"Spotify rechazó el intercambio OAuth (HTTP {error.code}).", file=sys.stderr)
        return 1
    except (OSError, KeyboardInterrupt, EOFError, RuntimeError, ValueError, KeyError, TypeError, getpass.GetPassWarning):
        print("No se pudo completar la autorización local.", file=sys.stderr)
        return 1
    print("Autorización completada. Los tres secretos se guardaron en GitHub Actions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
