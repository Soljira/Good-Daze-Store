"""Turn whatever the client uploads into a web-friendly product photo."""
import uuid
from io import BytesIO

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024   # 5 MB as uploaded
MAX_PIXELS = 50_000_000              # reject absurdly large pictures before decoding them
MAX_DIMENSION = 1600                 # longest side after resizing
WEBP_QUALITY = 85
ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP', 'GIF'}


def process_product_image(upload):
    """
    Validate and re-encode an uploaded photo: upright (EXIF rotation applied), at most 1600 px on the
    longest side, saved as WebP under a random file name. Phone photos of 4-8 MB become ~100-300 KB,
    so pages load fast and the disk lasts. Raises ValidationError for anything that isn't a real image.
    """
    invalid = ValidationError('That file is not a valid image.', code='invalid_image')
    try:
        upload.seek(0)
        image = Image.open(upload)
        if image.format not in ALLOWED_FORMATS:
            raise ValidationError('Please upload a JPG, PNG, WebP or GIF image.', code='bad_format')
        width, height = image.size
        if width * height > MAX_PIXELS:
            raise ValidationError('That picture is too large (too many pixels). Please resize it and try again.',
                                  code='too_many_pixels')
        if image.format == 'JPEG':
            image.draft('RGB', (MAX_DIMENSION * 2, MAX_DIMENSION * 2))  # decode big JPEGs at lower cost
        image = ImageOps.exif_transpose(image)  # also decodes the pixels; corrupt files fail here
        image.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)
        has_alpha = image.mode in ('RGBA', 'LA') or (image.mode == 'P' and 'transparency' in image.info)
        image = image.convert('RGBA' if has_alpha else 'RGB')
        buffer = BytesIO()
        image.save(buffer, 'WEBP', quality=WEBP_QUALITY, method=4)
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise invalid
    size = buffer.tell()
    buffer.seek(0)
    return InMemoryUploadedFile(buffer, 'image', f'{uuid.uuid4().hex}.webp', 'image/webp', size, None)
