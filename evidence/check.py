"""Offline integrity check. Run 'python3 evidence/check.py' with Pillow installed."""
import csv
import hashlib
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parent


def check():
    with (ROOT / 'images.csv').open(encoding='utf-8', newline='') as fh:
        rows = list(csv.DictReader(fh))
    dimensions = {}
    sources = {}
    for row in rows:
        name = row['file']
        file = ROOT / 'images' / name
        if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'Checksum mismatch for {name}')
        with Image.open(file) as image:
            image.load()
            dimensions[name] = image.size
        if dimensions[name] != (int(row['width']), int(row['height'])):
            raise ValueError(f'Unexpected dimensions for {name}')
        url = urlsplit(row['image_url'])
        source, region, _, _, _ = url.path.rsplit('/', 4)
        if region != row['iiif_region']:
            raise ValueError(f'Incorrect IIIF region for {name}')
        sources[name] = url.netloc, source
    if set(dimensions) != {x.name for x in (ROOT / 'images').glob('*.jpg')}:
        raise ValueError('Missing or unlisted image')
    for row in rows:
        if row['iiif_region'] == 'full':
            continue
        name = row['file']
        parent = name.partition('-')[0] + '.jpg'
        x, y, width, height = map(int, row['iiif_region'].split(','))
        w, h = dimensions[parent]
        if sources[name] != sources[parent] or (width, height) != dimensions[name]:
            raise ValueError(f'Inconsistent source or region size for {name}')
        if min(x, y) < 0 or x + width > w or y + height > h:
            raise ValueError(f'Region outside the full image for {name}')
    print(f'Checked {len(rows)} JPEGs, including {sum(r["iiif_region"] != "full" for r in rows)} IIIF regions.')
    print('These tests check the files and coordinates. The readings require visual inspection.')


if __name__ == '__main__':
    check()
