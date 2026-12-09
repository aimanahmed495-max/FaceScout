"""Build an offline fixture corpus for repeatable demos/tests.

Uses the sample group photo bundled with the insightface package as a STAND-IN. It is used
only to exercise detection/dedupe/provenance; nobody is being identified. Replace the
contents of fixtures/site and fixtures/reference with instructor-supplied consented or
synthetic images for the real demonstration.

Layout produced:
  fixtures/reference/ref.jpg                 staged "target" reference (face crop)
  fixtures/site/search_results.html          fake "dork result": links to DIRECTORIES only
  fixtures/site/gallery/eventN/index.html    directory listings that link the photos
  fixtures/site/gallery/eventN/*.jpg|png     the photos (never linked from search_results)
"""
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from facescout import faces as F  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
REF = os.path.join(HERE, "reference")


def _crop(img, bbox, pad=0.5):
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    X1, Y1 = max(0, int(x1 - pad * w)), max(0, int(y1 - pad * h))
    X2, Y2 = min(img.shape[1], int(x2 + pad * w)), min(img.shape[0], int(y2 + pad * h))
    return img[Y1:Y2, X1:X2]


def _listing(title, files):
    items = "\n".join(f'<li><a href="{f}">{f}</a></li>' for f in files)
    return f"<html><head><title>Index of {title}</title></head><body><h1>Index of {title}</h1><ul>\n{items}\n</ul></body></html>"


def build():
    from insightface.data import get_image
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.rmtree(REF, ignore_errors=True)
    os.makedirs(REF)
    group = get_image("t1")
    faces = sorted(F.detect(group), key=lambda f: f["bbox"][0])
    assert len(faces) >= 3, "sample image should contain several faces"

    target = _crop(group, faces[0]["bbox"])
    other = _crop(group, faces[-1]["bbox"])
    cv2.imwrite(os.path.join(REF, "ref.jpg"), target)

    # synthetic "staged" variant of the target: mirrored, downscaled, low JPEG quality
    variant = cv2.flip(target, 1)
    variant = cv2.resize(variant, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)

    # image with no face: synthetic landscape
    nof = np.zeros((300, 480, 3), np.uint8)
    nof[:150] = (200, 160, 90)
    nof[150:] = (60, 120, 60)
    cv2.circle(nof, (380, 60), 30, (80, 220, 255), -1)

    def write(path, img, q=92):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        ext = os.path.splitext(path)[1]
        params = [cv2.IMWRITE_JPEG_QUALITY, q] if ext == ".jpg" else []
        cv2.imwrite(path, img, params)

    g = os.path.join(SITE, "gallery")
    # event1: group photo, exact duplicate, staged target variant
    write(f"{g}/event1/IMG_001.jpg", group)
    shutil.copy(f"{g}/event1/IMG_001.jpg", f"{g}/event1/IMG_001_copy.jpg")  # exact duplicate bytes
    write(f"{g}/event1/IMG_003.jpg", variant, q=60)
    # event2: other person, no-face image, plus a link to event1's group photo (cross-page duplicate)
    write(f"{g}/event2/IMG_010.jpg", other)
    write(f"{g}/event2/IMG_011.png", nof)
    # event3: same group photo again from a different directory (duplicate across pages)
    os.makedirs(f"{g}/event3", exist_ok=True)
    shutil.copy(f"{g}/event1/IMG_001.jpg", f"{g}/event3/IMG_020.jpg")
    # event4..7: pages with a few images (reuse) to reach 10 approved fixture pages
    write(f"{g}/event4/IMG_030.jpg", variant, q=75)
    write(f"{g}/event5/IMG_040.jpg", other, q=70)
    write(f"{g}/event6/IMG_050.png", nof)
    os.makedirs(f"{g}/event7", exist_ok=True)

    listings = {
        "event1": ["IMG_001.jpg", "IMG_001_copy.jpg", "IMG_003.jpg", "notes.txt"],
        "event2": ["IMG_010.jpg", "IMG_011.png", "http://not-approved.example/IMG_999.jpg",
                   "../event1/IMG_001.jpg"],
        "event3": ["IMG_020.jpg"],
        "event4": ["IMG_030.jpg"],
        "event5": ["IMG_040.jpg", "missing_photo.jpg"],  # 404 image link
        "event6": ["IMG_050.png"],
        "event7": [],  # empty directory
    }
    for ev, files in listings.items():
        with open(f"{g}/{ev}/index.html", "w") as f:
            f.write(_listing(f"/gallery/{ev}/", files))
    with open(f"{g}/event1/notes.txt", "w") as f:
        f.write("not an image")

    # the fake search result: directories only, no individual photo URLs
    with open(os.path.join(SITE, "search_results.html"), "w") as f:
        f.write("<html><body><h1>Search results</h1><ul>"
                '<li><a href="gallery/event1/">Index of /gallery/event1/</a></li>'
                '<li><a href="gallery/event2/">Index of /gallery/event2/</a></li>'
                "</ul></body></html>")
    print("fixtures built:", SITE)


if __name__ == "__main__":
    build()
