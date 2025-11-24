from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional 
from datetime import datetime as dt
from typing_extensions import Literal

class FlightData(BaseModel):
    origin: Optional[str] = None
    destination: Optional[str] = None
    datetime: dt = Field(default_factory=dt.now)
    time_tolerance: Optional[int] = None
    flight_number: Optional[str] = None


class FlightInfo(BaseModel):
    flight_number: str
    airline: str
    departure_airport: str
    arrival_airport: str
    scheduled_departure: dt
    scheduled_arrival: dt 
    actual_departure: Optional[dt] = None
    actual_arrival: Optional[dt] = None
    aircraft: Optional[str] = None
    status: Literal['On_Time', 'Delayed', 'Cancelled', 'Landed', 'In_Air', 'Scheduled'] 

class LLMResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    flights: List[Dict[str, Any]]
    query: FlightData

