"""Create controlled, synthetic leaf images for the local AgriSathi AI demo.

The images illustrate broad colour patterns only; they do not depict or diagnose
real crop diseases.  Run from the repository root or this directory:

    python sample_images/generate_samples.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


WIDTH, HEIGHT = 1200, 800
OUTPUT_DIR = Path(__file__).resolve().parent

# These colours deliberately fall within app.py's explainable colour bands.
GREEN = np.array((58, 154, 70), dtype=np.float32)
YELLOW = (192, 176, 42)  # r > 105, g > 90, b < .76 * g
BROWN = (142, 76, 37)    # r > 1.18 * g and g > 1.08 * b


def _leaf_geometry() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return canvas grids, a pointed leaf mask, and its local axes."""
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    # A gently tilted, symmetrical lance-shaped leaf centred on the canvas.
    theta = np.deg2rad(-11)
    center_x, center_y = 610, 410
    u = (xx - center_x) * np.cos(theta) + (yy - center_y) * np.sin(theta)
    v = -(xx - center_x) * np.sin(theta) + (yy - center_y) * np.cos(theta)
    half_length = 455.0
    half_width = 240.0
    progress = np.clip(u / half_length, -1, 1)
    edge = half_width * np.cos(np.pi * progress / 2.0) ** 0.68
    # Very subtle undulation keeps the contour recognisably botanical.
    edge *= 1.0 + 0.035 * np.sin(u / 42.0)
    mask = (np.abs(u) <= half_length) & (np.abs(v) <= edge)
    return xx, yy, mask, np.stack((u, v), axis=-1)


def _ellipse_mask(
    xx: np.ndarray, yy: np.ndarray, cx: float, cy: float, rx: float, ry: float,
    angle_degrees: float = 0,
) -> np.ndarray:
    """Create an optionally rotated soft-edged symptom-region source mask."""
    angle = np.deg2rad(angle_degrees)
    dx, dy = xx - cx, yy - cy
    x = dx * np.cos(angle) + dy * np.sin(angle)
    y = -dx * np.sin(angle) + dy * np.cos(angle)
    return (x / rx) ** 2 + (y / ry) ** 2 <= 1


def _paint_region(
    image: np.ndarray, region: np.ndarray, colour: tuple[int, int, int],
    soften_pixels: float = 3.0,
) -> None:
    """Blend a flat controlled symptom colour with a small natural edge."""
    alpha = Image.fromarray((region * 255).astype(np.uint8), "L")
    alpha = alpha.filter(ImageFilter.GaussianBlur(soften_pixels))
    blend = np.asarray(alpha, dtype=np.float32)[..., None] / 255.0
    target = np.asarray(colour, dtype=np.float32)
    image[:] = image * (1.0 - blend) + target * blend


def _draw_veins(image: Image.Image, axes: np.ndarray, mask: np.ndarray) -> None:
    """Add a midrib plus orderly diagonal secondary veins above the leaf colour."""
    draw = ImageDraw.Draw(image, "RGBA")
    u, v = axes[..., 0], axes[..., 1]
    theta = np.deg2rad(-11)
    cx, cy = 610, 410

    def point(local_u: float, local_v: float) -> tuple[float, float]:
        return (
            cx + local_u * np.cos(theta) - local_v * np.sin(theta),
            cy + local_u * np.sin(theta) + local_v * np.cos(theta),
        )

    # A soft pale midrib follows the central axis; it remains green-band compatible.
    draw.line([point(-448, 0), point(450, 0)], fill=(205, 224, 149, 170), width=7)
    draw.line([point(-448, 1), point(450, 1)], fill=(53, 111, 53, 105), width=2)
    for base_u in range(-345, 365, 72):
        width_at_base = 240 * np.cos(np.pi * base_u / (2 * 455)) ** 0.68
        for side in (-1, 1):
            start = point(base_u, side * 3)
            end_u = base_u + (78 if base_u < 310 else 45)
            end_v = side * max(20, width_at_base * 0.84)
            # Curved-looking two-segment veins slant toward the leaf tip.
            middle = point(base_u + 31, side * width_at_base * 0.33)
            end = point(end_u, end_v)
            draw.line([start, middle, end], fill=(42, 110, 57, 105), width=3, joint="curve")


def create_leaf(filename: str, yellow_regions: list[tuple], brown_regions: list[tuple]) -> Path:
    """Create one 1200 x 800 synthetic botanical leaf PNG."""
    xx, yy, leaf, axes = _leaf_geometry()
    u, v = axes[..., 0], axes[..., 1]

    # Near-white background is intentionally excluded by the app's eligibility rule.
    canvas = np.full((HEIGHT, WIDTH, 3), (249, 249, 246), dtype=np.float32)
    distance_to_edge = np.sqrt(np.maximum(0, (v / 240.0) ** 2 + (u / 455.0) ** 2))
    gentle_shade = 1.0 - 0.14 * np.clip(distance_to_edge, 0, 1) ** 1.6
    leaf_colour = GREEN * gentle_shade[..., None]
    canvas[leaf] = leaf_colour[leaf]

    for region in yellow_regions:
        _paint_region(canvas, leaf & _ellipse_mask(xx, yy, *region), YELLOW)
    for region in brown_regions:
        _paint_region(canvas, leaf & _ellipse_mask(xx, yy, *region), BROWN, 2.0)

    image = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), "RGB")
    _draw_veins(image, axes, leaf)

    # A short, understated petiole completes the isolated botanical silhouette.
    draw = ImageDraw.Draw(image, "RGBA")
    theta = np.deg2rad(-11)
    tail = (610 - 455 * np.cos(theta), 410 - 455 * np.sin(theta))
    stem_end = (tail[0] - 70 * np.cos(theta), tail[1] - 70 * np.sin(theta))
    draw.line([stem_end, tail], fill=(92, 121, 53, 255), width=14)
    draw.line([stem_end, tail], fill=(159, 174, 83, 210), width=5)

    output = OUTPUT_DIR / filename
    image.save(output, format="PNG", optimize=True)
    return output


def main() -> None:
    """Generate the four deterministic local test inputs."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    create_leaf("healthy_leaf.png", [], [])
    create_leaf(
        "yellowing_leaf.png",
        [(475, 380, 120, 98, -18), (730, 465, 145, 105, 16), (805, 290, 90, 68, -12)],
        [],
    )
    create_leaf(
        "brown_spots_leaf.png",
        [],
        [(455, 345, 63, 49, -10), (615, 472, 75, 55, 24), (750, 327, 66, 52, -25),
         (850, 466, 52, 43, 10), (550, 255, 48, 38, 0)],
    )
    create_leaf(
        "mixed_symptoms_leaf.png",
        [(465, 400, 126, 92, -16), (755, 332, 130, 91, 16)],
        [(570, 292, 90, 70, 8), (658, 492, 95, 75, -14), (858, 451, 80, 60, 20)],
    )


if __name__ == "__main__":
    main()
