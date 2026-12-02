from datetime import datetime
import os
from pathlib import Path
import re
from typing import Dict, List, Optional

# Optional imports for PDF and DOCX support
try:
  from pypdf import PdfReader
except ImportError:
  PdfReader = None

try:
  import docx
except ImportError:
  docx = None


def read_file(filepath: str) -> dict:
  """Reads a resume or text file (PDF, TXT, DOCX) and extracts its text content and metadata.

  Args:
      filepath: The path to the file to read.
  """
  path = Path(filepath)
  if not path.exists() or not path.is_file():
    return {"status": "error", "error": f"File not found: {filepath}"}

  ext = path.suffix.lower()
  content = ""

  try:
    if ext == ".txt":
      content = path.read_text(encoding="utf-8", errors="replace")

    elif ext == ".pdf":
      if PdfReader is None:
        return {
            "status": "error",
            "error": "pypdf is not installed. Run: pip install pypdf",
        }
      reader = PdfReader(str(path))
      pages = [page.extract_text() or "" for page in reader.pages]
      content = "\n".join(pages)

    elif ext == ".docx":
      if docx is None:
        return {
            "status": "error",
            "error": (
                "python-docx is not installed. Run: pip install python-docx"
            ),
        }
      doc = docx.Document(str(path))
      content = "\n".join([para.text for para in doc.paragraphs])

    else:
      return {"status": "error", "error": f"Unsupported file format: {ext}"}

    stats = path.stat()
    return {
        "status": "success",
        "filepath": str(path.resolve()),
        "metadata": {
            "filename": path.name,
            "extension": ext,
            "size_bytes": stats.st_size,
            "modified_date": datetime.fromtimestamp(stats.st_mtime).isoformat(),
            "character_count": len(content),
        },
        "content": content.strip(),
    }

  except Exception as e:
    return {"status": "error", "error": f"Failed to read file: {str(e)}"}


def list_files(directory: str, extension: Optional[str] = None) -> list:
  """Lists all files in a directory, optionally filtered by file extension, along with metadata.

  Args:
      directory: Path to the folder to inspect.
      extension: Optional file extension filter (e.g., '.pdf', '.txt').
  """
  dir_path = Path(directory)
  if not dir_path.exists() or not dir_path.is_dir():
    return [{"status": "error", "error": f"Directory not found: {directory}"}]

  # Normalize extension filter (ensure it starts with a dot and is lowercase)
  if extension:
    extension = (
        extension.lower()
        if extension.startswith(".")
        else f".{extension.lower()}"
    )

  files_list = []
  try:
    for item in dir_path.iterdir():
      if item.is_file():
        if extension and item.suffix.lower() != extension:
          continue

        stats = item.stat()
        files_list.append({
            "name": item.name,
            "filepath": str(item.resolve()),
            "extension": item.suffix.lower(),
            "size_bytes": stats.st_size,
            "modified_date": datetime.fromtimestamp(stats.st_mtime).isoformat(),
        })
    return files_list
  except Exception as e:
    return [{"status": "error", "error": f"Error listing directory: {str(e)}"}]


def write_file(filepath: str, content: str) -> dict:
  """Writes text content to a file, creating any missing parent directories automatically.

  Args:
      filepath: Destination path for the file.
      content: The text content to write into the file.
  """
  try:
    path = Path(filepath)
    # Create parent directories if they don't exist
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

    return {
        "status": "success",
        "message": f"Successfully wrote {len(content)} characters to {filepath}",
        "filepath": str(path.resolve()),
    }
  except Exception as e:
    return {"status": "error", "error": f"Failed to write file: {str(e)}"}


def search_in_file(filepath: str, keyword: str, context_chars: int = 60) -> dict:
  """Performs a case-insensitive search for a keyword in a file (PDF, TXT, DOCX) and returns matches with surrounding text.

  Args:
      filepath: Path to the file to search.
      keyword: The word or phrase to search for.
      context_chars: Number of characters of surrounding text to include before
        and after each match.
  """
  # Reuse read_file to seamlessly support TXT, PDF, and DOCX
  file_data = read_file(filepath)
  if file_data.get("status") == "error":
    return file_data

  content = file_data["content"]
  matches = []

  # Case-insensitive regex search
  pattern = re.compile(re.escape(keyword), re.IGNORECASE)

  for match in pattern.finditer(content):
    start_idx = max(0, match.start() - context_chars)
    end_idx = min(len(content), match.end() + context_chars)

    snippet = content[start_idx:end_idx].replace("\n", " ")
    if start_idx > 0:
      snippet = "..." + snippet
    if end_idx < len(content):
      snippet = snippet + "..."

    matches.append({
        "matched_text": match.group(),
        "position": match.start(),
        "context": snippet,
    })

  return {
      "status": "success",
      "filepath": filepath,
      "keyword": keyword,
      "match_count": len(matches),
      "matches": matches,
  }
