from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

# JSON output: Decimal → str; Python access: still Decimal.
MoneyStr = Annotated[Decimal, PlainSerializer(lambda x: str(x), return_type=str, when_used="json")]
