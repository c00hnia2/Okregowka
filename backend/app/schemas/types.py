from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

# Pydantic domyślnie zamienia Decimal w JSON-ie na tekst; frontend oczekuje liczby.
PointsOut = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
