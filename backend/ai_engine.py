
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).with_name(".env"))


def generate_itinerary(
    destination,
    days,
    travellers,
    budget,
    travel_style,
    preferences=""
):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing")

    client = genai.Client(api_key=api_key)

    prompt = f"""
    You are TravelIQ, a professional travel planning assistant.

    Create a detailed travel itinerary based on:

    Destination: {destination}
    Duration: {days} days
    Travellers: {travellers}
    Total group budget: INR {budget}
    Travel style: {travel_style}
    Additional preferences: {preferences}

    Include the following sections:

    1. Trip overview
    2. Day-by-day itinerary
    3. Accommodation suggestions
    4. Transportation plan
    5. Recommended activities
    6. Estimated budget breakdown in INR
    7. Package inclusions
    8. Package exclusions
    9. Important travel tips

    Keep the itinerary realistic and professional.
    Respect the total group budget where feasible.
    Explain if the budget is insufficient.
    Clearly label all prices as estimates.
    Do not invent confirmed bookings or availability.
    Use clean Markdown formatting.
    """

    response = client.models.generate_content(
        model=os.getenv(
            "GEMINI_MODEL", "gemini-3.5-flash-lite"
        ),
        contents=prompt
    )

    if not response.text:
        raise ValueError("No itinerary was generated")

    return response.text


if __name__ == "__main__":
    result = generate_itinerary(
        destination="Goa",
        days=5,
        travellers=4,
        budget=45000,
        travel_style="Leisure and Adventure",
        preferences="Beaches, local food and sightseeing"
    )

    print(result)
