import logging
import os
from pathlib import Path

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
logging.basicConfig(level=logging.INFO)

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

pipeline_options = PdfPipelineOptions()
pipeline_options.do_ocr = False  # Skips slow OCR on normal text PDFs
pipeline_options.do_table_structure = True

converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
    }
)

pdf_files = [
    "Data_Engineering.pdf",
    "Data_Lakehouse.pdf",
    "Data_Warehouse.pdf",
]

output_dir = Path("md_output")
output_dir.mkdir(exist_ok=True)

for pdf in pdf_files:
    pdf_path = Path(pdf)
    print(f"Converting {pdf_path.name}...")

    result = converter.convert(pdf_path)
    markdown_text = result.document.export_to_markdown()

    out_file = output_dir / f"{pdf_path.stem}.md"
    out_file.write_text(markdown_text, encoding="utf-8")
    print(f"Saved -> {out_file}")

print("Done!")