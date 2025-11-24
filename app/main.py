from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.llm import LLMService
from app.schemas import LLMResponse
from datetime import timedelta
from mcp_server.api_client import resolve_airport, get_flights, get_flight_status
import logging 
import asyncio
app = FastAPI(
    title="Flight Tracking API",
    description="AI-powered flight tracking and analysis system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

llm_service = LLMService()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def find_matching_flights(departures_list, arrivals_list):
    arrival_flight_numbers = {flight.get("number") for flight in arrivals_list
    if flight.get("number")}
    
    matching_flights = [
        flight for flight in departures_list 
        if flight.get("number") in arrival_flight_numbers
        ]
    return matching_flights

class RequestQuery(BaseModel):
    query: str

@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "message": "Flight Tracking API is running."
    }
@app.post("/query")
async def query_flights(request: RequestQuery) -> LLMResponse:
    try: 
        flight_data = llm_service.parse_query(request.query)
        logger.info(f"Parsed flight data: {flight_data.origin}, {flight_data.destination}, {flight_data.datetime}, {flight_data.flight_number}")
        flights = []

        

        if flight_data.flight_number:
                date_str = flight_data.datetime.strftime("%Y-%m-%d")
                result = await get_flight_status(flight_data.flight_number, date_str)
                flights = result.get("status", [])

        else: 
            origin_code = None
            dest_code = None

            
            tolerance = flight_data.time_tolerance or 30
            from_time = flight_data.datetime - timedelta(minutes=tolerance)
            to_time = flight_data.datetime + timedelta(minutes=tolerance)

            if flight_data.origin:
                origin_data =  await resolve_airport(flight_data.origin)
                if "error" in origin_data:
                    raise HTTPException(status_code=500, detail= "Error resolving origin airport: " + origin_data["error"])
                origin_code =  origin_data.get("iata")
                if not origin_code:
                    raise HTTPException(status_code=404, detail=f"Origin airport not found: {flight_data.origin}")
            
            if flight_data.destination:
                  dest_data =  await resolve_airport(flight_data.destination)
                  if "error" in dest_data:
                      raise HTTPException(status_code=500, detail= "Error resolving destination airport: " + dest_data["error"])
                  dest_code =  dest_data.get("iata")
                  if not dest_code:
                      raise HTTPException(status_code=404, detail=f"Destination airport not found: {flight_data.destination}")
            if origin_code and dest_code:
                departures_task =  get_flights(
                    code_type="iata",
                    code=origin_code,
                    direction="departures",
                    from_local=from_time.strftime("%Y-%m-%dT%H:%M"),
                    to_local=to_time.strftime("%Y-%m-%dT%H:%M"),
                )
                arrivals_task =  get_flights(
                    code_type="iata",
                    code=dest_code,
                    direction="arrivals",
                    from_local=from_time.strftime("%Y-%m-%dT%H:%M"),
                    to_local=to_time.strftime("%Y-%m-%dT%H:%M"), 
                )
                departures_task, arrivals_task = await asyncio.gather(
                    departures_task,
                    arrivals_task
                    )
                if "error" in departures_task or "error" in arrivals_task:
                    raise HTTPException(status_code=500, detail=departures_task.get("error") or arrivals_task.get("error"))
                                
                departures_list = departures_task.get("departures", [])
                arrivals_list = arrivals_task.get("arrivals", [])

                flights = find_matching_flights(
                        departures_list,
                        arrivals_list,
                        )

            elif origin_code: 
                result = await get_flights(
                    code_type="iata",
                    code=origin_code,
                    direction="departures",
                    from_local = (flight_data.datetime - timedelta(minutes=tolerance)).strftime("%Y-%m-%dT%H:%M"),
                    to_local = (flight_data.datetime + timedelta(minutes=tolerance)).strftime("%Y-%m-%dT%H:%M") 
                )
                if "error" in result:
                    raise HTTPException(status_code=404, detail=result.get("error"))
                flights = result.get("departures", [])
            elif dest_code: 
                result = await get_flights(
                    code_type="iata",
                    code=dest_code,
                    direction="arrivals",
                    from_local=(flight_data.datetime - timedelta(minutes=tolerance)).strftime("%Y-%m-%dT%H:%M"),
                    to_local=(flight_data.datetime + timedelta(minutes=tolerance)).strftime("%Y-%m-%dT%H:%M"),
                )
                if "error" in result:
                    raise HTTPException(status_code=404, detail=result.get("error"))
                flights = result.get("arrivals", [])



        logger.info(f"Found {len(flights)} flights matching criteria.")
        response_text = llm_service.generate_response(flight_data, flights)

        return LLMResponse(
            success=True,
            message=response_text,
            flights=flights,
            query=flight_data
        )
    except ValueError as e:
        logger.error(f"Query parsing failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))
            

        
