from typing import Any, Dict, Optional
from ebooklib import epub, ITEM_COVER
from datetime import date, datetime
from stdnum import isbn

class ReadMetadata:

    def _safe_get_metadata(self,book: epub.EpubBook, name: str, default: Optional[Any] = None) -> Optional[str]:
        """Safely extract the first metadata value if it exists, otherwise return default."""
        values = book.get_metadata("DC", name)
        if values and values[0]:
            return values[0][0]
        return default

    def get_cover_image(self, book: epub.EpubBook) -> Optional[bytes]:
        """Extract the cover image from the EPUB book."""
        for item in book.get_items_of_type(ITEM_COVER):
            if isinstance(item, epub.EpubCover):
                return item.get_content()
        return None

    def get_metadata_from_file(self, file: str) -> Dict[str, Any]:
        book = epub.read_epub(file)

        _title = self._safe_get_metadata(book, "title")
        _author = self._safe_get_metadata(book, "creator")
        _published_date = self._safe_get_metadata(book, "date")
        _description = self._safe_get_metadata(book, "description")
        _isbn = self._safe_get_metadata(book, "identifier")
        _language = self._safe_get_metadata(book, "language")
        _cover_image = self.get_cover_image(book)

        # Normalize date if possible
        if isinstance(_published_date, str) and _published_date:
            try:
                _published_date = datetime.strptime(_published_date, "%Y-%m-%d").date()
            except ValueError:
                _published_date = None

        if not isbn.is_valid(_isbn):
            _isbn = None

        return {
            "title": _title,
            "author": _author,
            "published_date": _published_date,
            "description": _description,
            "isbn": _isbn,
            "language": _language,
            "cover_image_bytes": _cover_image,
        }

class WriteMetadata:
      
      def parse_published_date(self, value):
        """
        Accepts many shapes:
        - datetime/date (returns datetime)
        - 'YYYY', 'YYYY-MM', 'YYYY-MM-DD'
        - ISO strings like 'YYYY-MM-DDTHH:MM:SS', with/without 'Z'
        Returns datetime or None if input is falsy.
        Raises ValueError if string provided but cannot be parsed.
        """
        if value in (None, "", "null"):
            return None

        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime(value.year, value.month, value.day)

        if not isinstance(value, str):
            raise ValueError("published_date must be a string or datetime/date")

        raw = value.strip()

        # Normalize common ISO variants
        if raw.endswith("Z"):
            raw = raw[:-1]  # remove trailing Z; SQLite stores naive datetimes

        # If full ISO with T
        try:
            # datetime.fromisoformat handles 'YYYY-MM-DD' and 'YYYY-MM-DDTHH:MM:SS(.ffffff)'
            return datetime.fromisoformat(raw)
        except Exception:
            pass

        # Try explicit formats
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                dt = datetime.strptime(raw, fmt)
                # Fill missing month/day with 1 for year or year-month inputs
                if fmt == "%Y":
                    return datetime(dt.year, 1, 1)
                if fmt == "%Y-%m":
                    return datetime(dt.year, dt.month, 1)
                return dt
            except Exception:
                continue

        # Last resort: replace 'T' with space and try again
        try:
            return datetime.fromisoformat(raw.replace("T", " "))
        except Exception:
            raise ValueError(f"Could not parse published_date: {value!r}")


      def set_metadata(self, file: str, metadata: Dict[str, Any]):
        """
        Writes metadata to the EPUB book.

        Not yet implemented because the editing functionality of the ebooklib library not like how I want it to be.

        Args:
            metadata (Dict[str, Any]): A dictionary of metadata fields to write.
        """

        raise NotImplementedError("set_metadata is not implemented")