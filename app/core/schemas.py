from pydantic import BaseModel
from typing import List, Optional, Any, Dict

class OrderItemSchema(BaseModel):
    variant_id: str  # UUID string
    quantity: int

class OrderCreate(BaseModel):
    customer_id: Optional[int] = None
    items: List[OrderItemSchema]
    payment_method: Optional[str] = "multi"  # Can be string like "cod", "transfer", or int for payment method ID
    shipping_method: Optional[str] = "standard"
    shipping_company: Optional[int] = None  # Optional shipping company ID
    address: Optional[Dict[str, Any]] = None # Capture customer shipping address object during checkout
    discount_detail: Optional[Dict[str, Any]] = {}
    payment_details: Optional[Dict[str, float]] = {}
    
    # New fields for POS / Manual Order
    guest_name: Optional[str] = None
    guest_phone: Optional[str] = None
    guest_email: Optional[str] = None
    address_data: Optional[Dict[str, Any]] = None
    warehouse_id: Optional[int] = None
    currency_code: Optional[str] = None
    alternate_recipient: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None

class OrderResponse(BaseModel):
    id: int
    status: str
    total_amount: float
    payment_url: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
