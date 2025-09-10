# utils.py
import json
import time
import re
import asyncio
import uuid # For generating unique ticket IDs
import os # For file operations (simulated for ticket download)
from typing import List, Dict, Any

# Define an asynchronous fetch function to make API calls
async def fetch(url: str, options: Dict[str, Any]) -> Any:
    """
    Asynchronous function to make HTTP requests, mimicking JavaScript's fetch.
    This uses the existing Python `requests` library for synchronous calls,
    but wraps it in asyncio to be awaited. In a true async Flask app,
    you'd use an async HTTP client like aiohttp.
    """
    import requests
    # Simulate async behavior
    await asyncio.sleep(0.1) # Small delay to allow other tasks to run
    
    method = options.get('method', 'GET')
    headers = options.get('headers', {})
    body = options.get('body')

    try:
        if method.upper() == 'POST':
            response = requests.post(url, headers=headers, data=body)
        else:
            response = requests.get(url, headers=headers)
        response.raise_for_status() # Raise an HTTPError for bad responses (4xx or 5xx)
        return response
    except requests.exceptions.RequestException as e:
        print(f"HTTP request failed: {e}")
        raise

async def fetch_data_from_search(query: str, google_search_tool: Any) -> List[str]:
    """
    Simulates fetching data from an online search for a given query.
    Returns a list of snippets.
    Accepts google_search_tool as an argument.
    """
    print(f"Fetching data for query: '{query}' from online search...")
    await asyncio.sleep(1)

    try:
        # Use the passed google_search_tool
        search_results = await google_search_tool.search(queries=[query])
        snippets = []
        if search_results and search_results[0].results:
            for res in search_results[0].results:
                if res.snippet:
                    snippets.append(res.snippet)
        print(f"Fetched {len(snippets)} snippets for '{query}'")
        return snippets
    except Exception as e:
        print(f"Error fetching data for '{query}': {e}")
        return [f"Could not fetch information for '{query}'. Please try again later."]

async def generate_travel_suggestions_llm(num_suggestions: int = 5) -> List[str]:
    """
    Generates travel suggestions using a Large Language Model (LLM).
    The suggestions are now tailored for travel within India.
    """
    print("Generating travel suggestions using LLM for India...")
    # UPDATED PROMPT: Requesting tips specific to India
    prompt = f"Give me {num_suggestions} practical and concise travel tips for tourists visiting various places in India. Each tip should be a single sentence."
    
    chat_history = []
    chat_history.append({"role": "user", "parts": [{"text": prompt}]})

    payload = {
        "contents": chat_history,
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "tip": { "type": "STRING" }
                    },
                    "propertyOrdering": ["tip"]
                }
            }
        }
    }
    api_key = ""
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key=${api_key}"

    retries = 0
    max_retries = 3
    base_delay = 1

    while retries < max_retries:
        try:
            response = await fetch(api_url, {
                "method": "POST",
                "headers": { "Content-Type": "application/json" },
                "body": json.dumps(payload)
            })
            result = await response.json()

            if result and result.candidates and len(result.candidates) > 0 and \
               result.candidates[0].content and result.candidates[0].content.parts and \
               len(result.candidates[0].content.parts) > 0:
                json_string = result.candidates[0].content.parts[0].text
                parsed_json = json.loads(json_string)
                suggestions = [item["tip"] for item in parsed_json if "tip" in item]
                print(f"Generated {len(suggestions)} travel suggestions.")
                return suggestions
            else:
                print("LLM response structure unexpected or content missing.")
                return ["Failed to generate travel suggestions. Please try again later."]
        except Exception as e:
            print(f"Error generating travel suggestions (Attempt {retries + 1}/{max_retries}): {e}")
            retries += 1
            if retries < max_retries:
                await asyncio.sleep(base_delay * (2 ** retries))
    return ["Failed to generate travel suggestions after multiple retries. Please try again later."]


async def fetch_destination_details(destination_name: str, google_search_tool: Any) -> Dict[str, Any]:
    """
    Fetches detailed information for a specific destination using online search.
    """
    print(f"Fetching details for destination: {destination_name}")
    await asyncio.sleep(1.5)

    query = f"tourist attractions and general information about {destination_name}"
    snippets = await fetch_data_from_search(query, google_search_tool)

    description = " ".join(snippets[:3]) if snippets else f"No detailed information found for {destination_name}."

    things_to_do = [
        f"Explore historical sites in {destination_name}.",
        f"Enjoy local cuisine unique to {destination_name}.",
        f"Visit famous landmarks and museums.",
        f"Experience the vibrant culture."
    ]

    return {
        "name": destination_name,
        "description": description,
        "image": f"{destination_name.lower().replace(' ', '_')}.jpg",
        "things_to_do": things_to_do
    }


async def fetch_available_flights(origin: str = "any", destination: str = "any", google_search_tool: Any = None) -> List[Dict[str, str]]:
    """
    Simulates fetching available flight data from an online source.
    """
    print(f"Fetching available flights from {origin} to {destination}...")
    await asyncio.sleep(2)

    if google_search_tool:
        query = f"flights from {origin} to {destination}"
        snippets = await fetch_data_from_search(query, google_search_tool)

        flights = []
        for i, snippet in enumerate(snippets):
            if "flight" in snippet.lower() and "price" in snippet.lower():
                flight_id = f"FL{i+1:03}"
                route = f"{origin} to {destination}"
                departure = f"2025-09-{10+i} 08:00 AM"
                arrival = f"2025-09-{10+i} 09:00 PM"
                price_match = re.search(r'\$(\d+,?\d+)', snippet)
                price = price_match.group(0) if price_match else "$XXX"
                flights.append({
                    "id": flight_id,
                    "route": route,
                    "departure": departure,
                    "arrival": arrival,
                    "price": price
                })
                if len(flights) >= 3:
                    break

        if not flights:
            flights.append({"id": "N/A", "route": f"No direct flights found from {origin} to {destination}", "departure": "N/A", "arrival": "N/A", "price": "N/A"})
        return flights
    else:
        print("Warning: google_search_tool not provided to fetch_available_flights. Using dummy data.")
        return [
            {"id": "FL998", "route": f"{origin} to {destination}", "departure": "2025-09-01 10:00 AM", "arrival": "2025-09-01 01:00 PM", "price": "$350"},
            {"id": "FL999", "route": f"{origin} to {destination}", "departure": "2025-09-02 04:00 PM", "arrival": "2025-09-02 07:00 PM", "price": "$400"},
        ]


async def fetch_nearest_stays(destination_name: str, google_search_tool: Any) -> List[Dict[str, Any]]:
    """
    Simulates fetching nearest stays for a destination from an online source.
    Includes price range in INR and provides a more diverse list.
    """
    print(f"Fetching nearest stays for {destination_name}...")
    await asyncio.sleep(1.8)

    # In a real app, this would be an API call to a hotel service
    # and would return structured data. Here we provide a more robust dummy list.
    stays = []
    
    # Generate a more extensive and realistic list of dummy stays
    for i in range(1, 6): # Generate 5 stays
        name = f"Hotel Royal {destination_name.capitalize()} {i}"
        
        # More realistic addresses for Indian cities
        addresses = {
            "goa": f"Near Calangute Beach, Goa",
            "agra": f"Fatehabad Road, Agra, near Taj Mahal",
            "jaipur": f"Near Hawa Mahal, Amer Fort Rd, Jaipur",
            "kerela": f"Near Alappuzha Backwaters, Kerala",
            "delhi": f"Aerocity, New Delhi",
            "mumbai": f"Juhu Beach Road, Mumbai",
            "ladakh": f"Leh Main Market, Ladakh",
            "varanasi": f"Assi Ghat, Varanasi",
            "mysore": f"Near Mysore Palace, Mysore"
        }
        address = addresses.get(destination_name.lower(), f"City Center, {destination_name}")

        # Price range in INR
        price_ranges = ["₹1,500 - ₹3,000", "₹3,000 - ₹7,000", "₹7,000 - ₹15,000+", "₹1,000 - ₹2,500", "₹4,000 - ₹8,000"]
        price_range_inr = price_ranges[i % len(price_ranges)]

        # Dummy rating
        rating = 3.5 + (i * 0.2)
        stays.append({
            "name": name,
            "address": address,
            "price_range": price_range_inr, # Now in INR
            "rating": round(min(rating, 5.0), 1)
        })

    return stays

def generate_ticket_content(booking_details: Dict[str, str]) -> str:
    """Generates a simple text content for a flight ticket."""
    ticket_id = str(uuid.uuid4())[:8].upper()
    content = f"""
--- E-TICKET ---
Booking ID: {booking_details.get('booking_id', 'N/A')}
Ticket ID: {ticket_id}
-----------------
Flight: {booking_details.get('flight_id', 'N/A')}
Route: {booking_details.get('route', 'N/A')}
Departure: {booking_details.get('departure_date', 'N/A')} at {booking_details.get('departure_time', 'N/A')}
Arrival: {booking_details.get('arrival_date', 'N/A')} at {booking_details.get('arrival_time', 'N/A')}
Passenger(s): {booking_details.get('passengers', 'N/A')}
Price: {booking_details.get('price', 'N/A')}
-----------------
Enjoy your flight with SkyConnect Airlines!
---
"""
    return content
