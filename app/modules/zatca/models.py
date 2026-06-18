import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from app.core.database import Base
from app.core.encryption import encrypt_string, decrypt_string

class ZatcaConfig(Base):
    __tablename__ = "zatca_configs"

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, default=1)  # Usually just 1 for a single-tenant store
    
    _vat_registration_number = Column("vat_registration_number", String(255))
    cr_number = Column(String(100))
    zatca_env = Column(String(20), default="sandbox")  # sandbox or production
    
    _api_cert = Column("api_cert", Text)
    _api_private_key = Column("api_private_key", Text)
    
    compliance_invoice_id = Column(String(255))
    is_onboarded = Column(Boolean, default=False)
    
    last_sync_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    @property
    def vat_registration_number(self):
        return decrypt_string(self._vat_registration_number) if self._vat_registration_number else None

    @vat_registration_number.setter
    def vat_registration_number(self, value):
        self._vat_registration_number = encrypt_string(value) if value else None

    @property
    def api_cert(self):
        return decrypt_string(self._api_cert) if self._api_cert else None

    @api_cert.setter
    def api_cert(self, value):
        self._api_cert = encrypt_string(value) if value else None

    @property
    def api_private_key(self):
        return decrypt_string(self._api_private_key) if self._api_private_key else None

    @api_private_key.setter
    def api_private_key(self, value):
        self._api_private_key = encrypt_string(value) if value else None
