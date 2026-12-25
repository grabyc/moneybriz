"""Write the API schema that the frontend client is generated from."""

import json
from pathlib import Path

from moneybriz.app import create_app

OUTPUT = Path(__file__).parents[3] / "frontend" / "openapi.json"

if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(create_app().openapi(), indent=2) + "\n")
