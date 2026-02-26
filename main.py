from flask_cors import CORS
from flask import Flask
from tournoi import create
from teams import addteam
from games import generateGames, updateScore, updateSchedule
app = Flask(__name__)


@app.route('/')
def index():
    return "Ready"

app.add_url_rule('/api/create', 'create', create, methods=['POST'])
app.add_url_rule('/api/addteam', 'addteam', addteam, methods=['POST'])
app.add_url_rule('/api/generategames', 'generategames', generateGames, methods=['POST'])
app.add_url_rule('/api/updatescore', 'updatescore', updateScore, methods=['PUT'])
app.add_url_rule('/api/updateschedule', 'updateschedule', updateSchedule, methods=['PUT'])

CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "OPTIONS", "DELETE"],
        "allow_headers": ["Content-Type"]
    }
})

def main():
    app.run(debug=True,port=5002 , use_reloader=False)

if __name__ == "__main__":
    main()