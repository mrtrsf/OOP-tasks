import os
import io
import cairosvg
from PIL import Image
import warnings

# 20 GB pixel-memory budget (approximate RGBA memory)
MAX_PIXELS = (20 * 1024**3) // 4

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

warnings.simplefilter(
    "ignore",
    Image.DecompressionBombWarning
)
# Automatically detect the folder containing this script
SOURCE_FOLDER = os.path.dirname(os.path.abspath(__file__))

# Output folder
OUTPUT_FOLDER = os.path.join(SOURCE_FOLDER, "PNG_Converted")

# Quality multiplier
SCALE = 8


def convert_svg_to_png(svg_path, output_path):
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        png_data = cairosvg.svg2png(
            url=svg_path,
            scale=SCALE
        )

        image = Image.open(io.BytesIO(png_data))
        image.save(
            output_path,
            format="PNG",
            optimize=True,
            compress_level=9
        )

        print(f"[SUCCESS] {svg_path}")

    except Exception as e:
        print(f"[ERROR] {svg_path}: {e}")


def main():
    converted = 0
    failed = 0

    for root, dirs, files in os.walk(SOURCE_FOLDER):

        # Avoid scanning the output folder
        dirs[:] = [
            d for d in dirs
            if os.path.join(root, d) != OUTPUT_FOLDER
        ]

        for file in files:
            if file.lower().endswith(".svg"):

                svg_path = os.path.join(root, file)

                relative_folder = os.path.relpath(
                    root, SOURCE_FOLDER
                )

                output_dir = os.path.join(
                    OUTPUT_FOLDER, relative_folder
                )

                output_name = os.path.splitext(file)[0] + ".png"
                output_path = os.path.join(
                    output_dir, output_name
                )

                if convert_svg_to_png(svg_path, output_path):
                    converted += 1
                else:
                    failed += 1

    print("\n========== COMPLETED ==========")
    print(f"Converted: {converted}")
    print(f"Failed: {failed}")
    print(f"Output: {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
