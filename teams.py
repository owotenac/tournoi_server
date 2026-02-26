from flask import request, jsonify
import utils
from firestore_client import FirestoreClient
from firebase_admin import firestore

def addteam():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing 'data' in request body"}), 400
    
    required_fields = ['tournoiID', 'name', 'section', 'logo']

    # Check if all required fields are present in the dictionary
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    tournoiID = data['tournoiID']
    name = data['name']
    section = data['section']
    logo = data['logo']

    #check if tournament exists
    tournament_ref = FirestoreClient().client.collection('tournaments').document(tournoiID).get()
    if not tournament_ref.exists:
        return jsonify({"error": "Tournament not found"}), 404

    #print(tournament_ref.to_dict())

    team = {
        'id' : utils.generate_id(),
        'tournoiID' : tournoiID,
        'name' : name,
        'section' : section,
        'logo' : logo
    }

    # Save to Firestore
    try:
        #save team
        FirestoreClient().client.collection('teams').document(team['id']).set(team)
        #add team to tournament
        FirestoreClient().client.collection('tournaments').document(tournoiID).update({'teams': firestore.ArrayUnion([team['id']])})
        
    except Exception as e:
        return jsonify({"error": f"Failed to save team: {str(e)}"}), 500

    return jsonify(team), 200