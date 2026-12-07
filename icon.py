"""The app icon, drawn on the fly: no image file is stored in the repository.

Layout follows macOS app icons: an 824/1024 rounded square centred on the canvas, with a soft
shadow. The motif: a PDF page going down into a folder.

    from icon import make_icon; img = make_icon(256)    # PIL image, used by the GUI
    python3 icon.py out.png [size]                       # used by build_app.sh for the .icns
"""
import sys

from PIL import Image, ImageDraw, ImageFilter


def _vertical_gradient(size, top, bottom):
    w, h = size
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return grad.resize((w, h))


def make_icon(size=1024, supersample=4):
    """The icon as an RGBA image of size x size. Drawn at size*supersample and reduced, for clean edges."""
    n = size * supersample

    def px(v):  # coordinates are given on a 1024 grid
        return int(v * n / 1024)

    canvas = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    body = (px(100), px(100), px(924), px(924))
    radius = px(185)

    # shadow under the body
    shadow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((body[0], body[1] + px(12), body[2], body[3] + px(12)),
                                            radius=radius, fill=(0, 0, 0, 90))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(px(18))))

    # body: deep blue gradient
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle(body, radius=radius, fill=255)
    canvas.paste(_vertical_gradient((n, n), (52, 98, 214), (24, 52, 140)).convert("RGBA"), (0, 0), mask)

    d = ImageDraw.Draw(canvas)
    # folder back and its tab
    d.rounded_rectangle((px(248), px(470), px(776), px(760)), radius=px(40), fill=(205, 216, 240, 255))
    d.rounded_rectangle((px(248), px(440), px(470), px(520)), radius=px(30), fill=(205, 216, 240, 255))

    # page with a folded corner, half inside the folder, and its text lines
    page = [(px(340), px(250)), (px(620), px(250)), (px(690), px(320)), (px(690), px(640)), (px(340), px(640))]
    d.polygon(page, fill=(243, 246, 252, 255))
    d.polygon([(px(620), px(250)), (px(620), px(320)), (px(690), px(320))], fill=(196, 208, 234, 255))
    for i, w in enumerate((250, 210, 250, 170)):
        y = px(350 + 46 * i)
        d.rounded_rectangle((px(390), y, px(390 + w), y + px(18)), radius=px(9), fill=(186, 199, 228, 255))

    # folder front, over the page's lower half
    d.rounded_rectangle((px(232), px(560), px(792), px(784)), radius=px(44), fill=(255, 255, 255, 255))

    # arrow down, on the folder front
    blue = (40, 82, 196, 255)
    d.rounded_rectangle((px(488), px(598), px(536), px(690)), radius=px(14), fill=blue)
    d.polygon([(px(436), px(664)), (px(588), px(664)), (px(512), px(746))], fill=blue)

    return canvas.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "icon.png"
    make_icon(int(sys.argv[2]) if len(sys.argv) > 2 else 1024).save(out)
    print(out)
