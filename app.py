import os
import json
import asyncio
import random
import textwrap
import subprocess
import requests
import edge_tts
import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont
from flask import Flask, render_template, jsonify, request
from google import genai

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY", "")
ENLACE_MONETIZACION = os.environ.get("ENLACE_MONETIZACION", "https://tu-enlace-aqui.com")
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

os.makedirs("static/audios", exist_ok=True)
os.makedirs("static/portadas", exist_ok=True)
os.makedirs("static/subtitulos", exist_ok=True)
os.makedirs("static/videos", exist_ok=True)

SITUACIONES_CRISTIANAS = {
    "ansiedad": "Qué hacer cuando sientes ansiedad, sobrepensamiento o miedo por el futuro",
    "finanzas": "Cómo mantener la calma y actuar con sabiduría bíblica en medio de deudas o falta de dinero",
    "familia": "Cómo mejorar la comunicación, calmar el enojo y traer paz al matrimonio y la familia",
    "perdon": "Cómo soltar el rencor, sanar el corazón y perdonar cuando duele",
    "fe": "Qué hacer cuando te sientes cansado por dentro y parece que Dios está en silencio",
    "decisiones": "Cómo tomar decisiones difíciles sin miedo buscando la guía de Dios",
    "hijos": "Cómo guiar, proteger y orar con sabiduría por los hijos en tiempos difíciles",
    "duelo": "Cómo encontrar consuelo y esperanza en Dios tras una pérdida o tristeza profunda"
}

async def generar_voz_y_srt(texto, ruta_mp3, ruta_srt, idioma="es", genero="hombre"):
    if idioma == "es":
        voz = "es-US-AlonsoNeural" if genero == "hombre" else "es-US-PalomaNeural"
    else:
        voz = "en-US-AndrewNeural" if genero == "hombre" else "en-US-AvaNeural"

    communicate = edge_tts.Communicate(texto, voz, rate="-2%")
    submaker = edge_tts.SubMaker()

    with open(ruta_mp3, "wb") as file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                submaker.feed(chunk)

    with open(ruta_srt, "w", encoding="utf-8") as srt_file:
        srt_file.write(submaker.get_srt())

def descargar_clips_pixabay(query, cantidad=4):
    if not PIXABAY_API_KEY:
        return []
    try:
        q = requests.utils.quote(query)
        url = f"https://pixabay.com{PIXABAY_API_KEY}&q={q}&per_page=10&safesearch=true"
        res = requests.get(url, timeout=15).json()
        hits = res.get("hits", [])
        if not hits:
            url = f"https://pixabay.com{PIXABAY_API_KEY}&q=sunrise+nature&per_page=10&safesearch=true"
            hits = requests.get(url, timeout=15).json().get("hits", [])

        random.shuffle(hits)
        rutas_descargadas = []
        for idx, item in enumerate(hits[:cantidad]):
            videos = item.get("videos", {})
            elegido = videos.get("medium") or videos.get("small") or videos.get("large")
            if elegido and elegido.get("url"):
                ruta_temp = f"static/videos/raw_{idx}_{random.randint(100,999)}.mp4"
                with open(ruta_temp, "wb") as f:
                    f.write(requests.get(elegido["url"], timeout=25).content)
                rutas_descargadas.append(ruta_temp)
        return rutas_descargadas
    except Exception:
        return []

def ensamblar_video_mp4(rutas_clips, ruta_audio, ruta_srt, ruta_salida, duracion_seg, horizontal=False):
    if not rutas_clips:
        return False

    ancho, alto = (1280, 720) if horizontal else (720, 1280)
    lista_txt = f"static/videos/lista_{random.randint(100,999)}.txt"

    with open(lista_txt, "w", encoding="utf-8") as f:
        for _ in range(12):
            for clip in rutas_clips:
                f.write(f"file '{os.path.abspath(clip)}'\n")

    srt_escapado = os.path.abspath(ruta_srt).replace("\\", "/").replace(":", "\\:")
    filtro_video = (
        f"scale={ancho}:{alto}:force_original_aspect_ratio=increase,"
        f"crop={ancho}:{alto},"
        f"eq=brightness=-0.12,"
        f"subtitles='{srt_escapado}':force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=75'"
    )

    comando = [
        FFMPEG_EXE, "-y",
        "-f", "concat", "-safe", "0", "-i", lista_txt,
        "-i", ruta_audio,
        "-t", str(duracion_seg + 0.5),
        "-vf", filtro_video,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        ruta_salida
    ]

    subprocess.run(comando, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    os.remove(lista_txt)
    for clip in rutas_clips:
        if os.path.exists(clip):
            os.remove(clip)
    return True

def crear_portada_imagen(texto_portada, ruta_salida, horizontal=False):
    ancho, alto = (1280, 720) if horizontal else (1080, 1920)
    img = Image.new("RGB", (ancho, alto), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    margen = 35 if horizontal else 45
    draw.rectangle([(margen, margen), (ancho - margen, alto - margen)], outline=(245, 158, 11), width=8)
    draw.rectangle([(margen + 22, margen + 22), (ancho - margen - 22, alto - margen - 22)], outline=(51, 65, 85), width=2)

    try:
        font_grande = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 78 if horizontal else 95)
        font_chica = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34 if horizontal else 42)
    except Exception:
        font_grande = ImageFont.load_default()
        font_chica = ImageFont.load_default()

    draw.text((ancho // 2, 110 if horizontal else 220), "GUÍA BÍBLICA Y EMOCIONAL", font=font_chica, fill=(251, 191, 36), anchor="mm")

    lineas = textwrap.wrap(texto_portada.upper(), width=22 if horizontal else 14)
    bloque = "\n".join(lineas)
    draw.multiline_text((ancho // 2, alto // 2), bloque, font=font_grande, fill=(255, 255, 255), align="center", anchor="mm")

    draw.text((ancho // 2, alto - (110 if horizontal else 220)), "PAZ • FE • PROPÓSITO", font=font_chica, fill=(148, 163, 184), anchor="mm")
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
        es_largo = duracion == "largo"

        situacion = tema_libre if tema_libre else SITUACIONES_CRISTIANAS.get(categoria, SITUACIONES_CRISTIANAS["ansiedad"])

        ext = (
            "1,100 a 1,300 palabras dividido en charla cercana, fundamento bíblico y pasos sencillos (para video largo)."
            if es_largo
            else "ESTRICTO: Entre 195 y 215 palabras exactas, para que dure entre 65 y 78 segundos (más de 1 minuto)."
        )

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Actúa como un amigo sabio, psicólogo cristiano y consejero cercano que habla con mucha calma, sencillez y cariño.
        Situación de hoy: {situacion}.
        Idioma: {'Español natural y cotidiano' if idioma == 'es' else 'Inglés (USA) natural, cálido y cotidiano'}.
        Extensión del guion: {ext}

        REGLAS DE ESTILO PARA QUE SUENE 100% HUMANO Y SUAVE AL ESCUCHAR:
        - Usa palabras sencillas y cotidianas, como si estuvieras platicando tomando un café con alguien que necesita ánimo.
        - Evita palabras rebuscadas o sermones regañones. Habla con empatía y paz.
        - Usa frases cortas con comas y puntos naturales.
        - Estructura:
          1. Empieza validando lo que siente la persona hoy (primeros 4 segundos).
          2. Comparte 1 o 2 versículos bíblicos (Reina-Valera 1960 en español / ESV en inglés) explicados en palabras súper simples.
          3. Da 3 consejos prácticos y fáciles de hacer hoy mismo.
          4. Cierra con una oración corta y suave, invitando a guardar el video o enviárselo a alguien que lo necesite.
        - Escribe ÚNICAMENTE el texto que se leerá en voz alta (sin emojis, sin títulos ni corchetes).

        Devuelve un JSON estricto con estas 5 claves:
        1. "titulo": Título sencillo, cálido y llamativo para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "busqueda_video": 2 palabras en inglés para buscar videos tranquilos en Pixabay (ej: "sunrise mountains", "calm ocean", "forest light", "clouds sky").
        4. "descripcion": Descripción cálida con el versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags (#PazMental #Fe #ConsejosBiblicos #SaludEmocional #Dios #Shorts).
        5. "texto_portada": Frase corta de máximo 4 palabras para la portada.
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
        ruta_srt = f"static/subtitulos/subtitulos_{uid}.srt"
        asyncio.run(generar_voz_y_srt(resultado["guion"], ruta_audio, ruta_srt, idioma, genero))

        audio_info = MP3(ruta_audio)
        segundos_totales = int(audio_info.info.length)
        mins = segundos_totales // 60
        segs = segundos_totales % 60
        duracion_texto = f"{mins} min {segs:02d} seg"

        ruta_portada = f"static/portadas/portada_{uid}.jpg"
        crear_portada_imagen(resultado.get("texto_portada", "PAZ EN LA TORMENTA"), ruta_portada, horizontal=es_largo)

        video_url = ""
        if PIXABAY_API_KEY:
            clips = descargar_clips_pixabay(resultado.get("busqueda_video", "sunrise nature"), cantidad=4)
            if clips:
                ruta_video = f"static/videos/video_listo_{uid}.mp4"
                exito = ensamblar_video_mp4(clips, ruta_audio, ruta_srt, ruta_video, segundos_totales, horizontal=es_largo)
                if exito:
                    video_url = f"/{ruta_video}"

        resultado["video_url"] = video_url
        resultado["audio_url"] = f"/{ruta_audio}"
        resultado["srt_url"] = f"/{ruta_srt}"
        resultado["portada_url"] = f"/{ruta_portada}"
        resultado["duracion_real"] = duracion_texto
        resultado["apto_monetizar"] = segundos_totales >= 60
        resultado["ok"] = True
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
