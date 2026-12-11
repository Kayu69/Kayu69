import json
import sys
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError, fromstring


USERNAME = "Kayu69"
OUTPUT = Path(__file__).resolve().parent / "assets" / "anilist.svg"
API = "https://graphql.anilist.co"
QUERY = """
query ProfileCard($name: String!) {
  User(name: $name) {
    statistics {
      anime { episodesWatched meanScore statuses { status count } }
      manga { chaptersRead meanScore statuses { status count } }
    }
  }
  Page(page: 1, perPage: 3) {
    mediaList(userName: $name, type: ANIME, status: CURRENT, sort: UPDATED_TIME_DESC) {
      progress
      media { episodes title { userPreferred } }
    }
  }
}
"""


def fetch():
    request = Request(
        API,
        data=json.dumps({"query": QUERY, "variables": {"name": USERNAME}}).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Kayu69-ProfileCard/1.0 (+https://github.com/Kayu69/Kayu69)",
        },
    )
    with urlopen(request, timeout=25) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise ValueError(payload["errors"][0]["message"])
    data = payload["data"]
    if not isinstance(data, dict):
        raise ValueError("AniList no devolvió datos.")
    return data


def completed(stats):
    return sum(row["count"] for row in stats["statuses"] if row["status"] == "COMPLETED")


def svg_text(x, y, value, size=15, color="#E9D5FF", weight=400):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}">{escape(str(value))}</text>'
    )


def render(data):
    body = [
        svg_text(26, 32, "ANILIST  /  KAYU69", 13, "#C4B5FD", 700),
        svg_text(26, 63, "Anime y manga", 26, weight=700),
    ]
    height = 124
    if data is None:
        body.append(svg_text(26, 99, "Pendiente de la primera actualización de AniList."))
    else:
        stats = data["User"]["statistics"]
        anime, manga = stats["anime"], stats["manga"]
        columns = (
            (26, "ANIME", (
                ("Animes vistos", f"{completed(anime):,}"),
                ("Episodios vistos", f"{anime['episodesWatched']:,}"),
                ("Puntuación media", f"{anime['meanScore']:.1f} / 100"),
            )),
            (320, "MANGA", (
                ("Mangas leídos", f"{completed(manga):,}"),
                ("Capítulos leídos", f"{manga['chaptersRead']:,}"),
                ("Puntuación media", f"{manga['meanScore']:.1f} / 100"),
            )),
        )
        body.append('<path d="M26 82H594" stroke="#392655"/>')
        for x, heading, rows in columns:
            body.append(svg_text(x, 108, heading, 13, "#C4B5FD", 700))
            for index, (label, value) in enumerate(rows):
                y = 136 + index * 29
                body.extend((svg_text(x, y, label), svg_text(x + 158, y, value, weight=700)))
        height = 220
        watching = data["Page"]["mediaList"][:3]
        if watching:
            body.append('<path d="M26 212H594" stroke="#392655"/>')
            body.append(svg_text(26, 239, "VIENDO AHORA", 13, "#C4B5FD", 700))
            for index, entry in enumerate(watching):
                y = 267 + index * 29
                media = entry["media"]
                title = " ".join(media["title"]["userPreferred"].split())
                progress = f"Ep. {entry['progress']:d}"
                if media["episodes"]:
                    progress += f" / {media['episodes']:d}"
                body.append(
                    f'<svg x="26" y="{y - 17}" width="444" height="23" overflow="hidden">'
                    f'{svg_text(0, 17, title)}</svg>'
                )
                body.append(svg_text(478, y, progress, 14, "#C4B5FD"))
            height = y + 24
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="{height}" '
        f'viewBox="0 0 620 {height}" role="img" aria-labelledby="title">\n'
        '<title id="title">Estadísticas de AniList de Kayu69</title>\n'
        f'<rect x="1" y="1" width="618" height="{height - 2}" rx="18" '
        'fill="#100C19" stroke="#8B5CF6" stroke-width="2"/>\n'
        '<g font-family="system-ui, Segoe UI, sans-serif">\n'
        + "\n".join(body)
        + "\n</g>\n</svg>\n"
    )


def main():
    try:
        svg = render(fetch())
        fromstring(svg)
        with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temporary:
            path = Path(temporary.name)
            try:
                temporary.write(svg.encode("utf-8"))
                temporary.close()
                path.replace(OUTPUT)
            finally:
                temporary.close()
                path.unlink(missing_ok=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, ParseError) as error:
        print(f"Actualización de AniList fallida. Se conserva la tarjeta anterior. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
