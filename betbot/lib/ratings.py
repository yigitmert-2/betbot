#get the elo, store it, update it. my own system.
 
from clients import FootballData as fd



elo_dict = {
    "Manchester City": 2080,
    "Liverpool": 2020,
    "Chelsea": 1980,
    "Arsenal": 1940,
    "Manchester United": 1900,
    "Tottenham": 1820,
    "Newcastle": 1760,
    "Aston Villa": 1740,
    "West Ham": 1720,
    "Brighton": 1700,
    "Leicester City": 1680,
    "Everton": 1660,
    "Crystal Palace": 1640,
    "Fulham": 1620,
    "Brentford": 1600,
    "Bournemouth": 1580,
    "Nottingham Forest": 1560,
    "Wolves": 1550,
    "Burnley": 1520,
    "Sheffield United": 1500,
    "Luton Town": 1480
}

payload = fd().finished_matches(competition="PL", days=7,chunk=10)
matches = payload["matches"]
for match in matches:
    home_name = match["homeTeam"]["name"]
    home_goal = match["score"]["fullTime"]["home"]
    away_name = match["awayTeam"]["name"]
    away_goal = match["score"]["fullTime"]["away"]
    
# multi for +- elo
# needs good planning