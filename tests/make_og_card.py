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

extra = font("Pretendard-ExtraBold.otf", 74)
semi = font("Pretendard-SemiBold.otf", 27)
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
d.text((mx + (ms - (bb[2] - bb[0])) / 2 - bb[0], my + (ms - (bb[3] - bb[1])) / 2 - bb[1]), "₩", font=won, fill=WHITE)

d.text((mx + ms + 18, 62), "월급탐정", font=font("Pretendard-ExtraBold.otf", 32), fill=WHITE)
d.text((mx + ms + 18, 100), "2026 실수령 · 절세 · 지원금", font=reg, fill=DIM)

# eyebrow pill
pill_text = "절세 · 연말정산 · 2026"
pw = d.textbbox((0, 0), pill_text, font=med)
pill_w = (pw[2] - pw[0]) + 48
d.rounded_rectangle([72, 185, 72 + pill_w, 231], radius=23, outline=(120, 140, 165), width=2)
d.text((96, 197), pill_text, font=med, fill=(214, 224, 236))

# title
d.text((70, 268), "총급여 5,000만원이면", font=extra, fill=WHITE)
d.text((70, 360), "1,250만원부터 공제", font=extra, fill=WHITE)
d.rounded_rectangle([72, 460, 210, 468], radius=4, fill=GREEN)

# subtitle
d.text((72, 492), "신용카드 15% · 체크카드 30% · 기본한도 300만원 · 자녀 있으면 400만원", font=med, fill=(206, 218, 232))

# footer
d.text((72, 578), "monpick.github.io/salary-benefit-calculator", font=reg, fill=(140, 158, 180))
rt = "2026년 세법 기준"
rb = d.textbbox((0, 0), rt, font=reg)
d.text((W - 72 - (rb[2] - rb[0]), 578), rt, font=reg, fill=(140, 158, 180))

img.save("og/guide-card-deduction.png", optimize=True)
print(img.size)
