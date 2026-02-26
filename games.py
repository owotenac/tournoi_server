from itertools import combinations
from firebase_admin import firestore
from flask import json, request, jsonify
import utils
from firestore_client import FirestoreClient

def generateGames():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing 'data' in request body"}), 400

    if 'tournoiID' not in data:
        return jsonify({"error": "Missing 'tournoiID' in request body"}), 400
    tournoiID = data['tournoiID']

    if 'poules' not in data:
        return jsonify({"error": "Missing 'poules' in request body"}), 400
    poules = data['poules']

    #check if tournament exists
    tournament_ref = FirestoreClient().client.collection('tournaments').document(tournoiID).get()
    if not tournament_ref.exists:
        return jsonify({"error": "Tournament not found"}), 404
    
    tournament = tournament_ref.to_dict()
    #remove previous games if they exist
    if 'phase1' in tournament:
        for poule_name, match_id in tournament['phase1']['matches'].items():
            FirestoreClient().client.collection('games').document(match_id).delete()

    # Create matches for each poule
    matches_per_poule = {}
    for poule_name, teams in data["poules"].items():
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
                FirestoreClient().client.collection('games').document(match['match_id']).set(match)

        #we update the tournoi
        FirestoreClient().client.collection('tournaments').document(tournoiID).update({'phase1': phase1})
        #we create a game for each
    
    except Exception as e:
        return jsonify({"error": f"Failed to save team: {str(e)}"}), 500
    
    # If you want to save to a new JSON structure
    result = {
        "tournoiID": data["tournoiID"],
        "matches": matches_per_poule,
        #"phases": [phase1]
    }

    return jsonify(result), 200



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
            "team1": team1,
            "team2": team2,
            "status": "scheduled"
        }
        match_list.append(match)
        #print(f"Match {i}: {team1} vs {team2}")
    
    return match_list

def updateScore():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing 'data' in request body"}), 400

    if 'match_id' not in data:
        return jsonify({"error": "Missing 'match_id' in request body"}), 400
    match_id = data['match_id']

    if 'homeScore' not in data:
        return jsonify({"error": "Missing 'homeScore' in request body"}), 400
    homeScore = data['homeScore']

    if 'awayScore' not in data:
        return jsonify({"error": "Missing 'awayScore' in request body"}), 400
    awayScore = data['awayScore']

    #check if match exists
    match_ref = FirestoreClient().client.collection('games').document(match_id).get()
    if not match_ref.exists:
        return jsonify({"error": "Match not found"}), 404
    
    try:
        #we update the score
        FirestoreClient().client.collection('games').document(match_id).update({'homeScore': homeScore, 'awayScore': awayScore, 'status': 'completed'})
        #we update the score in the team
        matchDict = match_ref.to_dict()

        computeScore(homeScore, awayScore, matchDict)

        
    except Exception as e:
        return jsonify({"error": f"Failed to update score: {str(e)}"}), 500

    return jsonify({"message": "Score updated successfully"}), 200


def computeScore(homeScore, awayScore, matchDict):
    # Get Firestore client
    db = FirestoreClient().client
    
    # Get team documents
    home_team_id = matchDict['team1']
    away_team_id = matchDict['team2']
    
    home_team_ref = db.collection('teams').document(home_team_id).get()
    away_team_ref = db.collection('teams').document(away_team_id).get()
       
    home_team_data = get_team_data(home_team_ref)
    away_team_data = get_team_data(away_team_ref)
    
    # Update both teams
    home_team_data = update_team_stats(home_team_data, True, homeScore, awayScore)
    away_team_data = update_team_stats(away_team_data, False, homeScore, awayScore)
    
    # Update Firestore
    db.collection('teams').document(home_team_id).update(home_team_data)
    db.collection('teams').document(away_team_id).update(away_team_data)

# Get team data with defaults
def get_team_data(team_ref):
    team_dict = team_ref.to_dict() or {}
    return {
        'J': team_dict.get('J', 0),
        'G': team_dict.get('G', 0),
        'N': team_dict.get('N', 0),
        'P': team_dict.get('P', 0),
        'BP': team_dict.get('BP', 0),
        'BC': team_dict.get('BC', 0),
        'diff': team_dict.get('diff', 0),
        'PTS': team_dict.get('PTS', 0)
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
    

def updateSchedule():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing 'data' in request body"}), 400

    if 'match_id' not in data:
        return jsonify({"error": "Missing 'match_id' in request body"}), 400

    if 'scheduledTime' not in data:
        return jsonify({"error": "Missing 'scheduledTime' in request body"}), 400
    
    if 'field' not in data:
        return jsonify({"error": "Missing 'field' in request body"}), 400

    
    match_id = data['match_id']
    scheduledTime = data['scheduledTime']
    field = data['field']

    #check if match exists
    match_ref = FirestoreClient().client.collection('games').document(match_id).get()
    if not match_ref.exists:
        return jsonify({"error": "Match not found"}), 404
    
    try:
        FirestoreClient().client.collection('games').document(match_id).update({'scheduledTime': scheduledTime, 'field': field})
    
    except Exception as e:
        return jsonify({"error": f"Failed to update schedule: {str(e)}"}), 500

    return jsonify({"message": "Schedule updated successfully"}), 200