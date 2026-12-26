
import uuid
import warnings

from pathlib import Path

from flask import current_app

from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

MAX_PHOTO_SIZE = 2 * 1024 * 1024

MAX_IMAGE_PIXELS = 20_000_000


def save_profile_photo(file):

    # Profile photo is optional
    if not file or not file.filename:
        return None, None

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return None, "Only JPG, JPEG and PNG images are allowed."

    # Check file size
    file.stream.seek(0, 2)
    file_size = file.stream.tell()
    file.stream.seek(0)

    if file_size > MAX_PHOTO_SIZE:
        return None, "Profile photo must be smaller than 2 MB."

    if file_size == 0:
        return None, "The uploaded image is empty."

    destination = None

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(file.stream) as image:

                # Verify actual image format
                if image.format not in {"JPEG", "PNG"}:
                    return None, "Invalid image format."

                if image.width * image.height > MAX_IMAGE_PIXELS:
                    return None, "Image dimensions are too large."

                image.verify()

            file.stream.seek(0)

            with Image.open(file.stream) as image:

                image = ImageOps.exif_transpose(image)

                image = image.convert("RGB")

                # Resize while maintaining aspect ratio
                image.thumbnail((500, 500))

                # Create a unique filename
                filename = uuid.uuid4().hex + ".jpg"

                upload_folder = (
                    Path(current_app.instance_path)
                    / "uploads"
                    / "profiles"
                )

                upload_folder.mkdir(
                    parents=True,
                    exist_ok=True
                )

                destination = upload_folder / filename

                # Save the processed image
                image.save(
                    destination,
                    format="JPEG",
                    quality=85
                )

        return filename, None

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning
    ):

        if destination is not None:
            destination.unlink(missing_ok=True)

        return None, "Unable to process the uploaded image."


def delete_profile_photo(filename):

    if not filename:
        return

    if Path(filename).name != filename:
        return

    photo_path = (
        Path(current_app.instance_path)
        / "uploads"
        / "profiles"
        / filename
    )

    if photo_path.is_file():
        photo_path.unlink()


def save_event_image(file):
    # Reuse sanitized image processor. Move the generated image to the public image directory.
    filename, error = save_profile_photo(file)
    if error or not filename:
        return None, error
    src = Path(current_app.instance_path) / "uploads" / "profiles" / filename
    dest = Path(current_app.static_folder) / "uploads" / "events"
    dest.mkdir(parents=True,exist_ok=True)
    src.replace(dest / filename)
    return "uploads/events/" + filename, None

def delete_event_image(filename):
    if filename and filename.startswith("uploads/events/") and Path(filename).name.endswith(".jpg"):
        path = Path(current_app.static_folder) / "uploads" / "events" / Path(filename).name
        path.unlink(missing_ok=True)
