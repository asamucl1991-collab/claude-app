#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Claude App Definitiva - Con puente de comandos e inbox para Samuel Cabral (VW Paraguay)
"""

import os
import json
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_sock import Sock

BASE_DIR = Path(r"C:\Prueba-IA")
UPLOAD_DIR = BASE_DIR / "contenido-redes" / "inbox"
COMMANDS_FILE = BASE_DIR / "claude-app" / "commands.json"
RESPONSES_FILE = BASE_DIR / "claude-app" / "responses.json"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
Path(COMMANDS_FILE).parent.mkdir(parents=True, exist_ok=True)

app = Flask(__name__,
            template_folder="templates",
            static_folder="static")
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

sock = Sock(app)
connected_clients = set()

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_json(path):
    if not Path(path).exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "No file"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"ok": False, "error": "Empty filename"}), 400

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"upload_{timestamp}_{file.filename}"
    dest = UPLOAD_DIR / filename
    file.save(dest)

    # Registrar en comandos como archivo recibido
    cmds = load_json(COMMANDS_FILE)
    cmds.append({
        "time": datetime.now().isoformat(),
        "type": "file",
        "filename": filename,
        "path": str(dest)
    })
    save_json(COMMANDS_FILE, cmds)

    # Broadcast a la app
    msg = json.dumps({
        "role": "assistant",
        "type": "file",
        "content": f"📎 Archivo guardado en inbox: {filename}"
    })
    broadcast(msg)

    return jsonify({"ok": True, "filename": filename})

@sock.route("/ws")
def ws(ws):
    connected_clients.add(ws)
    try:
        while True:
            data = ws.receive()
            if data is None:
                break

            # Parsear mensaje del usuario
            try:
                parsed = json.loads(data)
                user_text = parsed.get("content", "")

                # Guardar en cola de comandos para Claude
                cmds = load_json(COMMANDS_FILE)
                cmds.append({
                    "time": datetime.now().isoformat(),
                    "type": "text",
                    "content": user_text
                })
                save_json(COMMANDS_FILE, cmds)

                # Eco inmediato a la app
                broadcast(data)

                # Respuesta automática de bienvenida / confirmación
                resp = json.dumps({
                    "role": "assistant",
                    "content": f"Recibido: \"{user_text}\". Ya lo tengo en cuenta para tu contenido."
                })
                ws.send(resp)

            except Exception as e:
                print(f"Error parsing WS data: {e}")

    except Exception as e:
        print(f"WS Error: {e}")
    finally:
        connected_clients.discard(ws)
        ws.close()

def broadcast(message):
    for client in list(connected_clients):
        try:
            client.send(message)
        except:
            connected_clients.discard(client)

if __name__ == "__main__":
    print("Iniciando Claude App Definitiva en puerto 8080...")
    app.run(host="0.0.0.0", port=8080, debug=False)
