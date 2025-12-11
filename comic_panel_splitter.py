# pylint: disable=too-many-locals, too-many-branches

"""This program detects comic panels and splits them into separate files."""

import os
import os.path
import sys

import numpy as np
import scipy
import skimage

from PIL import Image, ImageDraw


GENERATE_ANALYSIS = False


class Rect:
    """Rectangle defined by the upper-left corner (x1, y2) and bottom-right corner (x2, y2)."""

    x1: int
    y1: int
    x2: int
    y2: int

    def __init__(self, x1, y1, x2, y2):
        """Constructor."""
        self.x1 = min(x1, x2)
        self.y1 = min(y1, y2)
        self.x2 = max(x1, x2)
        self.y2 = max(y1, y2)

    def as_list(self) -> list[int]:
        """Returns the rect as a list: [x1, y1, x2, y2]."""
        return [self.x1, self.y1, self.x2, self.y2]

    def get_area(self) -> int:
        """Returns the area of the rectangle."""
        return (self.x2 - self.x1) * (self.y2 - self.y1)

    def overlaps(self, other) -> bool:
        """Returns whether or not this rectangle overlaps another rectangle."""
        return (
            self.x1 < other.x2
            and self.x2 > other.x1
            and self.y1 < other.y2
            and self.y2 > other.y1
        )

    def merge(self, other):
        """Merge another rectangle into this one."""
        self.x1 = min(self.x1, other.x1)
        self.y1 = min(self.y1, other.y1)
        self.x2 = max(self.x2, other.x2)
        self.y2 = max(self.y2, other.y2)

    def __str__(self) -> str:
        return str(self.as_list())


def print_help():
    """Prints help text."""
    print(f"""\
Usage: {sys.argv[0]} IMAGE... [-o output_directory]\
""")


def get_nonexistent_files(files: list[str]) -> list[str]:
    """Accepts list of file paths and returns those that don't exist."""
    nonexistent_files: list[str] = []

    for file in files:
        # Ensure that the file exists
        if not os.path.isfile(file):
            nonexistent_files.append(file)

    return nonexistent_files


def split_panels(file_path: str, output_directory: str):
    """Detect the panels in an image and output a file for each panel in that image."""

    # https://maxhalford.github.io/blog/comic-book-panel-segmentation/

    [_head, tail] = os.path.split(file_path)
    output_path = os.path.join(output_directory, tail)

    im = Image.open(file_path)

    if im.mode in ["1", "P"]:  # Black-and-white and palette
        im_grayscale = np.array(im.copy().convert("L"))
    elif im.mode == "L":  # Grayscale
        im_grayscale = np.array(im)
    else:
        # Convert to grayscale
        im_grayscale = skimage.color.rgb2gray(im)

    # Detect edges
    im_edges = skimage.feature.canny(im_grayscale)

    # Thicken lines
    im_edges = skimage.morphology.dilation(skimage.morphology.dilation(im_edges))

    # Fill in holes
    im_filled_panels = scipy.ndimage.binary_fill_holes(im_edges)

    # Detect contiguous regions
    im_labels = skimage.measure.label(im_filled_panels)
    regions = skimage.measure.regionprops(im_labels)

    rects: list[Rect] = []

    for region in regions:
        bbox = region.bbox

        # bbox: (min_row, min_col, max_row, max_col)
        # Rect: (x1, y1, x2, y2)
        rects.append(Rect(bbox[1], bbox[0], bbox[3], bbox[2]))

    # Merge overlapping rects to determine panels
    panels: list[Rect] = []

    if GENERATE_ANALYSIS:
        im_analysis = Image.new("RGB", im.size, color="white")
        draw_analysis = ImageDraw.Draw(im_analysis)

    for rect in rects:
        # Does this rect overlap with any existing panels?
        for panel in panels:
            if panel.overlaps(rect):
                panel.merge(rect)

                if GENERATE_ANALYSIS:
                    draw_analysis.rectangle(rect.as_list(), outline="red")
                break
        else:
            # No overlap with any existing panels
            panels.append(rect)

            if GENERATE_ANALYSIS:
                draw_analysis.rectangle(rect.as_list(), outline="green")

    if GENERATE_ANALYSIS:
        analysis_output = output_path + "_overlap_analysis.png"
        im_analysis.save(analysis_output)

    # Remove panels that are smaller than 0.1% of the image
    area_threshold = im.width * im.height * 0.001
    panels = [panel for panel in panels if panel.get_area() > area_threshold]

    # Color each panel

    # Create a blank image
    im_panel_numbers = np.zeros_like(im_labels)

    # Label each pixel with the number of each panel, starting with 1
    for i, panel in enumerate(panels, start=1):
        im_panel_numbers[panel.y1 : panel.y2, panel.x1 : panel.x2] = i

    # Convert panel numbers to colors
    im_panels_colored = np.uint8(
        skimage.color.label2rgb(im_panel_numbers, bg_label=0) * 255
    )

    if GENERATE_ANALYSIS:
        im_out = Image.fromarray(im_panels_colored)
        im_out.save(output_path)

    # Save each panel as its own page
    (path_before_ext, ext) = os.path.splitext(output_path)

    for i, panel in enumerate(panels, start=1):
        page_output_path = f"{path_before_ext}_{i:03d}{ext}"

        # Create mask
        im_mask = Image.new("1", size=(im.width, im.height), color=0)

        draw_mask = ImageDraw.Draw(im_mask)
        draw_mask.rectangle(panel.as_list(), fill=1)

        im_panel_page = Image.new("RGB", size=(im.width, im.height), color="white")

        im_panel_page.paste(im, mask=im_mask)

        im_panel_page.save(page_output_path)


def main():
    """Main function."""
    files_to_process = []
    output_directory = "output"

    getting_output_dir = False
    got_output_dir = False
    for i in range(1, len(sys.argv)):
        if got_output_dir:
            # No more arguments will be accepted
            print_help()
            sys.exit(1)

        if sys.argv[i] == "-o":
            if getting_output_dir:
                # Already got output directory
                print_help()
                sys.exit(1)
            getting_output_dir = True
            continue

        if getting_output_dir:
            getting_output_dir = False
            output_directory = sys.argv[i]
            got_output_dir = True
            continue

        files_to_process.append(sys.argv[i])

    if getting_output_dir:
        # -o specified, but no directory given
        print_help()
        sys.exit(1)

    if len(files_to_process) == 0:
        # No filenames were specified
        print_help()
        sys.exit(1)

    print(
        f"Processing {len(files_to_process)} files; "
        f"output directory: <{output_directory}>"
    )

    os.makedirs(output_directory, exist_ok=True)

    nonexistent_files = get_nonexistent_files(files_to_process)

    if len(nonexistent_files) > 0:
        print(f"Error: Files don't exist: {', '.join(nonexistent_files)}")
        sys.exit(1)

    for file_path in files_to_process:
        split_panels(file_path, output_directory)


if __name__ == "__main__":
    main()
