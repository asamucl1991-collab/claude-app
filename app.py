import json
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_sock import Sock

app = Flask(__name__, template_folder="templates", static_folder="static")
sock = Sock(app)

# Cola en memoria (se pierde al reiniciar Render, pero es suficiente por ahora)
command_queue = []

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/commands", methods=["GET"])
def get_commands():
    since = request.args.get("since")
    if not since:
        return jsonify({"commands": command_queue})

    new_cmds = [c for c in command_queue if c["time"] > since]
    return jsonify({"commands": new_cmds})

@sock.route("/ws")
def ws(ws):
    while True:
        data = ws.receive()
        if data is None: break

        # Registrar comando
        cmd = json.loads(data)
        cmd["time"] = datetime.now().isoformat()
        command_queue.append(cmd)

        # Mantener solo los últimos 50
        if len(command_queue) > 50: command_queue.pop(0)

        ws.send(json.dumps({"role": "assistant", "content": "Recibido"}))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
