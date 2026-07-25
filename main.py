import swisseph as swe
from datetime import datetime, timedelta
import json

# 1. Vedic Astrology (Lahiri Ayanamsa)
swe.set_sid_mode(swe.SIDM_LAHIRI)

ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

ZODIAC_OFFSETS = {sign: i*30 for i, sign in enumerate(ZODIAC_SIGNS)}
DASHA_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]

# --- Core Function: Get Planets (Base & Gochar dono ke liye) ---
def get_planetary_positions(dt_obj, lat, lon, tz_offset=5.5):
    utc_time = dt_obj - timedelta(hours=tz_offset)
    decimal_hour_utc = utc_time.hour + (utc_time.minute / 60.0)
    jd = swe.julday(utc_time.year, utc_time.month, utc_time.day, decimal_hour_utc)
    flags = swe.FLG_SIDEREAL | swe.FLG_MOSEPH

    results = {}
    
    # Lagna
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b'P', flags)
    asc_deg = ascmc[0]
    results["Lagna"] = {"Sign": ZODIAC_SIGNS[int(asc_deg / 30)], "Degree": round(asc_deg % 30, 2)}

    # Planets
    planets = {
        "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
        "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.TRUE_NODE
    }

    for name, p_id in planets.items():
        pos, ret = swe.calc_ut(jd, p_id, flags)
        lon_deg = pos[0]
        results[name] = {"Sign": ZODIAC_SIGNS[int(lon_deg / 30)], "Degree": round(lon_deg % 30, 2)}
        
    # Ketu
    ketu_lon = (results["Rahu"]["Degree"] + (ZODIAC_SIGNS.index(results["Rahu"]["Sign"]) * 30) + 180) % 360
    results["Ketu"] = {"Sign": ZODIAC_SIGNS[int(ketu_lon / 30)], "Degree": round(ketu_lon % 30, 2)}

    return results

# --- Core Function: 3-Level Dasha Engine ---
def calculate_dasha(dob, moon_sign, moon_degree, target_date):
    abs_moon = ZODIAC_OFFSETS[moon_sign] + moon_degree
    nak_length = 360 / 27
    
    start_idx = int(abs_moon / nak_length) % 9
    nak_passed = abs_moon % nak_length
    remaining_fraction = 1.0 - (nak_passed / nak_length)
    
    # 1. Mahadasha calculation
    dasha_start = dob
    md_idx = start_idx
    first_md_days = DASHA_YEARS[md_idx] * 365.2425 * remaining_fraction
    md_end = dasha_start + timedelta(days=first_md_days)
    
    while target_date > md_end:
        dasha_start = md_end
        md_idx = (md_idx + 1) % 9
        md_end += timedelta(days=DASHA_YEARS[md_idx] * 365.2425)
        
    # 2. Antardasha calculation
    ad_start = dasha_start
    ad_idx = md_idx
    ad_days = (DASHA_YEARS[md_idx] * DASHA_YEARS[ad_idx] / 120.0) * 365.2425
    ad_end = ad_start + timedelta(days=ad_days)
    
    while target_date > ad_end:
        ad_start = ad_end
        ad_idx = (ad_idx + 1) % 9
        ad_days = (DASHA_YEARS[md_idx] * DASHA_YEARS[ad_idx] / 120.0) * 365.2425
        ad_end += timedelta(days=ad_days)
        
    # 3. Pratyantardasha calculation
    pd_start = ad_start
    pd_idx = ad_idx
    pd_days = (DASHA_YEARS[md_idx] * DASHA_YEARS[ad_idx] * DASHA_YEARS[pd_idx] / 14400.0) * 365.2425
    pd_end = pd_start + timedelta(days=pd_days)
    
    while target_date > pd_end:
        pd_start = pd_end
        pd_idx = (pd_idx + 1) % 9
        pd_days = (DASHA_YEARS[md_idx] * DASHA_YEARS[ad_idx] * DASHA_YEARS[pd_idx] / 14400.0) * 365.2425
        pd_end += timedelta(days=pd_days)
        
    return {
        "Mahadasha": DASHA_LORDS[md_idx],
        "Antardasha": DASHA_LORDS[ad_idx],
        "Pratyantardasha": DASHA_LORDS[pd_idx]
    }

# --- Main Master Builder ---
def generate_ai_payload(birth_dt, lat, lon, target_dt=None):
    if target_dt is None:
        target_dt = datetime.now() # Aaj ki live date pakdega
        
    # 1. Base Kundli nikalna
    base_kundli = get_planetary_positions(birth_dt, lat, lon)
    
    # 2. Aaj ke live planets (Gochar) nikalna
    current_gochar = get_planetary_positions(target_dt, lat, lon)
    
    # 3. Exact Dasha nikalna
    moon_sign = base_kundli["Moon"]["Sign"]
    moon_deg = base_kundli["Moon"]["Degree"]
    current_dasha = calculate_dasha(birth_dt, moon_sign, moon_deg, target_dt)
    
    # 4. Master Payload Tayar
    payload = {
        "Metadata": {
            "Birth_Date": birth_dt.strftime("%Y-%m-%d %H:%M"),
            "Prediction_Date": target_dt.strftime("%Y-%m-%d")
        },
        "Base_Kundli": base_kundli,
        "Current_Dasha": current_dasha,
        "Current_Gochar": current_gochar
    }
    
    return json.dumps(payload, indent=4)


# ==========================================
# 🚀 Execution
# ==========================================
# DOB: 13 Oct 1997, 09:26 AM
birth_datetime = datetime(1997, 10, 13, 9, 26)
lat, lon = 31.1048, 77.1734 

# Prediction Date (For example: Aaj ki date July 2026)
target_datetime = datetime(2026, 7, 25, 23, 47) 

final_json = generate_ai_payload(birth_datetime, lat, lon, target_datetime)
print(final_json)