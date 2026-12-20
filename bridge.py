import time
import requests
import json
from pathlib import Path

# Configuración
RENDER_URL = "https://claude-app-u4e8.onrender.com"
# Endpoint que vamos a crear en la app para bajar los comandos
API_URL = f"{RENDER_URL}/api/commands"

print("--- Puente Claude App NUBE iniciado ---")
print(f"Sincronizando con: {RENDER_URL}")

def sync_from_cloud():
    last_processed_time = ""

    while True:
        try:
            # Pedir nuevos comandos a la nube
            params = {"since": last_processed_time} if last_processed_time else {}
            response = requests.get(API_URL, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                cmds = data.get("commands", [])

                for cmd in cmds:
                    print(f"\n[NUBE] Mensaje de Samuel: {cmd.get('content')}")
                    # Aquí es donde Claude Code procesará la orden
                    last_processed_time = cmd.get("time")

        except Exception as e:
            # Es normal que falle si Render está "durmiendo", el puente reintentará
            pass

        time.sleep(2)

if __name__ == "__main__":
    sync_from_cloud()
