# app.py

from flask import Flask, render_template, request, url_for, redirect, send_from_directory
import asyncio
import re
import os
import uuid # For generating unique ticket IDs needed in confirm_booking

# Removed: import google_search - This tool is specific to the execution environment
# and cannot be imported directly in a local Flask setup.

# Import functions from utils.py
from utils import (
    fetch_destination_details,
    fetch_available_flights,
    fetch_nearest_stays,
    generate_travel_suggestions_llm,
    generate_ticket_content,
    fetch # Import the custom fetch function from utils
)

app = Flask(__name__)

# A simple dictionary to store generated tickets for download.
# In a real application, this would be a database.
TICKETS = {}

# Dummy data for Indian popular destinations.
# Ensure you have images for these in your static/images/ folder.
POPULAR_DESTINATIONS = [
    {"id": "goa", "name": "Goa", "image": "goa.jpg"},
    {"id": "agra", "name": "Agra", "image": "agra.jpg"},
    {"id": "jaipur", "name": "Jaipur", "image": "jaipur.jpg"},
    {"id": "kerela", "name": "Kerala", "image": "kerela.jpg"},
    {"id": "delhi", "name": "Delhi", "image": "delhi.jpg"},
    {"id": "mumbai", "name": "Mumbai", "image": "mumbai.jpg"},
    {"id": "ladakh", "name": "Ladakh", "image": "ladakh.jpg"},
    {"id": "varanasi", "name": "Varanasi", "image": "varanasi.jpg"},
    {"id": "mysore", "name": "Mysore", "image": "mysore.jpg"},
]

SERVICES_LIST = [
    {
        "id": "in-flight-entertainment",
        "name": "In-flight Entertainment",
        "short_desc": "Enjoy a wide selection of movies, TV shows, music, and games.",
        "long_desc": "Our state-of-the-art in-flight entertainment system offers a personalized experience. Choose from the latest blockbuster movies, popular TV series, an extensive music library, and engaging games. Available on demand at every seat, ensuring a delightful journey for all passengers.",
        "icon": "🎬"
    },
    {
        "id": "wifi-connectivity",
        "name": "Wi-Fi Connectivity",
        "short_desc": "Stay connected with high-speed internet throughout your flight.",
        "long_desc": "Work or browse the internet at 30,000 feet with our reliable Wi-Fi service. Packages are available for purchase, allowing you to stay in touch with loved ones, catch up on emails, or stream content. Experience seamless connectivity from takeoff to landing.",
        "icon": "📶"
    },
    {
        "id": "gourmet-meals",
        "name": "Gourmet Meal Options",
        "short_desc": "Savor delicious meals prepared by top chefs, catering to diverse palates.",
        "long_desc": "Indulge in our exquisite gourmet meal options, designed by renowned chefs. We offer a variety of cuisines, including Indian, Continental, and Asian, with special dietary meals available upon request (vegetarian, vegan, gluten-free, etc.). Enjoy a culinary journey at cruising altitude.",
        "icon": "🍽️"
    },
    {
        "id": "priority-boarding",
        "name": "Priority Boarding",
        "short_desc": "Be among the first to board and settle into your seat comfortably.",
        "long_desc": "With Priority Boarding, you can bypass the main boarding queue and enter the aircraft earlier. This allows you more time to stow your carry-on luggage and relax before other passengers board, ensuring a stress-free start to your flight.",
        "icon": "🚀"
    },
    {
        "id": "extra-baggage",
        "name": "Extra Baggage Allowance",
        "short_desc": "Carry more with you, hassle-free, with our extended baggage options.",
        "long_desc": "Need to bring extra souvenirs or equipment? Our extra baggage allowance options provide you with the flexibility to carry more. Pre-purchase additional weight or pieces online for discounted rates, making your travel more convenient.",
        "icon": "🎒"
    },
    {
        "id": "lounge-access",
        "name": "Lounge Access",
        "short_desc": "Relax and recharge in our exclusive airport lounges.",
        "long_desc": "Gain access to our premium airport lounges before your flight. Enjoy comfortable seating, complimentary refreshments, Wi-Fi, and business facilities. A perfect retreat to unwind or work away from the bustling terminal.",
        "icon": "🛋️"
    }
]

# UPDATED TRAVEL_INFO_POINTS with more details and IDs
TRAVEL_INFO_POINTS = [
    {
        "id": "baggage-policy",
        "name": "Baggage Policy",
        "short_desc": "Understand limits for carry-on and checked luggage.",
        "long_desc": "Our comprehensive baggage policy outlines the size, weight, and quantity restrictions for both carry-on and checked baggage. It is crucial to review these guidelines before packing to avoid additional fees or delays at the airport. Special provisions for musical instruments, sports equipment, and medical devices are also detailed."
    },
    {
        "id": "check-in-procedures",
        "name": "Check-in Procedures",
        "short_desc": "Learn about online, kiosk, and counter check-in options.",
        "long_desc": "We offer multiple convenient ways to check-in for your flight. Online check-in is available 24 to 3 hours before departure, allowing you to select your seat and get your boarding pass. Airport kiosks and check-in counters are also available for your convenience, with recommended arrival times varying by flight type."
    },
    {
        "id": "security-guidelines",
        "name": "Security Guidelines",
        "short_desc": "Prepare for airport security with essential tips.",
        "long_desc": "Familiarize yourself with airport security guidelines to ensure a smooth screening process. This includes rules for liquids, gels, and aerosols (100ml limit), requirements for electronics, and procedures for personal searches. Cooperation with security personnel helps maintain safety for all passengers."
    },
    {
        "id": "travel-documents",
        "name": "Required Travel Documents",
        "short_desc": "Ensure your passport, visa, and other documents are valid.",
        "long_desc": "It is the passenger's responsibility to possess all necessary travel documents. For international travel, this typically includes a valid passport with sufficient remaining validity, and a visa for your destination country if required. Always check specific entry requirements well in advance of your travel date."
    },
    {
        "id": "health-safety",
        "name": "Health & Safety Advisories",
        "short_desc": "Stay informed about health advisories and vaccine requirements.",
        "long_desc": "Prioritize your health and safety by checking destination-specific health advisories. This may include recommended vaccinations, precautions against local diseases, and any specific COVID-19 related entry or health screening requirements. Consult your doctor or a travel health clinic before your trip."
    }
]

@app.route('/')
async def home():
    """
    Renders the homepage with popular destinations.
    """
    return render_template('index.html', destinations=POPULAR_DESTINATIONS)

@app.route('/booking', methods=['GET', 'POST'])
async def booking():
    """
    Handles flight booking form submission and displays available flights.
    """
    flights_data = []
    if request.method == 'POST':
        origin = request.form['origin']
        destination = request.form['destination']
        departure_date = request.form['departure_date']
        return_date = request.form.get('return_date')
        passengers = request.form['passengers']

        print(f"Booking Search Request: From {origin} to {destination} on {departure_date}")
        if return_date:
            print(f"Return Date: {return_date}")
        print(f"Passengers: {passengers}")

        # Pass None for google_search_tool when running locally,
        # so utils.py uses its fallback dummy data.
        flights_data = await fetch_available_flights(origin, destination, google_search_tool=None)
        return render_template('booking.html', flights=flights_data, search_performed=True, destinations=POPULAR_DESTINATIONS)

    return render_template('booking.html', flights=[], search_performed=False, destinations=POPULAR_DESTINATIONS)

@app.route('/confirm_booking', methods=['POST'])
async def confirm_booking():
    """
    Confirms the flight booking and generates a ticket.
    """
    flight_id = request.form['flight_id']
    route = request.form['route']
    departure = request.form['departure']
    arrival = request.form['arrival']
    price = request.form['price']
    passengers = request.form['passengers'] # From the original booking form

    booking_details = {
        "booking_id": f"BKG-{str(uuid.uuid4())[:6].upper()}",
        "flight_id": flight_id,
        "route": route,
        "departure_date": departure.split(' ')[0],
        "departure_time": departure.split(' ')[1] + ' ' + departure.split(' ')[2],
        "arrival_date": arrival.split(' ')[0],
        "arrival_time": arrival.split(' ')[1] + ' ' + arrival.split(' ')[2],
        "price": price,
        "passengers": passengers
    }

    ticket_content = generate_ticket_content(booking_details)
    ticket_filename = f"ticket_{booking_details['booking_id']}.txt"
    TICKETS[booking_details['booking_id']] = ticket_content # Store in memory

    return render_template('confirmation.html', booking=booking_details, ticket_filename=ticket_filename)


@app.route('/download_ticket/<ticket_id>')
def download_ticket(ticket_id):
    """
    Allows downloading of the generated ticket.
    """
    ticket_content = TICKETS.get(ticket_id)
    if ticket_content:
        temp_dir = 'temp_tickets'
        os.makedirs(temp_dir, exist_ok=True)
        file_path = os.path.join(temp_dir, f"ticket_{ticket_id}.txt")
        with open(file_path, 'w') as f:
            f.write(ticket_content)
        
        return send_from_directory(temp_dir, f"ticket_{ticket_id}.txt", as_attachment=True, mimetype='text/plain')
    return "Ticket not found.", 404

@app.route('/services')
def services():
    """
    Renders the page detailing services offered by the airline.
    """
    return render_template('services.html', services=SERVICES_LIST)

@app.route('/service_detail/<id>')
def service_detail(id):
    """
    Renders the detailed information page for a specific service.
    """
    service = next((s for s in SERVICES_LIST if s["id"] == id), None)
    if service:
        return render_template('service_detail.html', service=service)
    return "Service not found", 404

@app.route('/travel_info')
def travel_info():
    """
    Renders the page with general travel information for passengers.
    """
    return render_template('travel_info.html', info_points=TRAVEL_INFO_POINTS)

@app.route('/travel_info_detail/<id>') # NEW ROUTE FOR TRAVEL INFO DETAILS
def travel_info_detail(id):
    """
    Renders the detailed information page for a specific travel information point.
    """
    info_point = next((item for item in TRAVEL_INFO_POINTS if item["id"] == id), None)
    if info_point:
        return render_template('travel_info_detail.html', info=info_point)
    return "Travel Information not found", 404

@app.route('/destination/<id>')
async def destination_detail(id):
    """
    Renders the detailed information page for a specific destination,
    fetching details online.
    """
    base_destination = next((d for d in POPULAR_DESTINATIONS if d["id"] == id), None)

    if base_destination:
        # Pass None for google_search_tool when running locally.
        full_destination_data = await fetch_destination_details(base_destination["name"], google_search_tool=None)
        destination = {**base_destination, **full_destination_data}
        return render_template('destination_detail.html', destination=destination)
    return "Destination not found", 404

@app.route('/nearest_stays')
async def nearest_stays():
    """
    Renders the page listing nearest stays,
    allowing users to specify a destination.
    """
    # This line extracts the 'destination_name' from the URL query parameters
    destination_name = request.args.get('destination_name')
    stays_data = {}
    if destination_name:
        # If a destination name is provided, fetch stays for it
        fetched_stays = await fetch_nearest_stays(destination_name, google_search_tool=None)
        stays_data[destination_name.lower()] = fetched_stays
    else:
        # If no specific destination is provided, display stays for the first two popular destinations
        for dest_info in POPULAR_DESTINATIONS[:2]:
            fetched_stays = await fetch_nearest_stays(dest_info["name"], google_search_tool=None)
            stays_data[dest_info["name"].lower().replace(' ', '_')] = fetched_stays

    return render_template('nearest_stays.html', stays_data=stays_data)

@app.route('/available_flights_static', methods=['GET', 'POST']) # Updated to accept POST requests
async def available_flights_static():
    """
    Renders the page showing available flights, allowing user input for search.
    """
    flights_data = []
    search_performed = False
    
    if request.method == 'POST':
        origin = request.form['origin']
        destination = request.form['destination']
        departure_date = request.form['departure_date']
        # You can add logic to use departure_date for filtering if your fetch_available_flights
        # function were more sophisticated. For now, it's just for display.

        print(f"Available Flights Search Request: From {origin} to {destination} on {departure_date}")
        
        # Fetch available flights based on user input
        flights_data = await fetch_available_flights(origin, destination, google_search_tool=None)
        search_performed = True

    return render_template('available_flights.html', 
                           flights=flights_data, 
                           search_performed=search_performed, 
                           destinations=POPULAR_DESTINATIONS) # Pass destinations for datalist

@app.route('/travel_suggestions')
async def travel_suggestions():
    """
    Renders the page with general travel suggestions, generated by an LLM.
    Note: generate_travel_suggestions_llm does not require google_search_tool.
    """
    suggestions = await generate_travel_suggestions_llm(5)
    return render_template('travel_suggestions.html', suggestions=suggestions)

if __name__ == '__main__':
    # Ensure a 'temp_tickets' directory exists for ticket downloads
    os.makedirs('temp_tickets', exist_ok=True)
    app.run(debug=True)
