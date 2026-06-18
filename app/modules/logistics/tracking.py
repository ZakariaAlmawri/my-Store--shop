"""
Tracking API Abstraction Layer for Logistics Module
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from datetime import datetime
from pydantic import BaseModel

class TrackingEvent(BaseModel):
    status: str
    date: datetime
    location: Optional[str] = None
    note: Optional[str] = None

class TrackingResult(BaseModel):
    tracking_number: str
    current_status: str
    estimated_delivery: Optional[datetime] = None
    events: List[TrackingEvent] = []

class TrackingProvider(ABC):
    @abstractmethod
    async def get_tracking_status(self, tracking_number: str) -> TrackingResult:
        pass

    @abstractmethod
    async def get_tracking_history(self, tracking_number: str) -> List[TrackingEvent]:
        pass

class AramexTrackingAdapter(TrackingProvider):
    def __init__(self, api_credentials: Dict[str, str]):
        self.credentials = api_credentials
    
    async def get_tracking_status(self, tracking_number: str) -> TrackingResult:
        # Mock Aramex API call
        return TrackingResult(
            tracking_number=tracking_number,
            current_status="In Transit",
            events=[
                TrackingEvent(status="Order Created", date=datetime.now(), location="Riyadh", note="Shipment details received"),
                TrackingEvent(status="In Transit", date=datetime.now(), location="Jeddah", note="Departed origin facility"),
            ]
        )

    async def get_tracking_history(self, tracking_number: str) -> List[TrackingEvent]:
        result = await self.get_tracking_status(tracking_number)
        return result.events

class SMSATrackingAdapter(TrackingProvider):
    def __init__(self, api_credentials: Dict[str, str]):
        self.credentials = api_credentials

    async def get_tracking_status(self, tracking_number: str) -> TrackingResult:
        # Mock SMSA API call
        return TrackingResult(
            tracking_number=tracking_number,
            current_status="Out for Delivery",
            events=[
                TrackingEvent(status="Received", date=datetime.now(), location="Dammam", note="Received at SMSA hub"),
                TrackingEvent(status="Out for Delivery", date=datetime.now(), location="Khobar", note="With courier"),
            ]
        )

    async def get_tracking_history(self, tracking_number: str) -> List[TrackingEvent]:
        result = await self.get_tracking_status(tracking_number)
        return result.events

class ManualTrackingAdapter(TrackingProvider):
    def __init__(self, db_session):
        self.db = db_session

    async def get_tracking_status(self, tracking_number: str) -> TrackingResult:
        # Query internal db for shipment status history
        from app.modules.logistics.models import Shipment, ShipmentStatusHistory
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        stmt = select(Shipment).options(selectinload(Shipment.status_history)).where(Shipment.tracking_number == tracking_number)
        result = await self.db.execute(stmt)
        shipment = result.scalar_one_or_none()
        
        if not shipment:
            raise ValueError("Shipment not found")
        
        events = [
            TrackingEvent(
                status=history.status,
                date=history.created_at,
                location=history.location,
                note=history.note
            ) for history in shipment.status_history
        ]
        
        return TrackingResult(
            tracking_number=tracking_number,
            current_status=shipment.status,
            estimated_delivery=shipment.estimated_delivery_date,
            events=events
        )

    async def get_tracking_history(self, tracking_number: str) -> List[TrackingEvent]:
        result = await self.get_tracking_status(tracking_number)
        return result.events

class GenericAPIAdapter(TrackingProvider):
    def __init__(self, api_url: str, auth_token: str):
        self.api_url = api_url
        self.auth_token = auth_token

    async def get_tracking_status(self, tracking_number: str) -> TrackingResult:
        # Mock Generic REST call
        return TrackingResult(
            tracking_number=tracking_number,
            current_status="Pending",
            events=[]
        )

    async def get_tracking_history(self, tracking_number: str) -> List[TrackingEvent]:
        result = await self.get_tracking_status(tracking_number)
        return result.events
