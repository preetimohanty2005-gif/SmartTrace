
import pymupdf


def extract_text_from_pdf(file_path):

    extracted_text = ""

    with pymupdf.open(file_path) as pdf:

        for page in pdf:
            extracted_text += page.get_text()

    return extracted_text
