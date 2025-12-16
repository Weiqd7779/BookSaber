# BookSaber

Need to slice your book into chapters? Trust Saber to make the cut.

## Features

- **PDF**: Split by outline/headings to PDF (`.pdf`) and text (`.txt`).
- **EPUB**: Splits by outline/headings to PDF (`.pdf`) and text (`.txt`).

## Installation

1.  Clone this repository or download the script.
2.  Install the required dependencies:

    ```bash
    pip install -r requirements.txt
    ```

## Usage

Run the script from the command line:

```bash
python BookSaber.py <input_file> [options]
```

### Options

- `input_file`: Path to the PDF or EPUB file to process.
- `-o`, `--output-dir`: Specify a custom destination directory for the output chapters.
- `--layout`: Output structure. `folders` (default) puts each chapter in its own subfolder. `flat` puts all files in one directory.

### Examples

**Process a PDF and organize by folders:**

```bash
python BookSaber.py my_book.pdf
```

**Process an EPUB and save all files in a single folder:**

```bash
python BookSaber.py my_ebook.epub --layout flat
```
