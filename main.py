from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from tournoi import create
from teams import addteam, getAllTeams, getTeamData
from games import generateGames, getMatch, updateScore, updateSchedule
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PUT", "OPTIONS", "DELETE"],
    allow_headers=["Content-Type"],
)

@app.get("/")
def index():
    return "Ready"

app.add_api_route("/api/create", create, methods=["POST"])
app.add_api_route("/api/addteam", addteam, methods=["POST"])
app.add_api_route("/api/getallteams", getAllTeams, methods=["GET"])
app.add_api_route("/api/getteamdata", getTeamData, methods=["GET"])
app.add_api_route("/api/generategames", generateGames, methods=["POST"])
app.add_api_route("/api/updatescore", updateScore, methods=["PUT"])
app.add_api_route("/api/updateschedule", updateSchedule, methods=["PUT"])
app.add_api_route("/api/getmatch", getMatch, methods=["GET"])


def main():
    uvicorn.run("main:app", host="0.0.0.0", port=5002, reload=True)

if __name__ == "__main__":
    main()