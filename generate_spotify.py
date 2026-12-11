import argparse
import base64
import os
import re
import sys
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request
from xml.etree import ElementTree

from spotify_api import exchange_token, open_request, player


ICON_PATH = Path(__file__).resolve().parent / "assets" / "spotify-icon.svg"
TRACK_URL = re.compile(r"https://open\.spotify\.com/track/[A-Za-z0-9]+")
COVER_LIMIT = 2_000_000


def link_for(track):
    if not track or track.get("is_local") or track.get("type") != "track":
        return None
    link = track.get("external_urls", {}).get("spotify", "")
    return link if TRACK_URL.fullmatch(link) else None


def select_track(access_token):
    current = player("currently-playing", access_token)
    if current is not None and current["is_playing"]:
        track = current.get("item")
        if link_for(track):
            return track, "En reproducción"
    recent = player("recently-played?limit=10", access_token)
    for entry in recent["items"]:
        track = entry["track"]
        if link_for(track):
            return track, "Última canción"
    return None, "Sin canciones disponibles"


def cover_data(track):
    images = track["album"]["images"]
    if not images:
        return None
    # Prefer a Spotify-provided size close to the displayed size.
    image = min(images, key=lambda item: abs((item.get("width") or 0) - 300))
    url = urlsplit(image["url"])
    if url.scheme != "https" or url.netloc not in {"i.scdn.co", "image-cdn-ak.spotifycdn.com"}:
        raise ValueError
    with open_request(Request(url.geturl())) as response:
        mime = response.headers.get_content_type()
        contents = response.read(COVER_LIMIT + 1)
    if mime not in {"image/jpeg", "image/png", "image/webp"} or not 0 < len(contents) <= COVER_LIMIT:
        raise ValueError
    return f"data:{mime};base64,{base64.b64encode(contents).decode()}"


def svg_text(x, y, value, size, color="#E9D5FF", weight=400):
    text = escape(" ".join(value.split()))
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{text}</text>'


def render(track, status, artwork=None):
    icon = ElementTree.parse(ICON_PATH).getroot()
    path = icon.find("{http://www.w3.org/2000/svg}path").attrib["d"]
    view_box = icon.attrib["viewBox"]
    brand = (
        f'<svg x="26" y="18" width="24" height="24" viewBox="{view_box}">'
        f'<path d="{path}" fill="#1ED760"/></svg>'
        + svg_text(58, 35, "Spotify", 16, weight=700)
    )
    title = track["name"] if track else "Actividad musical"
    artist = ", ".join(artist["name"] for artist in track["artists"]) if track else ""
    cover = (
        f'<image x="26" y="57" width="108" height="108" '
        f'xlink:href="{artwork}" preserveAspectRatio="xMidYMid meet"/>'
        if artwork else ""
    )
    link = link_for(track)
    details = (
        svg_text(0, 19, status, 14, "#C4B5FD", 700)
        + svg_text(0, 51, title, 24, weight=700)
        + svg_text(0, 78, artist, 16)
    )
    content = (
        brand + cover
        + f'<svg x="{155 if artwork else 26}" y="60" width="{439 if artwork else 568}" '
        f'height="100" overflow="hidden">{details}</svg>'
    )
    if link:
        content = f'<a href="{link}" xlink:href="{link}">{content}</a>'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="620" height="188" viewBox="0 0 620 188" role="img" '
        'aria-labelledby="title description">\n'
        '<title id="title">Actividad de Spotify de Kayu69</title>\n'
        f'<desc id="description">{escape(f"{status}. {title}. {artist}")}</desc>\n'
        '<rect x="1" y="1" width="618" height="186" rx="18" fill="#100C19" '
        'stroke="#8B5CF6" stroke-width="2"/>\n'
        f'<g font-family="system-ui, Segoe UI, sans-serif">{content}</g>\n</svg>\n'
    )


def write_svg(output, svg):
    ElementTree.fromstring(svg)
    with NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        path = Path(temporary.name)
    try:
        path.write_bytes(svg.encode("utf-8"))
        path.replace(output)
    finally:
        path.unlink(missing_ok=True)


def render_page(link):
    action = f'<p><a href="{link}">Abrir canción en Spotify</a></p>' if link else ""
    return (
        '<!doctype html>\n<html lang="es"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Actividad de Spotify de Kayu69</title>'
        '<style>body{margin:24px;background:#100c19;color:#e9d5ff;text-align:center;'
        'font:16px system-ui}img{max-width:100%;height:auto}a{color:#e9d5ff}</style>'
        '<main><img src="spotify.svg" width="620" height="188" alt="Actividad musical">'
        f'{action}</main></html>\n'
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--page", type=Path, required=True)
    args = parser.parse_args()
    try:
        tokens = exchange_token(
            os.environ["SPOTIFY_CLIENT_ID"], os.environ["SPOTIFY_CLIENT_SECRET"],
            grant_type="refresh_token", refresh_token=os.environ["SPOTIFY_REFRESH_TOKEN"],
        )
        track, status = select_track(tokens["access_token"])
        svg = render(track, status, cover_data(track) if track else None)
        link = link_for(track)
        write_svg(args.output, svg)
        args.page.write_text(render_page(link), encoding="utf-8")
    except HTTPError as error:
        error.close()
        print(f"Actualización de Spotify fallida (HTTP {error.code}).", file=sys.stderr)
        return 1
    except (OSError, KeyError, TypeError, ValueError, AttributeError, ElementTree.ParseError):
        print("Actualización de Spotify fallida. Revisa los secretos y la respuesta del servicio.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
