from ebooklib import epub, ITEM_COVER

book = epub.read_epub('uploads/1/Machtubernahme_Was_passiert_wenn_Rechtsextremisten_regieren_-_Eine_Anleitung_zum_Widerstand_Arne_Semsrott_Z-Library.epub')

for image in book.get_items_of_type(ITEM_COVER):
    print(type(image))

    if isinstance(image, epub.EpubCover):
        with open('cover.jpg', 'wb') as f:
            f.write(image.get_content())