from sqlalchemy import create_engine, Column, String, Integer, DateTime, Boolean, JSON
from sqlalchemy.orm import sessionmaker, declarative_base
import datetime

# Erstellt eine Base-Klasse für die deklarative Zuordnung.
# Ersetze 'sqlite:///books.db' durch deine Datenbank-URL.

Base = declarative_base()


class Book(Base):
    """
    SQLAlchemy-Modell für Bücher, basierend auf der Google Books API.
    """
    __tablename__ = 'books'

    # book metadata
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=True)
    author = Column(String, nullable=True)
    published_date = Column(DateTime, nullable=True)
    description = Column(String, nullable=True)
    isbn = Column(String, nullable=True)
    page_count = Column(Integer, nullable=True)
    categories = Column(JSON, nullable=True)
    language = Column(String, nullable=True)

    is_part_of_series = Column(Boolean, default=False)
    series_name = Column(String, nullable=True)
    series_position = Column(Integer, nullable=True)

    # file paths
    preview_image = Column(String, nullable=True)

    epub_file_path = Column(String, nullable=True)
    mobi_file_path = Column(String, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "published_date": self.published_date,
            "description": self.description,
            "isbn": self.isbn,
            "page_count": self.page_count,
            "categories": self.categories,
            "language": self.language,
            "is_part_of_series": self.is_part_of_series,
            "series_name": self.series_name,
            "series_position": self.series_position,
            "preview_image": self.preview_image,
            "epub_file_path": self.epub_file_path,
            "mobi_file_path": self.mobi_file_path,
        }

