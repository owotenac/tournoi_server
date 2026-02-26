from itertools import combinations
from firebase_admin import firestore
from pydantic import BaseModel
import utils
from firestore_client import FirestoreClient
from fastapi import HTTPException

class CreateGameRequest(BaseModel):
    tournoiID: str
    poules: dict

class UpdateScoreRequest(BaseModel):
    match_id: str
    homeScore: int
    awayScore: int

class UpdateScheduleRequest(BaseModel):
    match_id: str
    scheduledTime: str
    field: str

class UpdateMatchRequest(BaseModel):
    match_id: str
    homeScore: int
    awayScore: int
    scheduledTime: str
    field: str
    
def generateGames(body: CreateGameRequest):

    tournoiID = body.tournoiID
    poules = body.poules

    #check if tournament exists
    tournament_ref = FirestoreClient().client.collection('tournaments').document(tournoiID).get()
    if not tournament_ref.exists:
        raise HTTPException(status_code=404, detail="Tournament not found")
    
    tournament = tournament_ref.to_dict()
    #remove previous games if they exist
    if 'phase1' in tournament:
        for poule_name, matches in tournament['phase1']['matches'].items():
            for match_id in matches:
                FirestoreClient().client.collection('games').document(match_id).delete()

    # Create matches for each poule
    matches_per_poule = {}
    for poule_name, teams in poules.items():
        matches = create_poule_matches(poule_name, teams)
        all_matches = []
        all_matches.extend(matches)
        matches_per_poule[poule_name] = all_matches

    try:
        #this is the first phase
        phase1 = {}
        phase1['name'] = 'Phase 1'
        phase1['matches'] = {}
        for poule_name, matches in matches_per_poule.items():
            phase1['matches'][poule_name] = []
            for match in matches:
                phase1['matches'][poule_name].append(match['match_id'])
                #then we create an entry for each
                match['homeScore'] = None
                match['awayScore'] = None
                #we create a game for each
                FirestoreClient().client.collection('games').document(match['match_id']).set(match)

        #we update the tournoi
        FirestoreClient().client.collection('tournaments').document(tournoiID).update({'phase1': phase1})
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate games: {str(e)}")
    
    # If you want to save to a new JSON structure
    result = {
        "tournoiID": tournoiID,
        "matches": matches_per_poule,
        #"phases": [phase1]
    }

    return result



# Function to create all matches for a poule
def create_poule_matches(poule_name, teams):
    # Generate all combinations of 2 teams (matches)
    matches = list(combinations(teams, 2))
    
    # Create match objects
    match_list = []
    for i, (team1, team2) in enumerate(matches, 1):
        match = {
            "match_id": utils.generate_id(),
            "poule": poule_name,
            "homeTeam": team1,
            "awayTeam": team2,
            "status": "planned"
        }
        match_list.append(match)
        #print(f"Match {i}: {team1} vs {team2}")
    
    return match_list

def updateScore(body: UpdateScoreRequest):
    match_id = body.match_id
    homeScore = body.homeScore
    awayScore = body.awayScore

    #check if match exists
    match_ref = FirestoreClient().client.collection('games').document(match_id).get()
    if not match_ref.exists:
        raise HTTPException(status_code=404, detail="Match not found")
    
    try:
        #we update the score
        FirestoreClient().client.collection('games').document(match_id).update({'homeScore': homeScore, 'awayScore': awayScore, 'status': 'completed'})
        #we update the score in the team
        matchDict = match_ref.to_dict()

        computeScore(homeScore, awayScore, matchDict)

        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update score: {str(e)}")

    return {"message": "Score updated successfully"}


def computeScore(homeScore, awayScore, matchDict):
    # Get Firestore client
    db = FirestoreClient().client
    
    # Get team documents
    home_team_id = matchDict['homeTeam']
    away_team_id = matchDict['awayTeam']
    
    home_team_ref = db.collection('teams').document(home_team_id).get()
    if not home_team_ref.exists:
        raise HTTPException(status_code=404, detail=f"Home team not found {home_team_id}")
    away_team_ref = db.collection('teams').document(away_team_id).get()
    if not away_team_ref.exists:
        raise HTTPException(status_code=404, detail=f"Away team not found {away_team_id}")
       
    home_team_data = get_team_data(home_team_ref)
    away_team_data = get_team_data(away_team_ref)
    
    # Update both teams
    home_team_data = update_team_stats(home_team_data, True, homeScore, awayScore)
    away_team_data = update_team_stats(away_team_data, False, homeScore, awayScore)
    
    # Update Firestore
    db.collection('teams').document(home_team_id).update({'stats': home_team_data})
    db.collection('teams').document(away_team_id).update({'stats': away_team_data})

# Get team data with defaults
def get_team_data(team_ref):
    team_dict = team_ref.to_dict() or {}
    team_stat = team_dict.get('stats', {})
    return {
        'J': team_stat.get('J', 0),
        'G': team_stat.get('G', 0),
        'N': team_stat.get('N', 0),
        'P': team_stat.get('P', 0),
        'BP': team_stat.get('BP', 0),
        'BC': team_stat.get('BC', 0),
        'diff': team_stat.get('diff', 0),
        'PTS': team_stat.get('PTS', 0)
    }

# Update team stats
def update_team_stats(team_data, is_home_team, homeScore, awayScore):
    team_data['J'] += 1
    team_data['BP'] += homeScore if is_home_team else awayScore
    team_data['BC'] += awayScore if is_home_team else homeScore
    
    if homeScore > awayScore:
        if is_home_team:
            team_data['G'] += 1
            team_data['PTS'] += 3
        else:
            team_data['P'] += 1
    elif homeScore < awayScore:
        if is_home_team:
            team_data['P'] += 1
        else:
            team_data['G'] += 1
            team_data['PTS'] += 3
    else:  # Draw
        team_data['N'] += 1
        team_data['PTS'] += 1
        
    team_data['diff'] = team_data['BP'] - team_data['BC']
    return team_data
    

def updateSchedule(body: UpdateScheduleRequest):
   
    match_id = body.match_id
    scheduledTime = body.scheduledTime
    field = body.field

    #check if match exists
    match_ref = FirestoreClient().client.collection('games').document(match_id).get()
    if not match_ref.exists:
        raise HTTPException(status_code=404, detail="Match not found")
    
    try:
        FirestoreClient().client.collection('games').document(match_id).update({'scheduledTime': scheduledTime, 'field': field, 'status': 'scheduled'})
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update schedule: {str(e)}")

    return {"message": "Schedule updated successfully"}


def getMatch(matchID: str):

    match_ref = FirestoreClient().client.collection('games').document(matchID).get()
    if not match_ref.exists:
        raise HTTPException(status_code=404, detail="Match not found")
    
    
    return match_ref.to_dict()