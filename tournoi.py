from fastapi import HTTPException
from pydantic import BaseModel
from typing import List
import utils
from firestore_client import FirestoreClient


class TournoiCreate(BaseModel):
    name: str
    description: str


def create(body: TournoiCreate):
    tournoi = {
        'id': utils.generate_id(),
        'description': body.description,
        'name': body.name,
        'teams': []
    }

    try:
        FirestoreClient().client.collection('tournaments').document(tournoi['id']).set(tournoi)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save tournament: {str(e)}")

    return tournoi