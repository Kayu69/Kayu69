import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from xml.etree import ElementTree

import generate_spotify as spotify
import spotify_api


TRACK = {
    "type": "track",
    "name": 'Canción <Demo> & "dos"',
    "artists": [{"name": "Artista & otro"}],
    "external_urls": {"spotify": "https://open.spotify.com/track/demo123"},
    "album": {"images": [{"url": "https://i.scdn.co/image/example", "width": 300}]},
}
NS = {"svg": "http://www.w3.org/2000/svg"}
HREF = "{http://www.w3.org/1999/xlink}href"


class SpotifyTest(unittest.TestCase):
    def test_oauth_code_exchange_uses_post_and_basic_auth(self):
        with patch.object(spotify_api, "request_json", return_value={"refresh_token": "fake"}) as request:
            spotify_api.exchange_token(
                "fake-id", "fake-secret", grant_type="authorization_code",
                code="fake-code", redirect_uri=spotify_api.REDIRECT_URI,
            )
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, spotify_api.TOKEN_URL)
        self.assertEqual(sent.get_method(), "POST")
        self.assertTrue(sent.get_header("Authorization").startswith("Basic "))
        self.assertIn(b"code=fake-code", sent.data)
        self.assertNotIn(b"fake-secret", sent.data)

    def test_active_track(self):
        with patch.object(spotify, "player", return_value={"is_playing": True, "item": TRACK}) as player:
            self.assertEqual(spotify.select_track("simulated"), (TRACK, "En reproducción"))
            player.assert_called_once_with("currently-playing", "simulated")

    def test_recent_track_when_inactive_or_unsupported(self):
        for current in (None, {"is_playing": False, "item": TRACK}, {"is_playing": True, "item": None}):
            with self.subTest(current=current):
                recent = {"items": [{"track": {"type": "track", "is_local": True}}, {"track": TRACK}]}
                with patch.object(spotify, "player", side_effect=[current, recent]):
                    self.assertEqual(spotify.select_track("simulated"), (TRACK, "Última canción"))

    def test_empty_history(self):
        with patch.object(spotify, "player", side_effect=[None, {"items": []}]):
            self.assertEqual(spotify.select_track("simulated"), (None, "Sin canciones disponibles"))

    def test_cover_and_svg(self):
        response = io.BytesIO(b"simulated-image")
        response.headers = Mock()
        response.headers.get_content_type.return_value = "image/png"
        with patch.object(spotify, "open_request", return_value=response) as request:
            artwork = spotify.cover_data(TRACK)
        self.assertFalse(request.call_args.args[0].has_header("Authorization"))
        root = ElementTree.fromstring(spotify.render(TRACK, "Última canción", artwork))
        self.assertEqual(root.find(".//svg:a", NS).attrib[HREF], TRACK["external_urls"]["spotify"])
        self.assertEqual(root.find(".//svg:image", NS).attrib[HREF], artwork)
        self.assertIn(TRACK["name"], list(root.itertext()))
        self.assertIn(f'href="{TRACK["external_urls"]["spotify"]}"', spotify.render_page(spotify.link_for(TRACK)))

    def test_api_error_preserves_previous_files(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "spotify.svg"
            page = Path(folder) / "index.html"
            output.write_bytes(b"previous SVG")
            page.write_bytes(b"previous page")
            env = dict.fromkeys(("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "SPOTIFY_REFRESH_TOKEN"), "simulated")
            with (
                patch.dict(os.environ, env),
                patch("sys.argv", ["generate_spotify.py", str(output), "--page", str(page)]),
                patch.object(spotify, "exchange_token", return_value={"access_token": "simulated"}),
                patch.object(spotify, "player", side_effect=HTTPError("", 429, "", {}, None)),
                patch("sys.stderr", new_callable=io.StringIO) as log,
            ):
                self.assertEqual(spotify.main(), 1)
                self.assertIn("HTTP 429", log.getvalue())
                self.assertNotIn("simulated", log.getvalue())
            self.assertEqual(output.read_bytes(), b"previous SVG")
            self.assertEqual(page.read_bytes(), b"previous page")
