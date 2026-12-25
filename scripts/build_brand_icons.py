from collections import deque
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
PUBLIC_DIR = REPO_ROOT / "frontend" / "public"
ICO_SIZES = [(16, 16), (32, 32), (48, 48), (256, 256)]


def strip_exterior_white(img: Image.Image, threshold: int = 248) -> Image.Image:
    """Elimina el fondo blanco exterior desde las 4 esquinas preservando el interior del icono."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.load()
    if pixels is None:
        return rgba

    visited = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()
    for sx, sy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        idx = sy * w + sx
        if not visited[idx]:
            visited[idx] = 1
            queue.append((sx, sy))

    while queue:
        x, y = queue.popleft()
        r, g, b, a = pixels[x, y]
        if a > 0 and r >= threshold and g >= threshold and b >= threshold:
            pixels[x, y] = (r, g, b, 0)
            if x > 0 and not visited[y * w + (x - 1)]:
                visited[y * w + (x - 1)] = 1
                queue.append((x - 1, y))
            if x + 1 < w and not visited[y * w + (x + 1)]:
                visited[y * w + (x + 1)] = 1
                queue.append((x + 1, y))
            if y > 0 and not visited[(y - 1) * w + x]:
                visited[(y - 1) * w + x] = 1
                queue.append((x, y - 1))
            if y + 1 < h and not visited[(y + 1) * w + x]:
                visited[(y + 1) * w + x] = 1
                queue.append((x, y + 1))

    return rgba


def trim_and_square(img: Image.Image, padding_ratio: float = 0.04) -> Image.Image:
    bbox = img.getbbox()
    cropped = img.crop(bbox) if bbox else img
    cw, ch = cropped.size
    side = max(cw, ch)
    pad = max(1, round(side * padding_ratio))
    canvas_size = side + pad * 2
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    canvas.paste(cropped, ((canvas_size - cw) // 2, (canvas_size - ch) // 2), cropped)
    return canvas


def main() -> None:
    light_src = ASSETS_DIR / "dataledger-icon-light.png"
    dark_src = ASSETS_DIR / "dataledger-icon-dark.png"
    if not light_src.is_file() or not dark_src.is_file():
        raise FileNotFoundError(
            "Faltan assets/dataledger-icon-light.png o assets/dataledger-icon-dark.png."
        )

    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    light_clean = trim_and_square(strip_exterior_white(Image.open(light_src)))
    dark_clean = trim_and_square(strip_exterior_white(Image.open(dark_src)))

    light_128 = light_clean.resize((128, 128), Image.Resampling.LANCZOS)
    dark_128 = dark_clean.resize((128, 128), Image.Resampling.LANCZOS)

    light_out = PUBLIC_DIR / "dataledger-icon-light.png"
    dark_out = PUBLIC_DIR / "dataledger-icon-dark.png"
    light_128.save(light_out, format="PNG", optimize=True)
    dark_128.save(dark_out, format="PNG", optimize=True)

    dark_256 = dark_clean.resize((256, 256), Image.Resampling.LANCZOS)
    favicon_out = PUBLIC_DIR / "favicon.ico"
    win_ico_out = ASSETS_DIR / "dataledger.ico"
    dark_256.save(favicon_out, format="ICO", sizes=ICO_SIZES)
    dark_256.save(win_ico_out, format="ICO", sizes=ICO_SIZES)

    for path in (light_out, dark_out, favicon_out, win_ico_out):
        print(f"{path.relative_to(REPO_ROOT)} -> {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
