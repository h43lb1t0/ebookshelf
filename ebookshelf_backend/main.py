from flask import Flask, jsonify, request, send_file, send_from_directory, url_for
from flask_bcrypt import Bcrypt
from datetime import datetime, date
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, JWTManager
from flask_cors import CORS
from werkzeug.utils import secure_filename
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.book import Book, Base   # import Base so we can create tables
from ebook_metadata import ReadMetadata, WriteMetadata
from google_books_api import GoogleBooksAPI, GoogleBook

import os
import json
import shutil
from typing import Optional

# --- App setup ---
app: Flask = Flask(__name__)
CORS(app)
app.config["JWT_SECRET_KEY"] = "your_jwt_secret_key"
jwt: JWTManager = JWTManager(app)
bcrypt: Bcrypt = Bcrypt(app)

# --- Storage config ---
# Use an absolute path to avoid surprises with working dirs
BASE_UPLOAD_DIR = os.path.abspath("./uploads")  # every book will live in <BASE_UPLOAD_DIR>/<book_id>/

# --- Database setup ---
DATABASE_URL = "sqlite:///books.db"   # replace with your actual DB if needed
engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables if they don’t exist
Base.metadata.create_all(bind=engine)


def _ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def _is_epub(filename: str) -> bool:
    return _ext(filename) == ".epub"


def _is_mobi(filename: str) -> bool:
    return _ext(filename) == ".mobi"


def _final_book_path(book_id: int, original_filename: str) -> str:
    """
    Compute the final path inside the per-book directory.
    We keep the sanitized original filename for clarity.
    """
    book_dir = os.path.join(BASE_UPLOAD_DIR, str(book_id))
    os.makedirs(book_dir, exist_ok=True)
    return os.path.join(book_dir, secure_filename(original_filename))


def _book_cover_path(book_id: int) -> str:
    """
    Where we save the cover image on disk.
    """
    book_dir = os.path.join(BASE_UPLOAD_DIR, str(book_id))
    os.makedirs(book_dir, exist_ok=True)
    return os.path.join(book_dir, "cover.jpg")


@app.route("/api/v1/book/upload", methods=["POST"])
def upload_book():
    """
    Upload a book as form-data (key 'file'), extract metadata, save to DB,
    then move the file into ./uploads/<book_id>/ and record the path(s).
    """
    if 'file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    # Temporarily save upload to a temp location so metadata_reader can parse it
    os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)
    temp_dir = os.path.join(BASE_UPLOAD_DIR, "_tmp")
    os.makedirs(temp_dir, exist_ok=True)

    original_name = secure_filename(file.filename)
    temp_path = os.path.join(temp_dir, original_name)
    file.save(temp_path)

    try:
        # Extract metadata from the temp file
        reader = ReadMetadata()
        metadata = reader.get_metadata_from_file(temp_path) or {}

        db = SessionLocal()
        try:
            new_book = Book(
                title=metadata.get("title"),
                author=metadata.get("author"),
                published_date=metadata.get("published_date"),
                description=metadata.get("description"),
                isbn=metadata.get("isbn"),
                page_count=metadata.get("page_count"),
                categories=metadata.get("categories"),
                language=metadata.get("language"),
                # Keep preview_image field, but we'll serve via route
                preview_image=None,
                epub_file_path=None,
                mobi_file_path=None,
            )
            db.add(new_book)
            db.commit()
            db.refresh(new_book)  # ensures new_book.id is populated

            # Now move the uploaded file into ./uploads/<book_id>/
            final_path = _final_book_path(new_book.id, original_name)
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            shutil.move(temp_path, final_path)

            # Update the appropriate file path field based on extension
            if _is_epub(final_path):
                new_book.epub_file_path = final_path
            elif _is_mobi(final_path):
                new_book.mobi_file_path = final_path

            # Save cover image if we have it
            if metadata.get("cover_image_bytes"):
                cover_path = _book_cover_path(new_book.id)
                with open(cover_path, "wb") as f:
                    f.write(metadata["cover_image_bytes"])
                # store a friendly reference (optional); route will serve it
                new_book.preview_image = "cover.jpg"

            db.commit()
            db.refresh(new_book)

            return jsonify({
                "message": f"File {original_name} uploaded successfully",
                "book_id": new_book.id,
                "preview_url": url_for("get_book_preview", book_id=new_book.id, _external=True)
            }), 200

        except Exception as e:
            db.rollback()
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass
            return jsonify({"error": str(e)}), 500
        finally:
            db.close()

    finally:
        # Best-effort cleanup of temp file if present
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass


@app.route("/api/v1/book/google/<int:book_id>", methods=["GET"])
def get_google_book_api_results(book_id: int):
    """
    Endpoint to get Google Books API results for a specific book.
    """
    db = SessionLocal()
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        def search(b: Book):
            google_books = GoogleBooksAPI()
            results = []
            # First try using ISBN
            if b.isbn:
                results = google_books.search_books(b.isbn)
            # Fallback to title and author if ISBN search gives no results
            if not results:
                if b.title and b.author:
                    search_query = f"{b.title} {b.author}"
                    results = google_books.search_books(search_query)
                elif b.author:
                    results = google_books.search_books(b.author)
            return results

        results = search(book)
        return jsonify(results), 200
    finally:
        db.close()


@app.route("/api/v1/book/details/<int:book_id>", methods=["GET"])
def get_book_details(book_id: int):
    """
    Endpoint to get detailed information about a specific book.
    """
    db = SessionLocal()
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        data = book.to_dict()

        # Add a resolvable URL for the preview image
        data["preview_url"] = url_for("get_book_preview", book_id=book.id, _external=True)
        return jsonify(data), 200
    finally:
        db.close()


@app.route("/api/v1/book/update/<int:book_id>", methods=["PUT"])
def update_book(book_id: int):
    """
    Update selected fields of a book.
    Ensures published_date (if present) is a proper datetime.
    """
    db = SessionLocal()
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        data = request.get_json() or {}

        writer = WriteMetadata()

        # Parse/normalize fields that need special handling
        if "published_date" in data:
            try:
                data["published_date"] = writer.parse_published_date(data["published_date"])
            except ValueError as ve:
                return jsonify({"error": str(ve)}), 400

        # Optional: normalize categories if sent as JSON string
        if "categories" in data and isinstance(data["categories"], str):
            try:
                data["categories"] = json.loads(data["categories"])
            except Exception:
                pass

        # Only set attributes that actually exist on the model
        updatable_fields = {
            "title", "author", "published_date", "description", "isbn",
            "page_count", "categories", "language", "preview_image",
            "is_part_of_series", "series_name", "series_position",
            "epub_file_path", "mobi_file_path"
        }

        for key, value in data.items():
            if key in updatable_fields:
                setattr(book, key, value)

        db.commit()
        db.refresh(book)

        payload = book.to_dict()
        payload["preview_url"] = url_for("get_book_preview", book_id=book.id, _external=True)
        return jsonify(payload), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@app.route("/api/v1/book/get_all", methods=["GET"])
def get_all_books():
    """
    Endpoint to get all books (id, title, author, preview images) from the database.
    Returns a resolvable preview_url instead of a filesystem path.
    """
    db = SessionLocal()
    try:
        books = db.query(Book).all()
        return jsonify([{
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "preview_url": url_for("get_book_preview", book_id=book.id, _external=True),
        } for book in books]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/v1/book/download/<int:book_id>', methods=['GET'])
def download_book(book_id: int):
    """
    Download a specific book file in a specific format.
    Query param: ?format=epub|mobi
    """
    fmt = request.args.get('format')
    if fmt not in ('epub', 'mobi'):
        return jsonify({"error": "Invalid or missing format parameter. Use 'epub' or 'mobi'."}), 400

    db = SessionLocal()
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        file_path: Optional[str]
        if fmt == 'epub':
            file_path = book.epub_file_path
        else:
            file_path = book.mobi_file_path

        if not file_path:
            return jsonify({"error": f"No {fmt.upper()} file available for this book."}), 404

        if not os.path.isfile(file_path):
            return jsonify({"error": "Stored file path does not exist on disk."}), 404

        # as_attachment=True here makes sense for downloads
        return send_file(file_path, as_attachment=True)
    finally:
        db.close()


@app.route("/api/v1/book/preview/<int:book_id>", methods=["GET"])
def get_book_preview(book_id: int):
    """
    Serve the cover image for a book as an inline image.
    Frontend can use <img src="/api/v1/book/preview/<id>" />
    """
    cover_path = _book_cover_path(book_id)
    if not os.path.isfile(cover_path):
        # You can return a placeholder image or 404.
        return jsonify({"error": "No preview image for this book."}), 404

    # Let Flask infer mimetype (will be image/jpeg for .jpg)
    # as_attachment=False ensures the browser displays it inline.
    return send_file(cover_path, as_attachment=False)



if __name__ == "__main__":
    # Ensure base upload dir exists at startup
    os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)
    # Bind to 0.0.0.0 if running in docker; default is fine otherwise
    app.run(debug=True)
