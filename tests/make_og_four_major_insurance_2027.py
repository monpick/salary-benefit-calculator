from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
img = Image.new("RGB", (W, H), (11, 26, 48))
d = ImageDraw.Draw(img)

# vertical gradient
top = (13, 30, 56)
bot = (7, 17, 33)
for y in range(H):
    t = y / (H - 1)
    c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

# large soft circle top-right
circ = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(circ)
cd.ellipse([760, -330, 1500, 410], fill=(255, 255, 255, 12))
img = Image.alpha_composite(img.convert("RGBA"), circ).convert("RGB")
d = ImageDraw.Draw(img)

# bottom soft arc
circ2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd2 = ImageDraw.Draw(circ2)
cd2.ellipse([-260, 470, 520, 1250], fill=(255, 255, 255, 8))
img = Image.alpha_composite(img.convert("RGBA"), circ2).convert("RGB")
d = ImageDraw.Draw(img)

F = "/workspace/.local/share/fonts/"


def font(name, size):
    return ImageFont.truetype(F + name, size)


med = font("Pretendard-Medium.otf", 26)
reg = font("Pretendard-Regular.otf", 22)

BLUE = (49, 130, 246)
GREEN = (52, 211, 153)
WHITE = (255, 255, 255)
DIM = (168, 184, 204)

# brand mark
mx, my, ms = 72, 58, 50
d.rounded_rectangle([mx, my, mx + ms, my + ms], radius=14, fill=BLUE)
won = font("Pretendard-ExtraBold.otf", 34)
bb = d.textbbox((0, 0), "₩", font=won)
d.text(
    (
        mx + (ms - (bb[2] - bb[0])) / 2 - bb[0],
        my + (ms - (bb[3] - bb[1])) / 2 - bb[1],
    ),
    "₩",
    font=won,
    fill=WHITE,
)

d.text((mx + ms + 18, 62), "월급탐정", font=font("Pretendard-ExtraBold.otf", 32), fill=WHITE)
d.text((mx + ms + 18, 100), "2026 실수령 · 절세 · 지원금", font=reg, fill=DIM)

# eyebrow pill
pill_text = "급여 · 4대보험 · 2027 요율"
pw = d.textbbox((0, 0), pill_text, font=med)
pill_w = (pw[2] - pw[0]) + 48
d.rounded_rectangle([72, 185, 72 + pill_w, 231], radius=23, outline=(120, 140, 165), width=2)
d.text((96, 197), pill_text, font=med, fill=(214, 224, 236))

# title (shrink if it would overflow the right margin)
line1, line2 = "4대보험 요율·계산 2027", "국민연금 5.0% · 건강보험 7.19% · 장기요양 0.9994%"
size = 74
while size > 36:
    extra = font("Pretendard-ExtraBold.otf", size)
    b1 = d.textbbox((0, 0), line1, font=extra)
    b2 = d.textbbox((0, 0), line2, font=extra)
    if max(b1[2] - b1[0], b2[2] - b2[0]) <= W - 140:
        break
    size -= 2
extra = font("Pretendard-ExtraBold.otf", size)
tmpx = 70
d.text((tmpx, 268), line1, font=extra, fill=WHITE)
d.text((tmpx, 268 + int(size * 1.24)), line2, font=extra, fill=WHITE)
bar_y = 268 + int(size * 1.24) * 2 + 26
d.rounded_rectangle([72, bar_y, 210, bar_y + 8], radius=4, fill=GREEN)

# subtitle
sub = "월급 300만원 4대보험 291,520원 → 299,840원 (+8,320원 · 고용보험 1.8% 기준)"
sub_size = 25
while sub_size > 16:
    smed = font("Pretendard-Medium.otf", sub_size)
    sb = d.textbbox((0, 0), sub, font=smed)
    if sb[2] - sb[0] <= W - 144:
        break
    sub_size -= 1
smed = font("Pretendard-Medium.otf", sub_size)
d.text((72, bar_y + 32), sub, font=smed, fill=(206, 218, 232))

# footer
d.text((72, 578), "monpick.github.io/salary-benefit-calculator", font=reg, fill=(140, 158, 180))
rt = "2026.12.28 기준 · 국민연금법 부칙 제4조"
rb = d.textbbox((0, 0), rt, font=reg)
d.text((W - 72 - (rb[2] - rb[0]), 578), rt, font=reg, fill=(140, 158, 180))

img.save("og/guide-four-major-insurance-2027.png", optimize=True)
print(img.size, "title size", size, "subtitle size", sub_size)
