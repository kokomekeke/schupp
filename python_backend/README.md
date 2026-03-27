## Build
~~~bash
python -m pip install -U build  
python -m build
~~~

## függőségek telepítése
python_backend mappában
pip install -e .

## Érdemes linxon venv-ből indítani (Windowson a pycharm ezt megoldja linuxon vscode-ot használok)
source .venv/bin/activate

## Futtatás
~~~bash
uvicorn quote_backend.api:app
~~~
Debug mode:
~~~bash
PYTHONPATH=src uvicorn quote_backend.api:app --reload --log-level debug
~~~

## elérés
> http://127.0.0.1:8000/docs

a /v1/squotes/generate API híváson keresztül lehet egy JSON-ban átadni a promtopt.

**első példa prompt:**
> {
  "language": "hu",
  "currency": "HUF",
  "customer": {
    "name": "Kiss Péter",
    "company": "Példa Kft.",
    "address": "Budapest, Hungary",
    "email": "peter@pelda.hu"
  },
  "items": [
    {
      "sku": "CONSULT-001",
      "name": "Tanácsadás",
      "description": "Napi szakértői díj",
      "qty": 2,
      "unit": "nap",
      "unit_price_net": 120000,
      "vat_percent": 27
    },
    {
      "sku": "DEV-002",
      "name": "Szoftver fejlesztés",
      "description": "Backend fejlesztési szolgáltatás",
      "qty": 5,
      "unit": "nap",
      "unit_price_net": 150000,
      "vat_percent": 27
    }
  ],
  "discount_percent": 0,
  "tone": "formal",
  "notes": "Kérjük jelezze a projekt kezdési időpontját.",
  "valid_until": "2026-04-01"
}