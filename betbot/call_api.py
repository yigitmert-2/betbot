import os, requests
from dotenv  import load_dotenv; load_dotenv()

ODDS_API_KEY = os.environ["ODDS_API_KEY"]
FOOTBALL_DATA_KEY = os.environ["FOOTBALL_DATA_KEY"]

# 1) The Odds API (key in query string)
r1 = requests.get(
    "https://api.the-odds-api.com/v4/sports/soccer_epl/odds/",
    params={"regions":"eu","markets":"h2h","oddsFormat":"decimal","apiKey":ODDS_API_KEY},
    timeout=20
)
r1.raise_for_status()
print("odds sample:", r1.json()[0]["bookmakers"][0]["markets"][0]["outcomes"][0])

# 2) football-data.org (key in HTTP header)
r2 = requests.get(
    "https://api.football-data.org/v4/matches",
    headers={"X-Auth-Token": FOOTBALL_DATA_KEY},
    timeout=20
)
r2.raise_for_status()
payload = r2.json()
print("match count today:", payload.get("count"))
