"""This program detects comic panels and splits them into separate files."""

import os.path
import sys

# from PIL import Image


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
        if not os.path.exists(file):
            nonexistent_files.append(file)

    return nonexistent_files


def main():
    """Main function."""
    files_to_process = []
    output_directory = ""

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

    nonexistent_files = get_nonexistent_files(files_to_process)

    if len(nonexistent_files) > 0:
        print(f"Error: Files don't exist: {', '.join(nonexistent_files)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
