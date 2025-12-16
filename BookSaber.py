import argparse
import logging
import re
import sys
import unicodedata
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple

try:
    from pypdf import PdfReader, PdfWriter
    import ebooklib
    from ebooklib import epub
except ImportError as e:
    sys.exit(f"Error: Missing dependency. {e}\nPlease install via: pip install -r requirements.txt")

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


@dataclass
class ChapterSegment:
    title: str
    text: str
    html_content: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._parts: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in {"p", "br", "div", "h1", "h2", "h3", "li"}:
            self._parts.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag == "br":
            self._parts.append("\n")

    def handle_data(self, data):
        self._parts.append(data)

    def get_text(self) -> str:
        text = "".join(self._parts)
        text = unicodedata.normalize("NFKC", text)
        text = re.sub(r"\n\s*\n", "\n\n", text)
        return text.strip()


def sanitize_filename(name: str) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    name = re.sub(r"[^a-zA-Z0-9\-_]", "-", name)
    return re.sub(r"-+", "-", name).strip("-") or "chapter"


def get_unique_path(base_path: Path) -> Path:
    if not base_path.exists():
        return base_path
    stem = base_path.stem
    suffix = base_path.suffix
    parent = base_path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def parse_pdf_outline(reader: PdfReader) -> List[Tuple[int, str]]:
    stops = []
    
    def _walk(lines):
        for item in lines:
            if isinstance(item, list):
                _walk(item)
            else:
                try:
                    page_idx = reader.get_destination_page_number(item)
                    title = item.title or f"Page {page_idx + 1}"
                    stops.append((page_idx, title))
                except Exception:
                    pass  

    if reader.outline:
        _walk(reader.outline)
    
    stops.sort(key=lambda x: x[0])
    
    unique_stops = []
    seen = set()
    for p, t in stops:
        if p not in seen:
            unique_stops.append((p, t))
            seen.add(p)
            
    return unique_stops


def extract_from_pdf(path: Path) -> List[ChapterSegment]:
    reader = PdfReader(str(path))
    total_pages = len(reader.pages)
    outline = parse_pdf_outline(reader)

    if not outline:
        logger.warning("No outline found in PDF. Treating as single chapter.")
        outline = [(0, path.stem)]

    segments = []
    for i, (start, title) in enumerate(outline):
        end = outline[i + 1][0] if i + 1 < len(outline) else total_pages
        if start >= end:
            continue
            
        text_parts = []
        for p in range(start, end):
            try:
                page_text = reader.pages[p].extract_text()
                if page_text:
                    text_parts.append(page_text)
            except Exception:
                pass
        
        segments.append(ChapterSegment(
            title=title,
            text="\n\n".join(text_parts),
            start_page=start,
            end_page=end
        ))
        
    return segments


def extract_from_epub(path: Path) -> List[ChapterSegment]:
    book = epub.read_epub(str(path))
    segments = []
    
    idx = 1
    for item in book.get_items():
        if item.get_type() == ebooklib.ITEM_DOCUMENT:
            content = item.get_content()
            try:
                html = content.decode("utf-8")
            except UnicodeDecodeError:
                html = content.decode("utf-8", errors="ignore")
                
            parser = TextExtractor()
            parser.feed(html)
            text = parser.get_text()
            
            lines = text.splitlines()
            title = lines[0][:50] if lines else item.file_name
            if len(title) < 3: 
                title = f"Section {idx}"
            
            segments.append(ChapterSegment(
                title=title,
                text=text,
                html_content=html
            ))
            idx += 1
            
    return segments


def create_mini_epub(title: str, content: str, output_path: Path):
    content = re.sub(r"<\?xml.*?\?>", "", content, count=1).strip()
    content = re.sub(r"<!DOCTYPE.*?>", "", content, count=1, flags=re.DOTALL).strip()
    
    book = epub.EpubBook()
    book.set_identifier(str(output_path.stem))
    book.set_title(title)
    book.set_language('en')

    c1 = epub.EpubHtml(title=title, file_name='chapter.xhtml', lang='en')
    c1.content = content
    book.add_item(c1)

    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    book.spine = ['nav', c1]

    epub.write_epub(str(output_path), book, {})


def save_segments(segments: List[ChapterSegment], output_dir: Path, source_pdf: Optional[Path] = None, layout: str = "folders"):
    if not output_dir.exists():
        output_dir.mkdir(parents=True)

    reader = PdfReader(str(source_pdf)) if source_pdf else None

    for i, seg in enumerate(segments, 1):
        safe_title = sanitize_filename(seg.title)
        prefix = f"{i:03d}"
        
        if layout == "folders":
            chapter_dir = output_dir / f"{prefix}_{safe_title}"
            chapter_dir.mkdir(exist_ok=True)
            base_path = chapter_dir / safe_title
        else:
            base_path = output_dir / f"{prefix}_{safe_title}"

        # Write Text
        text_file = base_path.with_suffix(".txt")
        if layout == "flat":
             text_file = get_unique_path(text_file)
             
        logger.info(f"Writing: {text_file.name}")
        text_file.write_text(seg.text, encoding="utf-8")

        if reader and seg.start_page is not None and seg.end_page is not None:
            pdf_file = text_file.with_suffix(".pdf")
            writer = PdfWriter()
            for p in range(seg.start_page, seg.end_page):
                writer.add_page(reader.pages[p])
            
            with open(pdf_file, "wb") as f:
                writer.write(f)

        if seg.html_content and len(seg.html_content.strip()) > 0:
            epub_file = text_file.with_suffix(".epub")
            try:
                create_mini_epub(seg.title, seg.html_content, epub_file)
            except Exception as e:
                logger.warning(f"Failed to create EPUB for {seg.title}: {e}")


def main():
    parser = argparse.ArgumentParser(description="Split PDF/EPUB books into chapters.")
    parser.add_argument("input_file", type=Path, help="Input file path (PDF or EPUB)")
    parser.add_argument("-o", "--output-dir", type=Path, help="Output directory")
    parser.add_argument("--layout", choices=["folders", "flat"], default="folders", help="Output file structure")
    args = parser.parse_args()

    input_path = args.input_file.absolute()
    if not input_path.exists():
        sys.exit(f"Error: File not found: {input_path}")

    if args.output_dir:
        dest = args.output_dir
    else:
        dest = input_path.parent / f"{input_path.stem}_divided"
    
    logger.info(f"Processing: {input_path.name}")
    logger.info(f"Output to:  {dest}")

    suffix = input_path.suffix.lower()
    
    try:
        if suffix == ".pdf":
            segments = extract_from_pdf(input_path)
            save_segments(segments, dest, source_pdf=input_path, layout=args.layout)
        elif suffix == ".epub":
            segments = extract_from_epub(input_path)
            save_segments(segments, dest, layout=args.layout)
        else:
            sys.exit("Error: Unsupported format. Only .pdf and .epub are supported.")
            
        logger.info("Done.")
        
    except Exception as e:
        logger.error(f"An error occurred: {e}", exc_info=False)
        sys.exit(1)


if __name__ == "__main__":
    main()
