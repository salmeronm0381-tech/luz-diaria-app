import os
import json
import asyncio
import random
import edge_tts
from flask import Flask, render_template, jsonify, request
from google import genai

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
ENLACE_MONETIZACION = os.environ.get("ENLACE_MONETIZACION", "https://tu-enlace-aqui.com")

os.makedirs("static/audios", exist_ok=True)

SITUACIONES_CRISTIANAS = {
    "ansiedad": "Qué hacer cuando sientes ansiedad, miedo o preocupación por el futuro",
    "finanzas": "Cómo actuar con sabiduría bíblica en medio de deudas o escasez económica",
    "familia": "Cómo traer paz, paciencia y unidad al matrimonio y la familia",
    "perdon": "Cómo perdonar de corazón cuando alguien te ha lastimado profundamente",
    "fe": "Qué hacer cuando sientes que Dios está en silencio y tu fe se debilita",
    "decisiones": "Cómo tomar decisiones difíciles buscando la dirección de Dios"
}

async def generar_voz_serena(texto, ruta, idioma="es"):
    voz = "es-MX-JorgeNeural" if idioma == "es" else "en-US-AndrewNeural"
    communicate = edge_tts.Communicate(texto, voz, rate="-3%")
    await communicate.save(ruta)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/generar-mensaje", methods=["POST"])
def generar_mensaje():
    try:
        data = request.get_json(silent=True) or {}
        idioma = data.get("idioma", "es")
        categoria = data.get("categoria", "ansiedad")
        tema_libre = data.get("tema_libre", "").strip()
        duracion = data.get("duracion", "short")

        situacion = tema_libre if tema_libre else SITUACIONES_CRISTIANAS.get(categoria, SITUACIONES_CRISTIANAS["ansiedad"])

        ext = (
            "155 a 175 palabras (para durar poco más de 1 minuto)"
            if duracion == "short"
            else "1,250 a 1,450 palabras dividido en reflexión profunda, base bíblica y pasos prácticos (para un video largo de 8 a 10 minutos)"
        )

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Actúa como un maestro y mentor cristiano cálido, sabio y cercano que enseña a la comunidad cómo aplicar la Biblia en situaciones reales de la vida diaria.
        Situación a tratar hoy: {situacion}.
        Idioma de salida: {'Español' if idioma == 'es' else 'Inglés (USA)'}.
        Extensión del guion: {ext}.

        Estructura obligatoria del guion:
        1. Empieza conectando con el dolor o la duda real que siente la persona en esa situación.
        2. Cita 1 o 2 versículos bíblicos relevantes (Reina-Valera 1960 en español / ESV o NIV en inglés) explicados de forma sencilla.
        3. Da 3 pasos prácticos y concretos sobre qué hacer hoy mismo en esa situación.
        4. Termina con una breve oración de fortaleza e invita a compartir el video con alguien que necesite esta palabra hoy.
        IMPORTANTE: En el guion escribe SOLO el texto que se va a leer en voz alta (sin emojis, sin encabezados como 'Paso 1:' entre corchetes ni acotaciones).

        Devuelve un JSON estricto con estas 5 claves:
        1. "titulo": Título cristiano edificante y llamativo para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "escenas_capcut": Lista numerada de 6 a 8 videos/imágenes serenas e inspiradoras para buscar en CapCut/Pexels (ej. amanecer en las montañas, persona leyendo la Biblia, manos en oración, familia caminando).
        4. "descripcion": Descripción edificante con el versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags cristianos (#ReflexionCristiana #Fe #PalabraDeDios #ConsejosBiblicos #Oracion #Shorts).
        5. "idea_miniatura": Texto corto de 3 palabras para la portada y qué imagen usar.
        Responde SOLO con el JSON válido.
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        limpio = response.text.strip().replace("```json", "").replace("```", "").strip()
        resultado = json.loads(limpio)

        nombre_audio = f"mensaje_{random.randint(1000,9999)}.mp3"
        ruta_audio = f"static/audios/{nombre_audio}"
        asyncio.run(generar_voz_serena(resultado["guion"], ruta_audio, idioma))

        resultado["audio_url"] = f"/{ruta_audio}"
        resultado["ok"] = True
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
