import os
import json
from langchain_core.prompts import PromptTemplate
from app.models.models import TouristPlace, City, WeatherData

# ---------------------------------------------------------------------------
# Helper: import ChatGroq (Groq LLM via LangChain)
# ---------------------------------------------------------------------------
try:
    from langchain_groq import ChatGroq
    _GROQ_AVAILABLE = True
except ImportError:
    _GROQ_AVAILABLE = False


def _get_groq_llm(temperature=0.3):
    """Return a ChatGroq instance if GROQ_API_KEY is set, else None."""
    api_key = os.environ.get("GROQ_API_KEY", "")
    model   = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    if api_key and _GROQ_AVAILABLE:
        return ChatGroq(api_key=api_key, model_name=model, temperature=temperature)
    return None


def parse_json_safely(text):
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    return json.loads(text)


# ---------------------------------------------------------------------------
# Agent 1 – Destination Research
# ---------------------------------------------------------------------------
class DestinationResearchAgent:
    """Researches destinations, history, and matches tourist interests."""

    def run(self, city, interests, api_key=None):
        log = f"Searching for places in {city} matching interests: {interests}..."

        # Local DB lookup with robust city matching
        all_cities = City.query.all()
        matched_city = None
        
        # 1. Try exact match first
        for c in all_cities:
            if c.name.lower() == city.strip().lower():
                matched_city = c
                break
                
        # 2. Substring match fallback (e.g. "New Delhi" matches "Delhi", or "Goa" matches "North Goa")
        # Prioritize matching cities that actually have tourist places
        if not matched_city or not TouristPlace.query.filter_by(city_id=matched_city.id).first():
            potential_cities = []
            for c in all_cities:
                c_name_lower = c.name.lower()
                city_lower = city.strip().lower()
                if c_name_lower in city_lower or city_lower in c_name_lower:
                    potential_cities.append(c)
            if potential_cities:
                potential_cities.sort(key=lambda x: TouristPlace.query.filter_by(city_id=x.id).count(), reverse=True)
                matched_city = potential_cities[0]

        if matched_city:
            places_in_db = TouristPlace.query.filter_by(city_id=matched_city.id).all()
        else:
            places_in_db = []

        matched = [
            p for p in places_in_db
            if any(
                i.strip().lower() in p.category.lower()
                or i.strip().lower() in p.description.lower()
                for i in interests.split(",")
            )
        ]
        if not matched:
            matched = places_in_db[:4]

        places_info = [
            {
                "name":        p.name,
                "category":    p.category,
                "rating":      p.rating,
                "fee":         p.entry_fee,
                "timings":     p.timings,
                "description": p.description[:150] + "...",
            }
            for p in matched
        ]

        llm = _get_groq_llm(temperature=0.3)
        if llm:
            try:
                prompt = PromptTemplate.from_template(
                    "You are a Destination Research Agent.\n"
                    "Given the city '{city}' and interests '{interests}', review these local tourist places: {places_json}.\n"
                    "Synthesize a research report highlighting the best tourist spots, "
                    "their category appeal, and rating. Keep it concise (under 200 words).\n"
                    "Format your response in clean HTML (using <p>, <strong>, <ul>, and <li> tags). Do not use markdown syntax. Do not wrap the response in markdown blocks like ```html."
                )
                chain = prompt | llm
                res = chain.invoke(
                    {"city": city, "interests": interests, "places_json": json.dumps(places_info)}
                )
                return res.content, matched, log + " (Groq LLM Refined)"
            except Exception as e:
                log += f" (Groq Error: {e})"

        # Fallback text in clean HTML
        report = f"<p>Research report for <strong>{city}</strong>:</p>"
        if matched:
            report += "<ul>"
            for p in matched:
                report += (
                    f"<li><strong>{p.name}</strong> ({p.category}, Rating: {p.rating}) - "
                    f"Timings: {p.timings}. {p.description[:120]}...</li>"
                )
            report += "</ul>"
        else:
            report += "<p>No major attractions matching preferences found in database.</p>"
        return report, matched, log


# ---------------------------------------------------------------------------
# Agent 2 – Budget Planning
# ---------------------------------------------------------------------------
class BudgetPlanningAgent:
    """Allocates expenditures for hotels, sightseeing tickets, food, and transport."""

    def run(self, budget, days, researched_places, api_key=None):
        log = f"Allocating budget of ₹{budget} for a {days}-day trip..."

        try:
            total_budget = float(budget)
        except ValueError:
            total_budget = 5000.0

        days_int = int(days)
        entry_fees_total = sum(p.entry_fee for p in researched_places)

        allocations = {
            "Sightseeing & Tickets": entry_fees_total,
            "Food & Dining":        round(total_budget * 0.25, 2),
            "Stays & Hotels":       round(total_budget * 0.40, 2),
            "Local Transport":      round(total_budget * 0.20, 2),
            "Miscellaneous":        round(total_budget - (entry_fees_total + total_budget * 0.85), 2),
        }

        if allocations["Sightseeing & Tickets"] > total_budget * 0.35:
            excess = allocations["Sightseeing & Tickets"] - total_budget * 0.35
            allocations["Stays & Hotels"] = round(allocations["Stays & Hotels"] - excess, 2)

        llm = _get_groq_llm(temperature=0.2)
        if llm:
            try:
                prompt = PromptTemplate.from_template(
                    "You are a Budget Planning Agent.\n"
                    "Calculate budget distribution for a {days}-day trip to an Indian city "
                    "with total budget ₹{budget}.\n"
                    "Consider these sightseeing places: {places}.\n"
                    "Create a detailed numeric allocation list for Stays, Food, Local Transport, "
                    "and Entry Tickets, verifying the sum equals the budget."
                )
                chain = prompt | llm
                res = chain.invoke(
                    {
                        "days":   days,
                        "budget": budget,
                        "places": ", ".join([p.name for p in researched_places]),
                    }
                )
                return res.content, allocations, log + " (Groq LLM Budgeted)"
            except Exception as e:
                log += f" (Groq Error: {e})"

        # Fallback
        report = f"Budget Allocation (Total: ₹{total_budget}):\n"
        for cat, val in allocations.items():
            report += f"- {cat}: ₹{max(0.0, val)}\n"
        return report, allocations, log


# ---------------------------------------------------------------------------
# Agent 3 – Itinerary Generation
# ---------------------------------------------------------------------------
class ItineraryGenerationAgent:
    """Sequences selected attractions day-by-day in an optimal order."""

    def run(self, city, days, researched_places, budget_report, api_key=None):
        log = f"Structuring a day-wise schedule for {days} days..."

        days_int    = int(days)
        places_list = list(researched_places)
        itinerary_days = []

        for i in range(1, days_int + 1):
            day_places = []
            if places_list:
                day_places.append(places_list.pop(0))
                if places_list:
                    day_places.append(places_list.pop(0))

            if day_places:
                activities = [
                    {"time": "09:00 AM", "activity": f"Visit {day_places[0].name} ({day_places[0].category})"},
                    {"time": "01:00 PM", "activity": "Lunch at local market restaurant"},
                ]
                if len(day_places) > 1:
                    activities.append(
                        {"time": "03:00 PM", "activity": f"Explore {day_places[1].name} ({day_places[1].category})"}
                    )
                activities.append({"time": "06:30 PM", "activity": "Evening shopping and walking around"})
            else:
                activities = [
                    {"time": "09:30 AM", "activity": "Leisure sightseeing and street shopping"},
                    {"time": "01:00 PM", "activity": "Lunch – tasting traditional regional food"},
                    {"time": "03:30 PM", "activity": "Relaxing and visiting local parks or gardens"},
                ]

            itinerary_days.append(
                {
                    "day":        i,
                    "theme":      f"Exploring {', '.join([p.category for p in day_places]) if day_places else 'Local Culture'}",
                    "activities": activities,
                }
            )

        llm = _get_groq_llm(temperature=0.3)
        if llm:
            try:
                prompt = PromptTemplate.from_template(
                    "You are an Itinerary Generation Agent.\n"
                    "Create a day-by-day hourly travel schedule for a {days}-day trip to {city}.\n"
                    "Database attractions available: {places}.\n"
                    "Instructions:\n"
                    "1. Distribute the database attractions across the days. Ensure you include them in the itinerary.\n"
                    "2. If there are not enough database attractions to cover all {days} days, use your knowledge of {city} to suggest other highly realistic, popular sightseeing places, local culinary experiences, and activities to complete the remaining days.\n"
                    "3. Format your response strictly as a JSON array of objects. Do not write any conversational text or markdown explanation. Output ONLY the raw JSON.\n"
                    "Each object in the array must have the following structure:\n"
                    "  - 'day': integer representing the day number (starting from 1)\n"
                    "  - 'theme': a brief catchy description of the day's theme (e.g., 'Heritage & History Tour')\n"
                    "  - 'activities': list of objects, each containing:\n"
                    "      * 'time': a string for the activity time (e.g., '09:00 AM', '01:00 PM', '04:00 PM', '07:30 PM')\n"
                    "      * 'activity': description of the activity (e.g., 'Visit Red Fort - Explore the Mughal-era red sandstone fortress...')"
                )
                chain = prompt | llm
                res = chain.invoke(
                    {"days": days, "city": city, "places": ", ".join([p.name for p in researched_places])}
                )
                
                try:
                    parsed_days = parse_json_safely(res.content)
                    if isinstance(parsed_days, list) and len(parsed_days) > 0:
                        valid = True
                        for d in parsed_days:
                            if "day" not in d or "theme" not in d or "activities" not in d:
                                valid = False
                                break
                        if valid:
                            itinerary_days = parsed_days
                            log += " (Groq LLM Sequenced)"
                except Exception as parse_error:
                    log += f" (Groq JSON Parse Error: {parse_error})"
                
                return res.content, itinerary_days, log
            except Exception as e:
                log += f" (Groq Error: {e})"

        # Fallback
        report = "Day-wise Travel Schedule:\n"
        for d in itinerary_days:
            report += f"\n**Day {d['day']} – {d['theme']}**\n"
            for act in d["activities"]:
                report += f"- {act['time']}: {act['activity']}\n"
        return report, itinerary_days, log


# ---------------------------------------------------------------------------
# Agent 4 – Travel Advice
# ---------------------------------------------------------------------------
class TravelAdviceAgent:
    """Provides destination travel tips, clothing, safety, and cultural rules."""

    def run(self, city, api_key=None):
        log = f"Compiling travel tips and safety suggestions for {city}..."

        local_tips = [
            "Dress modestly when visiting religious temples or mosques (cover shoulders and knees).",
            "Be aware of local scams and verify auto-rickshaw fares in advance or use app-based cabs.",
            "Drink only bottled mineral water to prevent stomach issues.",
            "Carry cash as small vendors do not accept cards, though UPI is widely available.",
        ]

        llm = _get_groq_llm(temperature=0.4)
        if llm:
            try:
                prompt = PromptTemplate.from_template(
                    "You are a Travel Advice Agent.\n"
                    "Provide 5 to 7 specific, highly practical travel tips and guidelines for tourists visiting {city}.\n"
                    "Include advice on dress codes, safety rules, local transport, customs, and dining.\n"
                    "Format your response as a flat list, with exactly one tip per line. Do not include markdown bullets (- or *), bold titles, numbers, or section headers."
                )
                chain = prompt | llm
                res = chain.invoke({"city": city})
                
                tips_list = []
                for line in res.content.split("\n"):
                    line = line.strip().lstrip("-*• ").strip()
                    if line and not line.startswith("#") and not line.endswith(":"):
                        tips_list.append(line)
                
                if tips_list:
                    return res.content, tips_list, log + " (Groq LLM Advised)"
            except Exception as e:
                log += f" (Groq Error: {e})"

        # Fallback
        report = f"Travel Tips for {city}:\n"
        for tip in local_tips:
            report += f"- {tip}\n"
        return report, local_tips, log


# ---------------------------------------------------------------------------
# Master Orchestrator
# ---------------------------------------------------------------------------
def generate_trip_itinerary(city, budget, days, interests, group_type):
    # api_key is no longer passed per-agent; each agent reads GROQ_API_KEY internally
    agent_logs = []

    research_agent = DestinationResearchAgent()
    research_report, matched_places, log1 = research_agent.run(city, interests)
    agent_logs.append({"agent": "Destination Research Agent", "status": "Success", "log": log1})

    budget_agent = BudgetPlanningAgent()
    budget_report, budget_breakdown, log2 = budget_agent.run(budget, days, matched_places)
    agent_logs.append({"agent": "Budget Planning Agent", "status": "Success", "log": log2})

    itinerary_agent = ItineraryGenerationAgent()
    itinerary_report, days_schedule, log3 = itinerary_agent.run(city, days, matched_places, budget_report)
    agent_logs.append({"agent": "Itinerary Generation Agent", "status": "Success", "log": log3})

    advice_agent = TravelAdviceAgent()
    advice_report, tips_list, log4 = advice_agent.run(city)
    agent_logs.append({"agent": "Travel Advice Agent", "status": "Success", "log": log4})

    final_itinerary = {
        "destination":     city,
        "days_count":      days,
        "group_type":      group_type,
        "budget_plan": {
            "total":      budget,
            "report":     budget_report,
            "allocation": budget_breakdown,
        },
        "research":        research_report,
        "itinerary_text":  itinerary_report,
        "days":            days_schedule,
        "advice":          tips_list,
        "advice_text":     advice_report,
    }

    return final_itinerary, agent_logs
