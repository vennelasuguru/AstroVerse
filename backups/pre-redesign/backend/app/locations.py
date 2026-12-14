"""Built-in cities with published coordinates rounded to 0.01 degree.

Unknown place names are never assigned coordinates.
"""

CITIES = [
    {"name": "Ahmedabad", "region": "India", "latitude": 23.02, "longitude": 72.57, "timezone": "Asia/Kolkata"},
    {"name": "Bengaluru", "region": "India", "latitude": 12.97, "longitude": 77.59, "timezone": "Asia/Kolkata"},
    {"name": "Chandigarh", "region": "India", "latitude": 30.73, "longitude": 76.78, "timezone": "Asia/Kolkata"},
    {"name": "Chennai", "region": "India", "latitude": 13.08, "longitude": 80.27, "timezone": "Asia/Kolkata"},
    {"name": "Hyderabad", "region": "India", "latitude": 17.39, "longitude": 78.49, "timezone": "Asia/Kolkata"},
    {"name": "Jaipur", "region": "India", "latitude": 26.91, "longitude": 75.79, "timezone": "Asia/Kolkata"},
    {"name": "Kochi", "region": "India", "latitude": 9.93, "longitude": 76.27, "timezone": "Asia/Kolkata"},
    {"name": "Kolkata", "region": "India", "latitude": 22.57, "longitude": 88.36, "timezone": "Asia/Kolkata"},
    {"name": "Lucknow", "region": "India", "latitude": 26.85, "longitude": 80.95, "timezone": "Asia/Kolkata"},
    {"name": "Mumbai", "region": "India", "latitude": 19.08, "longitude": 72.88, "timezone": "Asia/Kolkata"},
    {"name": "New Delhi", "region": "India", "latitude": 28.61, "longitude": 77.21, "timezone": "Asia/Kolkata"},
    {"name": "Pune", "region": "India", "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"},
    {"name": "Varanasi", "region": "India", "latitude": 25.32, "longitude": 82.97, "timezone": "Asia/Kolkata"},
    {"name": "Colombo", "region": "Sri Lanka", "latitude": 6.93, "longitude": 79.86, "timezone": "Asia/Colombo"},
    {"name": "Dhaka", "region": "Bangladesh", "latitude": 23.81, "longitude": 90.41, "timezone": "Asia/Dhaka"},
    {"name": "Karachi", "region": "Pakistan", "latitude": 24.86, "longitude": 67.00, "timezone": "Asia/Karachi"},
    {"name": "Kathmandu", "region": "Nepal", "latitude": 27.72, "longitude": 85.32, "timezone": "Asia/Kathmandu"},
    {"name": "Lahore", "region": "Pakistan", "latitude": 31.52, "longitude": 74.36, "timezone": "Asia/Karachi"},
    {"name": "Bangkok", "region": "Thailand", "latitude": 13.76, "longitude": 100.50, "timezone": "Asia/Bangkok"},
    {"name": "Beijing", "region": "China", "latitude": 39.90, "longitude": 116.41, "timezone": "Asia/Shanghai"},
    {"name": "Dubai", "region": "United Arab Emirates", "latitude": 25.20, "longitude": 55.27, "timezone": "Asia/Dubai"},
    {"name": "Hong Kong", "region": "China", "latitude": 22.32, "longitude": 114.17, "timezone": "Asia/Hong_Kong"},
    {"name": "Singapore", "region": "Singapore", "latitude": 1.35, "longitude": 103.82, "timezone": "Asia/Singapore"},
    {"name": "Tokyo", "region": "Japan", "latitude": 35.68, "longitude": 139.65, "timezone": "Asia/Tokyo"},
    {"name": "Amsterdam", "region": "Netherlands", "latitude": 52.37, "longitude": 4.90, "timezone": "Europe/Amsterdam"},
    {"name": "Berlin", "region": "Germany", "latitude": 52.52, "longitude": 13.41, "timezone": "Europe/Berlin"},
    {"name": "Istanbul", "region": "Türkiye", "latitude": 41.01, "longitude": 28.98, "timezone": "Europe/Istanbul"},
    {"name": "London", "region": "United Kingdom", "latitude": 51.51, "longitude": -0.13, "timezone": "Europe/London"},
    {"name": "Madrid", "region": "Spain", "latitude": 40.42, "longitude": -3.70, "timezone": "Europe/Madrid"},
    {"name": "Moscow", "region": "Russia", "latitude": 55.76, "longitude": 37.62, "timezone": "Europe/Moscow"},
    {"name": "Paris", "region": "France", "latitude": 48.86, "longitude": 2.35, "timezone": "Europe/Paris"},
    {"name": "Rome", "region": "Italy", "latitude": 41.90, "longitude": 12.50, "timezone": "Europe/Rome"},
    {"name": "Stockholm", "region": "Sweden", "latitude": 59.33, "longitude": 18.07, "timezone": "Europe/Stockholm"},
    {"name": "Zurich", "region": "Switzerland", "latitude": 47.38, "longitude": 8.54, "timezone": "Europe/Zurich"},
    {"name": "Cairo", "region": "Egypt", "latitude": 30.04, "longitude": 31.24, "timezone": "Africa/Cairo"},
    {"name": "Cape Town", "region": "South Africa", "latitude": -33.92, "longitude": 18.42, "timezone": "Africa/Johannesburg"},
    {"name": "Johannesburg", "region": "South Africa", "latitude": -26.20, "longitude": 28.05, "timezone": "Africa/Johannesburg"},
    {"name": "Nairobi", "region": "Kenya", "latitude": -1.29, "longitude": 36.82, "timezone": "Africa/Nairobi"},
    {"name": "Boston", "region": "United States", "latitude": 42.36, "longitude": -71.06, "timezone": "America/New_York"},
    {"name": "Chicago", "region": "United States", "latitude": 41.88, "longitude": -87.63, "timezone": "America/Chicago"},
    {"name": "Denver", "region": "United States", "latitude": 39.74, "longitude": -104.99, "timezone": "America/Denver"},
    {"name": "Honolulu", "region": "United States", "latitude": 21.31, "longitude": -157.86, "timezone": "Pacific/Honolulu"},
    {"name": "Houston", "region": "United States", "latitude": 29.76, "longitude": -95.37, "timezone": "America/Chicago"},
    {"name": "Los Angeles", "region": "United States", "latitude": 34.05, "longitude": -118.24, "timezone": "America/Los_Angeles"},
    {"name": "Miami", "region": "United States", "latitude": 25.76, "longitude": -80.19, "timezone": "America/New_York"},
    {"name": "New York", "region": "United States", "latitude": 40.71, "longitude": -74.01, "timezone": "America/New_York"},
    {"name": "Phoenix", "region": "United States", "latitude": 33.45, "longitude": -112.07, "timezone": "America/Phoenix"},
    {"name": "San Francisco", "region": "United States", "latitude": 37.77, "longitude": -122.42, "timezone": "America/Los_Angeles"},
    {"name": "Seattle", "region": "United States", "latitude": 47.61, "longitude": -122.33, "timezone": "America/Los_Angeles"},
    {"name": "Washington", "region": "United States", "latitude": 38.91, "longitude": -77.04, "timezone": "America/New_York"},
    {"name": "Mexico City", "region": "Mexico", "latitude": 19.43, "longitude": -99.13, "timezone": "America/Mexico_City"},
    {"name": "São Paulo", "region": "Brazil", "latitude": -23.56, "longitude": -46.64, "timezone": "America/Sao_Paulo"},
    {"name": "Toronto", "region": "Canada", "latitude": 43.65, "longitude": -79.38, "timezone": "America/Toronto"},
    {"name": "Vancouver", "region": "Canada", "latitude": 49.28, "longitude": -123.12, "timezone": "America/Vancouver"},
    {"name": "Auckland", "region": "New Zealand", "latitude": -36.85, "longitude": 174.76, "timezone": "Pacific/Auckland"},
    {"name": "Melbourne", "region": "Australia", "latitude": -37.81, "longitude": 144.96, "timezone": "Australia/Melbourne"},
    {"name": "Sydney", "region": "Australia", "latitude": -33.87, "longitude": 151.21, "timezone": "Australia/Sydney"},
]


def search_cities(query: str) -> list[dict]:
    needle = " ".join(query.lower().split())
    if len(needle) < 1:
        return CITIES
    matches = [
        city
        for city in CITIES
        if needle in city["name"].lower() or needle in city["region"].lower()
    ]
    return matches


def find_city(name: str) -> dict | None:
    needle = " ".join(name.lower().split())
    for city in CITIES:
        if city["name"].lower() == needle:
            return city
    return None
