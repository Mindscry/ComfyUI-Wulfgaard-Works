"""Build embedded grayscale pixel data from an isolated RGBA wolf (Pillow, dev only)."""
from pathlib import Path
import argparse
from PIL import Image

SIZES = (32, 40, 48)
LEVELS = (28, 48, 72, 100, 132, 164, 196, 228)

def pixels(image, size):
    image = image.convert('RGBA')
    image.thumbnail((size - 2, size - 2), Image.Resampling.LANCZOS)
    tile = Image.new('RGBA', (size, size))
    tile.paste(image, ((size-image.width)//2, (size-image.height)//2))
    rows = []
    for y in range(size):
        row = ''
        for x in range(size):
            r,g,b,a = tile.getpixel((x,y))
            if a < 120:
                row += '.'
            else:
                luminance = .2126*r + .7152*g + .0722*b
                row += str(min(range(len(LEVELS)), key=lambda i: abs(LEVELS[i]-luminance)))
        rows.append(row)
    return rows

def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, nargs='?', default=root/'assets/wolf.png')
    parser.add_argument('--output', type=Path, default=root/'branding/wolf_pixels.py')
    args = parser.parse_args()
    image = Image.open(args.image)
    with args.output.open('w', encoding='utf-8') as out:
        out.write('"""Generated wolf pixel maps. Dot = transparent; digit = grayscale index."""\n')
        out.write(f'LEVELS = {LEVELS!r}\nWOLVES = {{\n')
        for size in SIZES:
            out.write(f'    {size}: (\n')
            for row in pixels(image, size):
                out.write(f'        {row!r},\n')
            out.write('    ),\n')
        out.write('}\n')
if __name__ == '__main__':
    main()
