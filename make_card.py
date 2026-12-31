"""Render the result card used as the image on the post."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 1500
BG = (13, 17, 23)
FG = (232, 238, 245)
MUTED = (139, 152, 168)
ACCENT = (255, 176, 92)
DIM = (32, 40, 51)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def f(path, size):
    return ImageFont.truetype(path, size)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((80, 70), "ratelimitlab", font=f(BOLD, 54), fill=FG)
d.text((80, 140), "three limiters, one limit, the same traffic", font=f(REG, 30), fill=MUTED)
d.line((80, 200, W - 80, 200), fill=DIM, width=2)

rows = [
    ("20", "requests in one rolling second at a 10/s limit: fixed window", ACCENT),
    ("11", "for the sliding log, and that 11 is the boundary tolerance", FG),
    ("19", "for a token bucket, which spends a saved burst on purpose", FG),
    ("1", "number the sliding log has to remember per request in the window", MUTED),
]
y = 245
for big, label, colour in rows:
    d.text((80, y), big, font=f(BOLD, 92), fill=colour)
    d.text((80, y + 105), label, font=f(REG, 31), fill=MUTED)
    y += 215

d.line((80, 1150, W - 80, 1150), fill=DIM, width=2)
d.text((80, 1180), "limit 10/s  ·  four traffic shapes  ·  explicit timestamps, no clock", font=f(REG, 28), fill=FG)
d.text((80, 1228), "14 tests  ·  Python standard library", font=f(REG, 28), fill=FG)
d.text((80, 1300), "A client that sends a full window at 0.9s and again at 1.0s", font=f(REG, 24), fill=MUTED)
d.text((80, 1336), "gets 20 through a 10/s limit, every second it chooses to.", font=f(REG, 24), fill=MUTED)
d.text((80, 1400), "github.com/kareemqam226/ratelimitlab", font=f(REG, 26), fill=MUTED)

img.save("ratelimitlab-card.png")
print("wrote ratelimitlab-card.png")
