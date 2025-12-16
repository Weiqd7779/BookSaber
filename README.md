# BOOKslicer

BOOKslicer is a Python utility to split PDF and EPUB files into separate chapters based on their structure. It can output the text content of each chapter and, for PDFs, extract the corresponding pages into separate PDF files.

## Features

- **PDF Support**: Splits by outline (bookmarks) or detects chapter headings in text.
- **EPUB Support**: Splits by document structure or detects headings.
- **Formats**: Outputs plain text (`.txt`) and/or PDF snippets (`.pdf`).
- **Clean Text**: Automatically attempts to clean up whitespace and formatting artifacts.

## Installation

1.  Clone this repository or download the script.
2.  Install the required dependencies:

    ```bash
    pip install -r requirements.txt
    ```

## Usage

Run the script from the command line:

```bash
python bookslicer.py input_file.pdf [options]
```

### Options

- `input_file`: Path to the PDF or EPUB file to process.
- `-o`, `--output-dir`: Specify a custom destination directory for the output chapters.
- `--encoding`: Character encoding for text files (default: utf-8).
- `--layout`: Output structure. `folders` (default) puts each chapter in its own subfolder. `flat` puts all files in one directory.
- `--dry-run`: Parse the file and show what would be done without writing any files.

### Examples

**Process a PDF and organize by folders:**

```bash
python bookslicer.py my_book.pdf
```

**Process an EPUB and save all files in a single folder:**

```bash
python bookslicer.py my_ebook.epub --layout flat
```

## License

MIT License
