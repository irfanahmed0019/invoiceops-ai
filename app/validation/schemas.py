from enum import Enum
from decimal import Decimal
from pydantic import BaseModel, ConfigDict
from typing import Optional


class FieldStatus(str, Enum):
    EXTRACTED = "extracted"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"


class ExtractedField(BaseModel):
    value: Optional[str | Decimal] = None
    status: FieldStatus
    evidence: Optional[str] = None
    page_number: Optional[int] = None


class InvoiceData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_number: ExtractedField
    invoice_date: ExtractedField
    vendor_name: ExtractedField
    customer_name: ExtractedField
    subtotal: ExtractedField
    tax: ExtractedField
    total: ExtractedField
    currency: ExtractedField
    due_date: ExtractedField
