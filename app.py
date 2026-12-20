import os
import json
import asyncio
import random
import textwrap
import requests
import edge_tts
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont
from flask import Flask, render_template, jsonify, request
from google import genai

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "")
ENLACE_MONETIZACION = os.environ.get("ENLACE_MONETIZACION", "https://tu-enlace-aqui.com")

os.makedirs("static/audios", exist_ok=True)
os.makedirs("static/portadas", exist_ok=True)

SITUACIONES_CRISTIANAS = {
    "ansiedad": "Qué hacer cuando sientes ansiedad, sobrepensamiento o miedo por el futuro",
    "finanzas": "Cómo mantener la calma mental y actuar con sabiduría bíblica en medio de crisis económica o deudas",
    "familia": "Cómo sanar la comunicación, manejar el enojo y traer paz al matrimonio y la familia",
    "perdon": "Cómo soltar el rencor, sanar heridas emocionales y perdonar de corazón",
    "fe": "Qué hacer emocional y espiritualmente cuando sientes agotamiento y parece que Dios guarda silencio",
    "decisiones": "Cómo vencer la parálisis por análisis y tomar decisiones sabias bajo la guía de Dios"
}

async def generar_voz_profesional(texto, ruta, idioma="es", genero="hombre"):
    if idioma == "es":
        voz = "es-ES-AlvaroNeural" if genero == "hombre" else "es-MX-DaliaNeural"
    else:
        voz = "en-US-ChristopherNeural" if genero == "hombre" else "en-US-JennyNeural"
    communicate = edge_tts.Communicate(texto, voz, rate="-6%", pitch="-2Hz")
    await communicate.save(ruta)

def buscar_clips_pexels(query="sunrise nature peaceful", cantidad=4):
    if not PEXELS_API_KEY:
        return []
    try:
        headers = {"Authorization": PEXELS_API_KEY}
        url = f"https://pexels.com{query}&orientation=portrait&size=medium&per_page={cantidad}"
        res = requests.get(url, headers=headers, timeout=10).json()
        enlaces = []
        for idx, vid in enumerate(res.get("videos", []), start=1):
            archivos = vid.get("video_files", [])
            hd = next((f for f in archivos if f.get("quality") == "hd"), archivos[0] if archivos else None)
            if hd:
                enlaces.append({"num": idx, "url": hd["link"]})
        return enlaces
    except Exception:
        return []

def crear_portada_imagen(texto_portada, ruta_salida):
    ancho, alto = 1080, 1920
    img = Image.new("RGB", (ancho, alto), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Marco dorado elegante
    draw.rectangle([(45, 45), (ancho - 45, alto - 45)], outline=(245, 158, 11), width=8)
    draw.rectangle([(70, 70), (ancho - 70, alto - 70)], outline=(51, 65, 85), width=2)

    try:
        font_grande = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 95)
        font_chica = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 42)
    except Exception:
        font_grande = ImageFont.load_default()
        font_chica = ImageFont.load_default()

    draw.text((ancho // 2, 220), "GUÍA BÍBLICA Y EMOCIONAL", font=font_chica, fill=(251, 191, 36), anchor="mm")

    lineas = textwrap.wrap(texto_portada.upper(), width=14)
    bloque = "\n".join(lineas)
    draw.multiline_text((ancho // 2, alto // 2), bloque, font=font_grande, fill=(255, 255, 255), align="center", anchor="mm")

    draw.text((ancho // 2, alto - 220), "PAZ • FE • PROPÓSITO", font=font_chica, fill=(148, 163, 184), anchor="mm")
    img.save(ruta_salida, "JPEG", quality=92)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/generar-mensaje", methods=["POST"])
def generar_mensaje():
    try:
        data = request.get_json(silent=True) or {}
        idioma = data.get("idioma", "es")
        genero = data.get("genero", "hombre")
        categoria = data.get("categoria", "ansiedad")
        tema_libre = data.get("tema_libre", "").strip()
        duracion = data.get("duracion", "short")

        situacion = tema_libre if tema_libre else SITUACIONES_CRISTIANAS.get(categoria, SITUACIONES_CRISTIANAS["ansiedad"])

        ext = (
            "ESTRICTO: Entre 195 y 215 palabras exactas (ni menos de 190 palabras), para garantizar que al narrarse dure entre 68 y 80 segundos (más de 1 minuto)."
            if duracion == "short"
            else "1,250 a 1,450 palabras dividido en análisis psicológico, fundamento bíblico y plan práctico paso a paso (para video largo de 8 a 10 minutos)."
        )

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Actúa como un psicólogo clínico cristiano con amplia experiencia, tono sereno, empático, profesional y cercano. Tu especialidad es unir herramientas reales de salud emocional y psicología práctica con principios bíblicos sólidos para ayudar a las personas en situaciones difíciles.

        Situación a tratar hoy: {situacion}.
        Idioma de salida: {'Español neutro y elegante' if idioma == 'es' else 'Inglés (USA) profesional y cálido'}.
        Extensión obligatoria del guion: {ext}

        Estructura obligatoria del guion:
        1. Gancho psicológico inmediato (primeros 4 segundos): Describe lo que ocurre en la mente o emociones cuando se vive esa situación.
        2. Explicación emocional + Verdad Bíblica: Conecta la reacción mental con 1 o 2 versículos bíblicos (Reina-Valera 1960 en español / ESV en inglés) explicados con claridad.
        3. Tres herramientas prácticas accionables: 3 pasos concretos (hábitos mentales sanos + fe) aplicables hoy mismo.
        4. Cierre reflexivo y oración breve: Termina con una oración corta de paz mental y fortaleza, invitando a guardar el video y compartirlo.

        REGLA DEL GUION: Escribe ÚNICAMENTE el texto que se leerá en voz alta. Sin emojis ni acotaciones entre corchetes.

        Devuelve un JSON estricto con estas 6 claves:
        1. "titulo": Título profesional y edificante para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "busqueda_pexels": 2 palabras en inglés para buscar videos serenos (ej: "sunrise mountains", "calm ocean", "reading bible", "peaceful forest").
        4. "escenas_capcut": Lista numerada de 7 escenas cinematográficas sugeridas para CapCut.
        5. "descripcion": Descripción profesional con versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags (#PsicologiaCristiana #SaludEmocional #Fe #ConsejosBiblicos #PazMental #Shorts).
        6. "texto_portada": Frase corta de máximo 4 palabras de alto impacto para la imagen de portada.
        Responde SOLO con el JSON válido.
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        limpio = response.text.strip().replace("```json", "").replace("```", "").strip()
        resultado = json.loads(limpio)

        uid = random.randint(1000, 9999)
        ruta_audio = f"static/audios/mensaje_{uid}.mp3"
        asyncio.run(generar_voz_profesional(resultado["guion"], ruta_audio, idioma, genero))

        # Calcular duración exacta del MP3
        audio_info = MP3(ruta_audio)
        segundos_totales = int(audio_info.info.length)
        mins = segundos_totales // 60
        segs = segundos_totales % 60
        duracion_texto = f"{mins} min {segs:02d} seg"

        # Generar portada descargable
        ruta_portada = f"static/portadas/portada_{uid}.jpg"
        crear_portada_imagen(resultado.get("texto_portada", "PAZ EN LA TORMENTA"), ruta_portada)

        # Buscar clips en Pexels si hay API Key
        clips = buscar_clips_pexels(resultado.get("busqueda_pexels", "peaceful nature"), 4)

        resultado["audio_url"] = f"/{ruta_audio}"
        resultado["portada_url"] = f"/{ruta_portada}"
        resultado["duracion_real"] = duracion_texto
        resultado["apto_monetizar"] = segundos_totales >= 60
        resultado["clips_pexels"] = clips
        resultado["ok"] = True
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
