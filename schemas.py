"""
Pydantic schema for a validated invoice.

This is the "contract" the rest of the pipeline is built around: the Vision
Model API is asked to fill exactly this shape, and validator.py checks its
answer against it before anything downstream is allowed to use the data.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    """One row of an invoice's itemized table, if the invoice has one."""

    description: str
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None


class Invoice(BaseModel):
    """The structured, validated representation of one invoice.

    invoice_number, vendor_name and total_amount are required: these are the
    three fields a downstream accounting system cannot do without. Everything
    else is optional because not every invoice prints every field.
    """

    invoice_number: str = Field(..., description="The invoice's unique ID/number")
    invoice_date: Optional[str] = Field(
        None, description="Invoice date exactly as printed, e.g. '15 Oct 2026'"
    )
    vendor_name: str = Field(..., description="Name of the company/person issuing the invoice")
    customer_name: Optional[str] = Field(None, description="Name of the invoice recipient")
    subtotal: Optional[float] = Field(None, description="Subtotal before tax")
    tax: Optional[float] = Field(None, description="Tax or GST amount")
    total_amount: float = Field(..., description="Final total amount payable")
    currency: str = Field("INR", description="ISO currency code or symbol, e.g. INR, USD")
    line_items: Optional[List[LineItem]] = Field(
        None, description="Individual line items, if the invoice has an itemized table"
    )
