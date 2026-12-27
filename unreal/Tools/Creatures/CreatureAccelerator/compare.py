"""Assemble matched columns locally. Never fill missing evidence."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps


def compare(paths, output):
    labels = ['Approved concept', 'In-game', 'R2', 'Candidate']
    if len(paths) != 4 or len({p.resolve() for p in paths}) != 4:
        raise ValueError('four distinct evidence paths required')
    sheet = Image.new('RGB', (4*512, 808), '#202226')
    draw = ImageDraw.Draw(sheet)
    for i, (path, title) in enumerate(zip(paths, labels)):
        with Image.open(path) as image:
            thumb = ImageOps.contain(ImageOps.exif_transpose(image).convert('RGBA'),
                                     (500, 756))
            left = 512*i
            sheet.paste(thumb, (left+(512-thumb.width)//2, 40+(756-thumb.height)//2),
                        thumb.getchannel('A'))
            draw.text((left+10, 10), title, fill='white', font_size=19)
    with output.open('xb') as stream:
        sheet.save(stream, format='PNG')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', nargs=4, type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    compare(args.images, args.output)
