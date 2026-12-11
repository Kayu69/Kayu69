from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ASSETS = Path(__file__).resolve().parent / "assets"
# Nombre, archivo original y posición horizontal del rostro (de 0 a 1).
CHARACTERS = (
    ("Shin Haein", "shin-haein.webp", 0.59),
    ("Chisa Kotegawa", "chisa.webp", 0.43),
    ("Rias Gremory", "rias.webp", 0.49),
    ("Roxy Migurdia", "roxy.webp", 0.57),
    ("Kurumi Tokisaki", "kurumi.webp", 0.49),
)
BACKGROUND = "#100C19"
BORDER = "#8B5CF6"
TEXT = "#E9D5FF"
PORTRAIT_SIZE = (300, 400)
INSET = 8
LABEL_HEIGHT = 54
CARD_SIZE = (PORTRAIT_SIZE[0] + 2 * INSET, PORTRAIT_SIZE[1] + INSET + LABEL_HEIGHT)


def rounded_mask(size, radius):
    scale = 4
    mask = Image.new("L", (size[0] * scale, size[1] * scale))
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, mask.width - 1, mask.height - 1), radius * scale, fill=255
    )
    return mask.resize(size, Image.Resampling.LANCZOS)


def make_card(name, filename, face_x, font):
    with Image.open(ASSETS / "characters" / filename) as original:
        source = ImageOps.exif_transpose(original).convert("RGBA")
        # ImageOps.fit mide el centrado dentro del margen que se puede recortar.
        extra_width = source.width - source.height * PORTRAIT_SIZE[0] / PORTRAIT_SIZE[1]
        centering_x = 0.5
        if extra_width > 0:
            centering_x = 0.5 + (face_x - 0.5) * source.width / extra_width
            centering_x = max(0, min(1, centering_x))
        portrait = ImageOps.fit(
            source, PORTRAIT_SIZE, Image.Resampling.LANCZOS, centering=(centering_x, 0.5)
        )

    card = Image.new("RGBA", CARD_SIZE, BORDER)
    face = Image.new("RGBA", (CARD_SIZE[0] - 4, CARD_SIZE[1] - 4), BACKGROUND)
    card.paste(face, (2, 2), rounded_mask(face.size, 18))
    panel = Image.new("RGBA", PORTRAIT_SIZE, BACKGROUND)
    panel.alpha_composite(portrait)
    card.paste(panel, (INSET, INSET), rounded_mask(PORTRAIT_SIZE, 13))
    ImageDraw.Draw(card).text(
        (CARD_SIZE[0] // 2, INSET + PORTRAIT_SIZE[1] + LABEL_HEIGHT // 2),
        name,
        font=font,
        fill=TEXT,
        anchor="mm",
    )
    card.putalpha(rounded_mask(CARD_SIZE, 20))
    return card


def main():
    output = ASSETS / "cards"
    output.mkdir(exist_ok=True)
    gap, margin = 16, 20
    width = len(CHARACTERS) * (CARD_SIZE[0] + gap) - gap + 2 * margin
    preview = Image.new("RGB", (width, CARD_SIZE[1] + 2 * margin), BACKGROUND)
    font = ImageFont.load_default(size=24)

    for index, (name, filename, face_x) in enumerate(CHARACTERS):
        card = make_card(name, filename, face_x, font)
        card.save(output / f"{Path(filename).stem}.png")
        preview.paste(card, (margin + index * (CARD_SIZE[0] + gap), margin), card)

    preview.save(output / "preview.png")


if __name__ == "__main__":
    main()
