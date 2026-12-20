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
    "finanzas": "Cómo mantener la calma y actuar con sabiduría bíblica en medio de deudas o falta de dinero",
    "familia": "Cómo mejorar la comunicación, calmar el enojo y traer paz al matrimonio y la familia",
    "perdon": "Cómo soltar el rencor, sanar el corazón y perdonar cuando duele",
    "fe": "Qué hacer cuando te sientes cansado por dentro y parece que Dios está en silencio",
    "decisiones": "Cómo tomar decisiones difíciles sin miedo buscando la guía de Dios"
}

async def generar_voz_humana(texto, ruta, idioma="es", genero="hombre"):
    # Voces más naturales, suaves y conversacionales (sin alterar el pitch para evitar sonido robótico)
    if idioma == "es":
        voz = "es-US-AlonsoNeural" if genero == "hombre" else "es-US-PalomaNeural"
    else:
        voz = "en-US-AndrewNeural" if genero == "hombre" else "en-US-AvaNeural"

    communicate = edge_tts.Communicate(texto, voz, rate="-2%")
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
            "ESTRICTO: Entre 195 y 215 palabras exactas, para que dure entre 65 y 78 segundos (más de 1 minuto)."
            if duracion == "short"
            else "1,250 a 1,450 palabras dividido en charla cercana, fundamento bíblico y pasos sencillos (para video largo de 8 a 10 minutos)."
        )

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Actúa como un amigo sabio, psicólogo cristiano y consejero cercano que habla con mucha calma, sencillez y cariño.
        Situación de hoy: {situacion}.
        Idioma: {'Español natural y cotidiano' if idioma == 'es' else 'Inglés (USA) natural, cálido y cotidiano'}.
        Extensión del guion: {ext}

        REGLAS DE ESTILO PARA QUE SUENE 100% HUMANO Y SUAVE AL ESCUCHAR:
        - Usa palabras sencillas y cotidianas, como si estuvieras platicando tomando un café con alguien que necesita ánimo.
        - Evita palabras rebuscadas, técnicas o sermones regañones. Habla con empatía y paz.
        - Usa frases cortas con comas y puntos naturales para que la lectura respire suavemente.
        - Estructura:
          1. Empieza validando lo que siente la persona hoy (primeros 4 segundos).
          2. Comparte 1 o 2 versículos bíblicos (Reina-Valera 1960 en español / ESV en inglés) explicados en palabras súper simples.
          3. Da 3 consejos prácticos y fáciles de hacer hoy mismo para calmar la mente y confiar en Dios.
          4. Cierra con una oración corta y suave, invitando a guardar el video o enviárselo a alguien que lo necesite.
        - Escribe ÚNICAMENTE el texto que se leerá en voz alta (sin emojis, sin títulos ni corchetes).

        Devuelve un JSON estricto con estas 6 claves:
        1. "titulo": Título sencillo, cálido y llamativo para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "busqueda_pexels": 2 palabras en inglés para buscar videos tranquilos (ej: "sunrise mountains", "calm ocean", "reading bible", "peaceful forest").
        4. "escenas_capcut": Lista numerada de 7 escenas tranquilas sugeridas para CapCut.
        5. "descripcion": Descripción cálida con el versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags (#PazMental #Fe #ConsejosBiblicos #SaludEmocional #Dios #Shorts).
        6. "texto_portada": Frase corta de máximo 4 palabras para la portada.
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
        asyncio.run(generar_voz_humana(resultado["guion"], ruta_audio, idioma, genero))

        audio_info = MP3(ruta_audio)
        segundos_totales = int(audio_info.info.length)
        mins = segundos_totales // 60
        segs = segundos_totales % 60
        duracion_texto = f"{mins} min {segs:02d} seg"

        ruta_portada = f"static/portadas/portada_{uid}.jpg"
        crear_portada_imagen(resultado.get("texto_portada", "PAZ EN LA TORMENTA"), ruta_portada)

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
