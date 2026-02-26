from flask import request, jsonify
import utils
from firestore_client import FirestoreClient


def create():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing 'data' in request body"}), 400
    
    if 'description' not in data:
        return jsonify({"error": "Missing 'description' in request body"}), 400
    description = data['description']
    
    if 'name' not in data:
        return jsonify({"error": "Missing 'name' in request body"}), 400
    name = data['name']

    tournoi = {
        'id' : utils.generate_id(),
        'description': description,
        'name': name,
        'teams': []
    }
    try:
    # Save to Firestore
        FirestoreClient().client.collection('tournaments').document(tournoi['id']).set(tournoi)
    except Exception as e:
        return jsonify({"error": f"Failed to save tournament: {str(e)}"}), 500

    return jsonify(tournoi), 200

