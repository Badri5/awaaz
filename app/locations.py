"""States and cities Awaaz shows, with their names in English, Telugu and Hindi."""

STATES = [
    {"id": "AP", "name": {"en": "Andhra Pradesh", "te": "ఆంధ్రప్రదేశ్", "hi": "आंध्र प्रदेश"}, "cities": [
        {"id": "vijayawada", "name": {"en": "Vijayawada", "te": "విజయవాడ", "hi": "विजयवाड़ा"}, "lat": 16.5062, "lon": 80.648},
        {"id": "guntur", "name": {"en": "Guntur", "te": "గుంటూరు", "hi": "गुंटूर"}, "lat": 16.3067, "lon": 80.4365},
        {"id": "visakhapatnam", "name": {"en": "Visakhapatnam", "te": "విశాఖపట్నం", "hi": "विशाखापत्तनम"}, "lat": 17.6868, "lon": 83.2185},
        {"id": "tirupati", "name": {"en": "Tirupati", "te": "తిరుపతి", "hi": "तिरुपति"}, "lat": 13.6288, "lon": 79.4192}]},
    {"id": "TS", "name": {"en": "Telangana", "te": "తెలంగాణ", "hi": "तेलंगाना"}, "cities": [
        {"id": "hyderabad", "name": {"en": "Hyderabad", "te": "హైదరాబాద్", "hi": "हैदराबाद"}, "lat": 17.385, "lon": 78.4867},
        {"id": "warangal", "name": {"en": "Warangal", "te": "వరంగల్", "hi": "वारंगल"}, "lat": 17.9689, "lon": 79.5941}]},
    {"id": "KA", "name": {"en": "Karnataka", "te": "కర్ణాటక", "hi": "कर्नाटक"}, "cities": [
        {"id": "bengaluru", "name": {"en": "Bengaluru", "te": "బెంగళూరు", "hi": "बेंगलुरु"}, "lat": 12.9716, "lon": 77.5946},
        {"id": "mysuru", "name": {"en": "Mysuru", "te": "మైసూరు", "hi": "मैसूरु"}, "lat": 12.2958, "lon": 76.6394}]},
    {"id": "TN", "name": {"en": "Tamil Nadu", "te": "తమిళనాడు", "hi": "तमिलनाडु"}, "cities": [
        {"id": "chennai", "name": {"en": "Chennai", "te": "చెన్నై", "hi": "चेन्नई"}, "lat": 13.0827, "lon": 80.2707}]},
    {"id": "MH", "name": {"en": "Maharashtra", "te": "మహారాష్ట్ర", "hi": "महाराष्ट्र"}, "cities": [
        {"id": "mumbai", "name": {"en": "Mumbai", "te": "ముంబై", "hi": "मुंबई"}, "lat": 19.076, "lon": 72.8777},
        {"id": "pune", "name": {"en": "Pune", "te": "పుణె", "hi": "पुणे"}, "lat": 18.5204, "lon": 73.8567}]},
    {"id": "DL", "name": {"en": "Delhi", "te": "ఢిల్లీ", "hi": "दिल्ली"}, "cities": [
        {"id": "new-delhi", "name": {"en": "New Delhi", "te": "న్యూ ఢిల్లీ", "hi": "नई दिल्ली"}, "lat": 28.6139, "lon": 77.209}]},
]

# A few well-known colleges per city for the volunteer sign-up list; anyone else picks "Other" and types it.
COLLEGES = {
    "vijayawada": ["V. R. Siddhartha Engineering College", "Andhra Loyola College", "P. B. Siddhartha College of Arts & Science",
                   "KL University", "Prasad V. Potluri Siddhartha Institute of Technology"],
    "guntur": ["Acharya Nagarjuna University", "RVR & JC College of Engineering", "Vignan's University", "VIT-AP University", "SRM University AP"],
    "visakhapatnam": ["Andhra University", "GITAM University", "Gayatri Vidya Parishad College of Engineering"],
    "tirupati": ["Sri Venkateswara University", "IIT Tirupati", "Sri Padmavati Mahila Visvavidyalayam"],
    "hyderabad": ["Osmania University", "University of Hyderabad", "JNTU Hyderabad", "IIIT Hyderabad", "Chaitanya Bharathi Institute of Technology"],
    "warangal": ["NIT Warangal", "Kakatiya University"],
    "bengaluru": ["Bangalore University", "Christ University", "RV College of Engineering"],
    "mysuru": ["University of Mysore", "JSS Science and Technology University"],
    "chennai": ["University of Madras", "Anna University", "Loyola College"],
    "mumbai": ["University of Mumbai", "IIT Bombay", "St. Xavier's College"],
    "pune": ["Savitribai Phule Pune University", "COEP Technological University", "Fergusson College"],
    "new-delhi": ["University of Delhi", "IIT Delhi", "Jamia Millia Islamia"],
}
for _s in STATES:
    for _c in _s["cities"]:
        _c["colleges"] = COLLEGES.get(_c["id"], [])

# Organisations volunteers often come through. Anyone else picks "Other", and individuals pick "Not applicable".
NGOS = ["NSS (National Service Scheme)", "NCC", "HelpAge India", "Rotaract", "Lions Club", "Youth for Seva"]
NOT_STUDENT = "Not a student"

CITY_TO_STATE = {c["id"]: s["id"] for s in STATES for c in s["cities"]}
CITY_NAMES = {c["id"]: c["name"] for s in STATES for c in s["cities"]}
CITY_COORDS = {c["id"]: (c["lat"], c["lon"]) for s in STATES for c in s["cities"]}


def city_name(city_id, lang="en"):
    names = CITY_NAMES.get(city_id)
    return (names.get(lang) or names["en"]) if names else city_id
