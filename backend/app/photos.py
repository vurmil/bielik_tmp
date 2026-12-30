import io
from concurrent.futures import ThreadPoolExecutor
from typing import BinaryIO

from PIL import Image, ImageOps

MAX_BYTES = 8_000_000
MAX_PIXELS = 16_000_000
MAX_SIDE = 2500

# Stałe wątki, bo każdy zatrzymuje pamięć po dekodowaniu. Przy 40 naraz backend zajmował ponad 5 GB.
_decoder = ThreadPoolExecutor(2)


class InvalidPhoto(Exception):
    pass


def normalize(file: BinaryIO) -> tuple[bytes, int, int]:
    """Zapisuje JPEG na nowo: obrócony, zmniejszony, bez metadanych."""
    return _decoder.submit(_normalize, file).result()


def _normalize(file: BinaryIO) -> tuple[bytes, int, int]:
    try:
        image = Image.open(file, formats=["JPEG"])
        if image.width * image.height > MAX_PIXELS:
            raise InvalidPhoto
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise InvalidPhoto from error
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    image.info.clear()
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue(), image.width, image.height
