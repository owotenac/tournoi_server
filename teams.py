from pydantic import BaseModel
from fastapi import HTTPException
import utils
from firestore_client import FirestoreClient
from firebase_admin import firestore

class TeamCreate(BaseModel):
    name: str
    tournoiID: str
    section: str
    logo: str


def addteam(body: TeamCreate):

    tournoiID = body.tournoiID
    name = body.name
    section = body.section
    logo = body.logo

    #check if tournament exists
    tournament_ref = FirestoreClient().client.collection('tournaments').document(tournoiID).get()
    if not tournament_ref.exists:
        raise HTTPException(status_code=404, detail="Tournament not found")

    team = {
        'id' : utils.generate_id(),
        'tournoiID' : tournoiID,
        'name' : name,
        'section' : section,
        'logo' : logo,
        'stats': {}
    }

    # Save to Firestore
    try:
        #save team
        FirestoreClient().client.collection('teams').document(team['id']).set(team)
        #add team to tournament
        FirestoreClient().client.collection('tournaments').document(tournoiID).update({'teams': firestore.ArrayUnion([team['id']])})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save team: {str(e)}")

    return team


def getAllTeams(tournoiID: str):
    
    try:    
        #check if tournament exists
        tournament_ref = FirestoreClient().client.collection('tournaments').document(tournoiID).get()
        if not tournament_ref.exists:
            raise HTTPException(status_code=404, detail="Tournament not found")
        
        tournament_ref_dict = tournament_ref.to_dict()

        teams = [team for team in tournament_ref_dict['teams']]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get teams: {str(e)}")

    return teams


def getTeamData(teamID: str):

    try:
        team_ref = FirestoreClient().client.collection('teams').document(teamID).get()
        if not team_ref.exists:
            raise HTTPException(status_code=404, detail="Team not found")
        
        team_data = team_ref.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get team data: {str(e)}")

    return team_data