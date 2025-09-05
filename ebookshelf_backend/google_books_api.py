import requests
from dataclasses import dataclass, field

BASE_URL = "https://www.googleapis.com/books/v1/volumes"

print("\n\n\n Google Books API \n\n\n")

@dataclass
class GoogleBook:
    id: str = None
    title: str = None
    authors: list[str] = field(default_factory=list)
    published_date: str = None
    description: str = None
    isbn: str = None # This is the main fix
    language: str = None
    preview_image: str = None

class GoogleBooksAPI:
    @staticmethod
    def search_books(query: str, max_results: int = 10) -> list["GoogleBook"]:
        """
        Searches for a book by title or ISBN.

        Args:
            query (str): The search query (title or ISBN).
            max_results (int): The maximum number of results to return.

        Returns:
            list[GoogleBook]: A list of GoogleBook objects matching the search criteria.
        """

        params = {
            "q": query,
            "maxResults": max_results
        }


        print("Search query:", query)

        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

        books = []
        for item in data.get("items", []):
            volume_info = item.get("volumeInfo", {})
            industry_identifiers = volume_info.get("industryIdentifiers", [])
            isbn = next((id["identifier"] for id in industry_identifiers if id["type"] in ["ISBN_10", "ISBN_13"]), None)

            book = GoogleBook(
                id=item.get("id"),
                title=volume_info.get("title"),
                authors=volume_info.get("authors", []),
                published_date=volume_info.get("publishedDate"),
                description=volume_info.get("description"),
                isbn=isbn,
                language=volume_info.get("language"),
                preview_image=volume_info.get("imageLinks", {}).get("thumbnail")
            )
            books.append(book)
        return books