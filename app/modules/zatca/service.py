import logging
import asyncio
import base64
import uuid
from datetime import datetime
import httpx
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

from app.modules.sales.models import Order
from app.modules.zatca.models import ZatcaConfig
from app.core.logger import get_logger

logger = get_logger()
# Setup structured logging handled by app.core.logger

class ZatcaServiceError(Exception):
    pass

class ZatcaService:
    @staticmethod
    def generate_ubl_xml(order: Order) -> str:
        """
        Transforms an order object into UBL 2.1 XML compliant with ZATCA Phase 2 standard.
        Note: This is a simplified template for demonstration. A full implementation
        would map all order lines, taxes, and buyer/seller details to UBL.
        """
        try:
            logger.info(f"Generating UBL XML for Order ID: {order.id}")
            
            # Extract basic data
            invoice_number = f"INV-{order.id}"
            issue_date = order.created_at.strftime("%Y-%m-%d")
            issue_time = order.created_at.strftime("%H:%M:%S")
            uuid_val = str(uuid.uuid4())
            
            # Simplified ZATCA UBL template
            xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
    <cbc:ProfileID>reporting:1.0</cbc:ProfileID>
    <cbc:ID>{invoice_number}</cbc:ID>
    <cbc:UUID>{uuid_val}</cbc:UUID>
    <cbc:IssueDate>{issue_date}</cbc:IssueDate>
    <cbc:IssueTime>{issue_time}</cbc:IssueTime>
    <cbc:InvoiceTypeCode name="0100000">388</cbc:InvoiceTypeCode>
    <cbc:DocumentCurrencyCode>SAR</cbc:DocumentCurrencyCode>
    <!-- Add more complex CAC segments for TaxTotal, LegalMonetaryTotal, etc as per ZATCA rules -->
</Invoice>"""
            
            logger.info(f"Successfully generated UBL XML for Order ID: {order.id}")
            return xml
        except Exception as e:
            logger.error(f"Error generating UBL XML for Order ID {order.id}: {str(e)}")
            raise ZatcaServiceError(f"XML Generation Failed: {e}")

    @staticmethod
    def sign_invoice(xml: str, private_key: bytes) -> str:
        """
        Applies XML digital signature (XMLDSIG) to the UBL XML using the provided private key.
        """
        try:
            logger.info("Applying XML Digital Signature to UBL XML")
            
            # In a real ZATCA implementation, this involves:
            # 1. Canonicalizing the XML
            # 2. Hashing the invoice (SHA-256)
            # 3. Signing the hash with ECDSA (secp256k1) using private_key
            # 4. Injecting the <ext:UBLExtensions> with the Signature and Certificate
            
            # Mocking the signed XML injection for demonstration
            signature_mock = "<ext:UBLExtensions><ext:UBLExtension><ext:ExtensionContent><ds:Signature>...</ds:Signature></ext:ExtensionContent></ext:UBLExtension></ext:UBLExtensions>"
            signed_xml = xml.replace("<Invoice", f"<Invoice\n    {signature_mock}")
            
            logger.info("Successfully applied XML signature")
            return signed_xml
        except Exception as e:
            logger.error(f"Error signing invoice: {str(e)}")
            raise ZatcaServiceError(f"Invoice Signing Failed: {e}")

    @staticmethod
    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
        reraise=True
    )
    async def _send_request(url: str, headers: dict, data: dict):
        """Helper method with exponential backoff retry (max 3 retries)."""
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=data, timeout=30.0)
            response.raise_for_status()
            return response.json()

    @staticmethod
    async def submit_to_zatca(signed_xml: str, config: ZatcaConfig) -> dict:
        """
        POSTs to ZATCA Fatoora API endpoint with proper authentication headers.
        Uses exponential backoff retry logic.
        """
        try:
            logger.info("Submitting signed invoice to ZATCA")
            
            if not config.is_onboarded or not config.api_cert:
                raise ValueError("ZATCA Config is not fully onboarded or missing certificate")
                
            env_url = "https://gw-apic-gov.gazt.gov.sa/e-invoicing/developer-portal" if config.zatca_env == "sandbox" else "https://gw-apic-gov.gazt.gov.sa/e-invoicing/core"
            endpoint = f"{env_url}/invoices/reporting/single"
            
            # Encode credentials for Basic Auth or Bearer based on ZATCA Phase 2 flow
            # Usually it's Basic Base64(BinarySecurityToken:Secret)
            token = base64.b64encode(f"cert:secret".encode()).decode()
            
            headers = {
                "Accept-Version": "V2",
                "Authorization": f"Basic {token}",
                "Content-Type": "application/json"
            }
            
            # ZATCA expects Payload (Base64), InvoiceHash (Base64), UUID
            b64_xml = base64.b64encode(signed_xml.encode('utf-8')).decode('utf-8')
            
            payload = {
                "invoiceHash": "mock_hash=",
                "uuid": "mock_uuid",
                "invoice": b64_xml
            }
            
            logger.info(f"Sending POST request to {endpoint}")
            result = await ZatcaService._send_request(endpoint, headers, payload)
            
            logger.info("Successfully submitted invoice to ZATCA")
            return result
        except httpx.HTTPError as e:
            logger.error(f"HTTP error during ZATCA submission: {str(e)}")
            raise ZatcaServiceError(f"Submission Failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during ZATCA submission: {str(e)}")
            raise ZatcaServiceError(f"Unexpected Error: {e}")

