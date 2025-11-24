import json 
import os 
from typing import Optional, List, Dict, Any
from groq import Groq
from dotenv import load_dotenv
from app.schemas import LLMResponse, FlightData, FlightInfo


load_dotenv()

PARSE_QUERY_PROMPT = """
You are a flight query parser. Extract flight search parameters from user's natural language input.

Return JSON with these fields:
- origin: departure city/airport (null if not mentioned)
- destination: arrival city/airport (null if not mentioned)  
- datetime: date and time in ISO format (use current date if not specified)
- time_tolerance: search window in minutes, default 30
- flight_number: flight number if mentioned (null otherwise)

Rules:
- Convert relative time to 24h format: "5 in the morning" -> "05:00", "evening" -> "18:00"
- Keep city names as user said them, don't translate or convert to codes
- If user says "around 5pm" or "approximately 17:00", set time_tolerance to 45
- If only time given without date, assume today

Examples:

Input: "grandma is flying from Prague to Dubai, departed at 17:52"
Output: {"origin": "Prague", "destination": "Dubai", "datetime": "2025-01-15T17:52:00", "time_tolerance": 30, "flight_number": null}

Input: "flight EK124 tomorrow"
Output: {"origin": null, "destination": null, "datetime": "2025-01-16T00:00:00", "time_tolerance": null, "flight_number": "EK124"}

Input: "departures from Moscow at 9am"
Output: {"origin": "Moscow", "destination": null, "datetime": "2025-01-15T09:00:00", "time_tolerance": 30, "flight_number": null}
"""

class LLMService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.client = Groq(api_key=self.api_key)
        self.model = "openai/gpt-oss-120b"

    def parse_query(self, query: str) -> FlightData:
        response = self.client.chat.completions.create(
            model=self.model,
            response_format={"type": "json_object"},
            max_tokens=1000,
            temperature=0.2,
            

            messages=[
                {
                    "role": "system",
                    "content": PARSE_QUERY_PROMPT,
                },
                {
                    "role": "user",
                    "content": f"Extract flight details from the following query: '{query}'",
                },
            ],
            
        )
        try: 
            data = json.loads(response.choices[0].message.content)
            return FlightData(**data)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"Failed to parse LLM response: {e}")



    def generate_response(self, query: FlightData, flights: List[Dict[str, Any]]) -> str:
        response = self.client.chat.completions.create(
        model=self.model,
        max_tokens=1000,
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": """You are a helpful flight assistant. Generate a friendly, concise response about flight information.
                
Rules:
- Be conversational and helpful
- Highlight the most likely flight if multiple results
- Include key details: flight number, airline, departure/arrival times, status
- If no flights found, suggest alternatives or ask for clarification""",
            },
            {
                "role": "user",
                "content": f"User searched for {query.model_dump_json()}. Found flights: {json.dumps(flights)}. Generate a response.",
            },
        ],
        )
        return response.choices[0].message.content
        