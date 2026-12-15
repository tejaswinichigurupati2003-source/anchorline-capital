"""Universe v0: CANDIDATE list of large, liquid US names (not validated against price/volume/spread
criteria and not user-approved). Versioned so decisions can cite it."""
VERSION = "u0-candidate"
UNIVERSE = {t: [n] for t, n in {
    "AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "NVIDIA", "AMZN": "Amazon", "GOOGL": "Alphabet", "META": "Meta Platforms",
    "TSLA": "Tesla", "JPM": "JPMorgan", "V": "Visa", "UNH": "UnitedHealth", "XOM": "Exxon Mobil", "JNJ": "Johnson & Johnson",
    "PG": "Procter & Gamble", "HD": "Home Depot", "COST": "Costco", "ABBV": "AbbVie", "AMGN": "Amgen", "UNP": "Union Pacific",
    "BX": "Blackstone", "SPGI": "S&P Global", "WMT": "Walmart", "KO": "Coca-Cola", "PEP": "PepsiCo", "MRK": "Merck",
    "PFE": "Pfizer", "LLY": "Eli Lilly", "BAC": "Bank of America", "WFC": "Wells Fargo", "CVX": "Chevron", "DIS": "Disney",
    "NFLX": "Netflix", "AMD": "Advanced Micro Devices", "INTC": "Intel", "CSCO": "Cisco", "ORCL": "Oracle",
    "CRM": "Salesforce", "ADBE": "Adobe", "NKE": "Nike", "MCD": "McDonald's", "CAT": "Caterpillar", "BA": "Boeing"}.items()}
