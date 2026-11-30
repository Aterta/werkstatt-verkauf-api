Hierbei handelt es sich um eine Verkaufserfassung multipler Werkstätte (QR, Belege & Auswertung)

Hierzu verwended wurde Python, FastAPI, MariaDB, HTML/JS, lokales Netzwerk, HTTPS.

Folgende Funktionen sind vorhanden Kunden (Beleg) anlegen, produkte scannen und preise auflisten (Positionen), gescannte produkte entfernen (Storno) und die Auswertung mit einem Diagramm.

zum Starten des Projectes:
  MariaDB einrichten
  schema.sql importieren
  .env aus .env.example anlegen
  pip install -r requirements.txt
  uvicorn main:app --host 0.0.0.0 --port 8000

Wichtige endpunkte der verbindung https://127.0.0.1:8000
  /app
  /auswertung

Ein ausführliches Handbuch ist in bearbeitung. 

Rückfragen gerne via Github oder and die Email aterta.github@gmail.com
