from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ZatcaConfigUpdate(BaseModel):
    zatca_env: Optional[str] = "sandbox"
    vat_registration_number: Optional[str] = None
    cr_number: Optional[str] = None
    api_cert: Optional[str] = None
    api_private_key: Optional[str] = None

class ZatcaConfigResponse(BaseModel):
    id: int
    store_id: int
    zatca_env: str
    cr_number: Optional[str] = None
    is_onboarded: bool
    last_sync_at: Optional[datetime] = None
    has_cert: bool
    has_private_key: bool

    class Config:
        from_attributes = True
