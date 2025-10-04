import pytesseract
from PIL import Image
import re

def process_receipt(image_file):
    """
    Processes an uploaded receipt image to extract text and parse key information.
    """
    try:
        image = Image.open(image_file)
        text = pytesseract.image_to_string(image)

        # Simple parsing logic (can be significantly improved)
        amount = _find_amount(text)
        date = _find_date(text)

        return {
            'text': text,
            'amount': amount,
            'date': date,
        }
    except Exception as e:
        # Handle exceptions (e.g., invalid image format)
        print(f"Error processing receipt: {e}")
        return None

def _find_amount(text):
    """
    A simple regex to find the most likely total amount in the receipt text.
    Looks for a decimal number, often preceded by "Total" or similar keywords.
    """
    # This regex looks for amounts with two decimal places, possibly with a leading currency symbol.
    # It's a very basic example and would need to be much more robust for a real application.
    match = re.search(r'[\$€£]?\s*(\d+\.\d{2})', text)
    if match:
        return match.group(1)
    return None

def _find_date(text):
    """
    A simple regex to find a date in YYYY-MM-DD, MM/DD/YYYY, or DD/MM/YYYY format.
    """
    # This regex is an example and would need to be more comprehensive for production use.
    match = re.search(r'(\d{4}-\d{2}-\d{2})|(\d{2}/\d{2}/\d{4})', text)
    if match:
        return match.group(0)
    return None