#!/usr/bin/env python3
"""Rend les visuels Instagram des rabais (MVS en français, Real Deal en anglais).

Entrée : un fichier JSON  ig/jobs/<id>.json
  {"id": "...", "date_fr": "9 déc.", "date_en": "Dec. 9",
   "items": [{"tfr": "...", "ten": "...", "img": "https://...", "p": 41.79, "pct": 41}]}
Sortie : ig/out/<id>/fr-01.jpg ... et ig/out/<id>/en-01.jpg ...
"""
import io, json, sys, os, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
FONTS = os.environ.get("FONTS_DIR", "fonts")
BG = (252, 241, 236)
NAVY = (29, 43, 79)
PINK = (238, 79, 112)
GREY = (138, 146, 168)
WHITE = (255, 255, 255)

BRAND = {
    "fr": {"badge": "MA VIE SIMPLIFIÉE", "save": "Vous économisez", "swipe": "Glissez",
           "off": "RABAIS", "link": "Lien dans notre bio"},
    "en": {"badge": "THE REAL AMAZING DEAL", "save": "You save", "swipe": "Swipe",
           "off": "OFF", "link": "Link in our bio"},
}


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Poppins-{weight}.ttf"), size)


def money(v, lang):
    if lang == "fr":
        s = f"{v:,.2f}".replace(",", " ").replace(".", ",")
        return f"{s} $"
    return f"${v:,.2f}"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGBA")


def wrap(draw, text, f, maxw, maxlines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > maxlines:
        lines = lines[:maxlines]
        last = lines[-1]
        while draw.textlength(last + "…", font=f) > maxw and " " in last:
            last = last.rsplit(" ", 1)[0]
        lines[-1] = last + "…"
    return lines


def shadow_card(img, box, radius):
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x1, y1 + 10), radius, fill=(29, 43, 79, 40))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(sh)
    ImageDraw.Draw(img).rounded_rectangle(box, radius, fill=WHITE)


def render(item, lang, idx, total, date):
    b = BRAND[lang]
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)

    # Entête : badge de la page + date / compteur
    fb = font("Bold", 30)
    tw = d.textlength(b["badge"], font=fb)
    d.rounded_rectangle((70, 62, 70 + tw + 56, 126), 32, fill=NAVY)
    d.text((98, 94), b["badge"], font=fb, fill=WHITE, anchor="lm")
    right = f"{date}  ·  {idx} / {total}" if total > 1 else date
    d.text((W - 70, 94), right.upper(), font=font("SemiBold", 28), fill=NAVY, anchor="rm")

    # Carte produit
    card = (70, 160, W - 70, 860)
    shadow_card(img, card, 40)
    try:
        p = fetch(item["img"])
        p.thumbnail((card[2] - card[0] - 120, card[3] - card[1] - 120), Image.LANCZOS)
        if p.width < 520:
            s = 520 / p.width
            p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
            p.thumbnail((card[2] - card[0] - 120, card[3] - card[1] - 120), Image.LANCZOS)
        cx = (card[0] + card[2]) // 2 - p.width // 2
        cy = (card[1] + card[3]) // 2 - p.height // 2
        img.alpha_composite(p, (cx, cy))
    except Exception as e:  # image introuvable : on garde la carte vide
        print("image:", e, file=sys.stderr)

    # Pastille du rabais
    d = ImageDraw.Draw(img)
    cx, cy, r = W - 190, 300, 112
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PINK)
    d.text((cx, cy - 14), f"-{int(round(item['pct']))}%", font=font("ExtraBold", 74), fill=WHITE, anchor="mm")
    d.text((cx, cy + 50), b["off"], font=font("Bold", 26), fill=WHITE, anchor="mm")

    # Titre
    title = item["tfr"] if lang == "fr" else item["ten"]
    ft = font("Medium", 46)
    y = 895
    for line in wrap(d, title, ft, W - 140, 2):
        d.text((70, y), line, font=ft, fill=NAVY)
        y += 60

    # Prix
    price = float(item["p"])
    pct = float(item["pct"])
    reg = price / (1 - pct / 100) if pct < 100 else price
    fp = font("ExtraBold", 112)
    py = 1128
    d.text((66, py), money(price, lang), font=fp, fill=NAVY, anchor="ls")
    pw = d.textlength(money(price, lang), font=fp)
    fr_ = font("Medium", 44)
    rt = money(reg, lang)
    rx = 66 + pw + 30
    d.text((rx, py - 8), rt, font=fr_, fill=GREY, anchor="ls")
    rw = d.textlength(rt, font=fr_)
    d.line((rx, py - 25, rx + rw, py - 25), fill=GREY, width=4)

    # Bandeau bas : économie + lien
    bar = (70, 1180, W - 70, 1286)
    d.rounded_rectangle(bar, 30, fill=WHITE)
    save = money(reg - price, lang)
    f1 = font("Medium", 36)
    d.text((110, 1233), b["save"] + " ", font=f1, fill=NAVY, anchor="lm")
    sw = d.textlength(b["save"] + " ", font=f1)
    d.text((110 + sw, 1233), save, font=font("Bold", 36), fill=PINK, anchor="lm")
    hint = (b["swipe"] + " ›") if total > 1 and idx < total else b["link"]
    d.text((W - 110, 1233), hint, font=font("Medium", 30), fill=GREY, anchor="rm")

    return img.convert("RGB")


def main(job_path, out_root):
    job = json.load(open(job_path, encoding="utf-8"))
    out = os.path.join(out_root, job["id"])
    os.makedirs(out, exist_ok=True)
    items = job["items"]
    for lang in ("fr", "en"):
        date = job.get("date_" + lang, "")
        for i, it in enumerate(items, 1):
            im = render(it, lang, i, len(items), date)
            im.save(os.path.join(out, f"{lang}-{i:02d}.jpg"), "JPEG", quality=90)
    open(os.path.join(out, "done.txt"), "w").write(str(len(items)))
    print("ok", job["id"], len(items))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "ig/out")
