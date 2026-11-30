# Werkstatt-Verkauf API

Lokale Verkaufserfassung für mehrere Werkstätten an einem gemeinsamen Stand.

## Überblick

Dieses Projekt ermöglicht das Erfassen von Verkäufen per Smartphone (QR-Code oder manuelle Eingabe), das Verwalten von Belegen sowie eine Auswertung der Einnahmen pro Werkstatt.

**Technologien:** Python, FastAPI, MariaDB, HTML/JavaScript, lokales Netzwerk, HTTPS

## Funktionen

- Beleg (Kunde) anlegen
- Positionen erfassen (QR-Scan oder manuell: Preis, Werkstatt, Menge)
- Positionen stornieren
- Beleg abschließen
- Auswertung der Einnahmen pro Werkstatt (Tabelle + Diagramm)

## Voraussetzungen

- Python 3.10+
- MariaDB
- (Optional) HTTPS-Zertifikat für Kamerazugriff auf dem Smartphone

## Installation

1. Repository klonen
2. Virtuelle Umgebung anlegen und aktivieren
3. Abhängigkeiten installieren:

  
    ```bash
    pip install -r requirements.txt
    ```
    
4. MariaDB einrichten und schema.sql importieren
5. .env aus .env.example anlegen
6. API starten

    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8000
    ```
7. Für HTTPS (Smartphone-Kamera)
   
    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8000 --ssl-keyfile key.pem --ssl-certfile cert.pem
    ```
    
| Pfad | Beschreibung |
| --- | --- |
| / | API-Status |
| /app | Verkaufsoberfläche (Smartphone) |
| /auswertung | Einnahmen pro Werkstatt |
| /docs | Interaktive API-Dokumentation |

Beispiel lokal: https://127.0.0.1:8000/app

## Hinweis

Das Projekt ist auf die Nutzung eines **lokalen Netzwerkes** ausgelegt.

Ein ausführliches Handbuch ist in Bearbeitung.

## Kontakt

Fragen gerne über GitHub Issues oder per E-Mail:

aterta.github@gmail.com
