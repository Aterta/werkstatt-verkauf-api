from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Werkstatt Verkauf API")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/app")
def handy_app():
    return FileResponse("static/index.html")
    
@app.get("/auswertung")
def auswertung_seite():
    return FileResponse("static/auswertung.html")

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

class Position(BaseModel):
    werkstatt_id: int          # welche Werkstatt dieses Produkt verkauft
    preis: float
    menge: int = 1

@app.get("/")
def root():
    return {"message": "Werkstatt Verkauf API läuft"}

@app.post("/beleg")
def beleg_starten():
    """Neuen Beleg am gemeinsamen Stand starten (ohne Werkstatt)"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("INSERT INTO belege (gesamtpreis) VALUES (0)")
        # Falls leeres INSERT Probleme macht:
        # cursor.execute("INSERT INTO belege (gesamtpreis) VALUES (0)")

        conn.commit()
        beleg_id = cursor.lastrowid

        cursor.close()
        conn.close()

        return {"message": "Beleg gestartet", "beleg_id": beleg_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/beleg/{beleg_id}/position")
def position_hinzufuegen(beleg_id: int, daten: Position):
    """Artikel zu einem Beleg hinzufügen – Werkstatt kommt pro Position"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, abgeschlossen FROM belege WHERE id = %s",
            (beleg_id,)
        )
        beleg = cursor.fetchone()
        if not beleg:
            raise HTTPException(status_code=404, detail="Beleg nicht gefunden")
        if beleg["abgeschlossen"]:
            raise HTTPException(status_code=400, detail="Beleg ist bereits abgeschlossen")

        # Position mit Werkstatt speichern
        cursor.execute(
            """
            INSERT INTO verkaeufe (werkstatt_id, menge, preis, beleg_id)
            VALUES (%s, %s, %s, %s)
            """,
            (daten.werkstatt_id, daten.menge, daten.preis, beleg_id)
        )

        # Gesamtpreis aktualisieren
        cursor.execute(
            """
            UPDATE belege
            SET gesamtpreis = (
                SELECT COALESCE(SUM(menge * preis), 0)
                FROM verkaeufe WHERE beleg_id = %s
            )
            WHERE id = %s
            """,
            (beleg_id, beleg_id)
        )

        conn.commit()

        cursor.execute("SELECT gesamtpreis FROM belege WHERE id = %s", (beleg_id,))
        gesamt = cursor.fetchone()["gesamtpreis"]

        cursor.close()
        conn.close()

        return {
            "message": "Position hinzugefügt",
            "beleg_id": beleg_id,
            "werkstatt_id": daten.werkstatt_id,
            "gesamtpreis": float(gesamt)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/beleg/{beleg_id}")
def beleg_anzeigen(beleg_id: int):
    """Beleg mit Positionen (inkl. Werkstatt) und Gesamtpreis"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, erstellt_am, gesamtpreis, abgeschlossen
            FROM belege WHERE id = %s
            """,
            (beleg_id,)
        )
        beleg = cursor.fetchone()
        if not beleg:
            raise HTTPException(status_code=404, detail="Beleg nicht gefunden")

        cursor.execute(
            """
            SELECT v.id, v.menge, v.preis,
                   (v.menge * v.preis) AS summe,
                   v.werkstatt_id, w.name AS werkstatt
            FROM verkaeufe v
            JOIN werkstaetten w ON v.werkstatt_id = w.id
            WHERE v.beleg_id = %s
            ORDER BY v.id
            """,
            (beleg_id,)
        )
        positionen = cursor.fetchall()

        cursor.close()
        conn.close()

        return {"beleg": beleg, "positionen": positionen}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/beleg/{beleg_id}/abschluss")
def beleg_abschliessen(beleg_id: int):
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "UPDATE belege SET abgeschlossen = TRUE WHERE id = %s AND abgeschlossen = FALSE",
            (beleg_id,)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Beleg nicht gefunden oder bereits abgeschlossen")

        conn.commit()

        cursor.execute("SELECT gesamtpreis FROM belege WHERE id = %s", (beleg_id,))
        gesamt = cursor.fetchone()["gesamtpreis"]

        cursor.close()
        conn.close()

        return {
            "message": "Beleg abgeschlossen",
            "beleg_id": beleg_id,
            "gesamtpreis": float(gesamt)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
@app.delete("/beleg/{beleg_id}/position/{position_id}")
def position_stornieren(beleg_id: int, position_id: int):
    """Einzelne Position löschen und Gesamtpreis anpassen"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, abgeschlossen FROM belege WHERE id = %s",
            (beleg_id,),
        )
        beleg = cursor.fetchone()
        if not beleg:
            raise HTTPException(status_code=404, detail="Beleg nicht gefunden")
        if beleg["abgeschlossen"]:
            raise HTTPException(
                status_code=400,
                detail="Abgeschlossene Belege können nicht geändert werden",
            )

        cursor.execute(
            "DELETE FROM verkaeufe WHERE id = %s AND beleg_id = %s",
            (position_id, beleg_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Position nicht gefunden")

        cursor.execute(
            """
            UPDATE belege
            SET gesamtpreis = (
                SELECT COALESCE(SUM(menge * preis), 0)
                FROM verkaeufe WHERE beleg_id = %s
            )
            WHERE id = %s
            """,
            (beleg_id, beleg_id),
        )
        conn.commit()

        cursor.execute(
            "SELECT gesamtpreis FROM belege WHERE id = %s",
            (beleg_id,),
        )
        gesamt = cursor.fetchone()["gesamtpreis"]

        cursor.close()
        conn.close()

        return {
            "message": "Position storniert",
            "beleg_id": beleg_id,
            "gesamtpreis": float(gesamt),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/beleg/{beleg_id}")
def beleg_abbrechen(beleg_id: int):
    """Kompletten offenen Beleg inkl. aller Positionen löschen"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, abgeschlossen FROM belege WHERE id = %s",
            (beleg_id,),
        )
        beleg = cursor.fetchone()
        if not beleg:
            raise HTTPException(status_code=404, detail="Beleg nicht gefunden")
        if beleg["abgeschlossen"]:
            raise HTTPException(
                status_code=400,
                detail="Abgeschlossene Belege können nicht gelöscht werden",
            )

        cursor.execute("DELETE FROM verkaeufe WHERE beleg_id = %s", (beleg_id,))
        cursor.execute("DELETE FROM belege WHERE id = %s", (beleg_id,))
        conn.commit()

        cursor.close()
        conn.close()

        return {"message": "Beleg abgebrochen", "beleg_id": beleg_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
@app.get("/auswertung/werkstaetten")
def auswertung_werkstaetten():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT
                w.id,
                w.name AS werkstatt,
                COALESCE(SUM(v.menge * v.preis), 0) AS umsatz,
                COALESCE(SUM(v.menge), 0) AS anzahl_positionen
            FROM werkstaetten w
            LEFT JOIN verkaeufe v ON v.werkstatt_id = w.id
            GROUP BY w.id, w.name
            ORDER BY umsatz DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        gesamt = 0.0
        for r in rows:
            r["umsatz"] = float(r["umsatz"])
            r["anzahl_positionen"] = int(r["anzahl_positionen"] or 0)
            gesamt += r["umsatz"]
        
        for r in rows:
            r["anteil"] = round((r["umsatz"] / gesamt * 100), 1) if gesamt > 0 else 0.0
        
        return {
            "werkstaetten": rows,
            "gesamtumsatz": round(gesamt, 2),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))