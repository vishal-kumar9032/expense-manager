import requests

def convert_currency(amount, base_currency, target_currency):
    if base_currency == target_currency:
        return amount

    try:
        url = f'https://api.exchangerate-api.com/v4/latest/{base_currency}'
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        rate = data.get('rates', {}).get(target_currency)
        if rate:
            return amount * rate
    except requests.RequestException:
        # In a real application, you'd want to handle this more gracefully
        # (e.g., logging, retries, or a fallback).
        pass

    # Return the original amount if conversion fails
    return None