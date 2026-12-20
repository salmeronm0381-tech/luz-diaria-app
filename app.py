import os
import json
import asyncio
import random
import textwrap
import subprocess
import urllib.parse
import requests
import edge_tts
import imageio_ffmpeg
from mutagen.mp3 import MP3
from PIL import Image, ImageDraw, ImageFont
from flask import Flask, render_template, jsonify, request
from google import genai

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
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

ESTILOS_VISUALES = {
    "editorial": "modern minimalist editorial illustration, warm golden hour lighting, serene atmosphere, clean vector art style, high aesthetic, no text",
    "acuarela": "soft warm watercolor painting illustration, peaceful sunlight, gentle brushstrokes, inspiring spiritual art, no text",
    "cinematico": "cinematic photography, golden sunrise light rays, peaceful nature landscape, 8k resolution, calm mood, no text",
    "nocturno": "deep midnight blue and warm gold lighting, starry peaceful sky, serene minimalist digital art, no text"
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

def generar_4_ilustraciones_ia(prompts_escenas, estilo_key, marca_canal, horizontal=False):
    """Genera 4 ilustraciones únicas de alta calidad con IA y estampa la marca del canal."""
    w, h = (1280, 720) if horizontal else (720, 1280)
    estilo_desc = ESTILOS_VISUALES.get(estilo_key, ESTILOS_VISUALES["editorial"])
    rutas = []

    try:
        font_marca = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    except Exception:
        font_marca = ImageFont.load_default()

    for idx, escena in enumerate(prompts_escenas[:4]):
        prompt_completo = f"{escena}, {estilo_desc}"
        encoded = urllib.parse.quote(prompt_completo)
        seed = random.randint(1, 99999)
        base_img = "https://pollinations.ai" + f"/prompt/{encoded}?width={w}&height={h}&seed={seed}&nologo=true"

        ruta_img = f"static/videos/escena_{idx}_{seed}.jpg"
        try:
            resp = requests.get(base_img, timeout=20)
            if resp.status_code == 200 and len(resp.content) > 5000:
                with open(ruta_img, "wb") as f:
                    f.write(resp.content)
            else:
                raise Exception("Fallback")
        except Exception:
            # Respaldo elegante degradado si tarda la red
            img_fb = Image.new("RGB", (w, h), (18 + idx * 10, 28 + idx * 8, 52))
            img_fb.save(ruta_img, "JPEG")

        # Oscurecer ligeramente para que los subtítulos resalten y poner marca de agua limpia
        img = Image.open(ruta_img).convert("RGB")
        img = img.point(lambda p: int(p * 0.82))
        if marca_canal:
            draw = ImageDraw.Draw(img)
            draw.text((w // 2, 55), marca_canal, font=font_marca, fill=(255, 255, 255), anchor="mm")
        img.save(ruta_img, "JPEG", quality=90)
        rutas.append(ruta_img)

    return rutas

def ensamblar_video_estudio_pro(rutas_imgs, ruta_audio, ruta_srt, ruta_salida, duracion_seg, horizontal=False):
    """Une las 4 ilustraciones con movimiento lento de cámara (zoompan), música armónica y subtítulos."""
    w, h = (1280, 720) if horizontal else (720, 1280)
    fps = 24
    dur_por_escena = (duracion_seg + 0.6) / max(len(rutas_imgs), 1)
    frames_por_escena = int(dur_por_escena * fps)

    inputs = []
    filtros_escenas = []
    for i, ruta in enumerate(rutas_imgs):
        inputs.extend(["-loop", "1", "-t", f"{dur_por_escena:.2f}", "-i", ruta])
        # Movimiento suave de cámara hacia adelante (Ken Burns) ultra ligero
        filtros_escenas.append(
            f"[{i}:v]scale={int(w*1.12)}:{int(h*1.12)},"
            f"zoompan=z='min(zoom+0.0006,1.12)':d={frames_por_escena}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}[v{i}]"
        )

    concat_v = "".join(f"[v{i}]" for i in range(len(rutas_imgs))) + f"concat=n={len(rutas_imgs)}:v=1:a=0[vbase]"

    srt_escapado = os.path.abspath(ruta_srt).replace("\\", "/").replace(":", "\\:")
    filtro_sub = (
        f"[vbase]subtitles='{srt_escapado}':force_style='"
        f"FontName=DejaVu Sans,FontSize=19,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        f"BackColour=&H80000000,BorderStyle=3,Outline=2,Alignment=2,MarginV=85'[vout]"
    )

    idx_audio = len(rutas_imgs)
    idx_musica = idx_audio + 1

    # Melodía armónica ambiental suave generada al instante (Acordes Do-La-Fa-Sol, 100% libre de copyright)
    expr_musica = "0.035*(sin(2*PI*261.63*t)+0.7*sin(2*PI*329.63*t)+0.6*sin(2*PI*392.00*t))*exp(-0.2*mod(t,4))"
    filtro_audio = f"[{idx_audio}:a][{idx_musica}:a]amix=inputs=2:duration=first:dropout_transition=2[aout]"

    filter_complex = ";".join(filtros_escenas + [concat_v, filtro_sub, filtro_audio])

    comando = [
        FFMPEG_EXE, "-y",
        *inputs,
        "-i", ruta_audio,
        "-f", "lavfi", "-t", f"{duracion_seg + 1:.2f}", "-i", f"aevalsrc={expr_musica}:s=22050",
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        ruta_salida
    ]

    subprocess.run(comando, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for r in rutas_imgs:
        if os.path.exists(r):
            os.remove(r)
    return os.path.exists(ruta_salida)

def crear_portada_imagen(texto_portada, ruta_salida, horizontal=False):
    ancho, alto = (1280, 720) if horizontal else (1080, 1920)
    img = Image.new("RGB", (ancho, alto), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    margen = 35 if horizontal else 45
    draw.rectangle([(margen, margen), (ancho - margen, alto - margen)], outline=(245, 158, 11), width=8)

    try:
        font_grande = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 78 if horizontal else 95)
        font_chica = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34 if horizontal else 42)
    except Exception:
        font_grande = ImageFont.load_default()
        font_chica = ImageFont.load_default()

    draw.text((ancho // 2, 110 if horizontal else 220), "GUÍA BÍBLICA Y EMOCIONAL", font=font_chica, fill=(251, 191, 36), anchor="mm")
    lineas = textwrap.wrap(texto_portada.upper(), width=22 if horizontal else 14)
    draw.multiline_text((ancho // 2, alto // 2), "\n".join(lineas), font=font_grande, fill=(255, 255, 255), align="center", anchor="mm")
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
        estilo = data.get("estilo", "editorial")
        marca_canal = data.get("marca_canal", "@DailyFaithPeaceTV").strip()
        categoria = data.get("categoria", "ansiedad")
        tema_libre = data.get("tema_libre", "").strip()
        duracion = data.get("duracion", "short")
        es_largo = duracion == "largo"

        situacion = tema_libre if tema_libre else SITUACIONES_CRISTIANAS.get(categoria, SITUACIONES_CRISTIANAS["ansiedad"])

        ext = (
            "1,000 a 1,200 palabras dividido en charla cercana, fundamento bíblico y pasos sencillos (para video largo)."
            if es_largo
            else "ESTRICTO: Entre 195 y 215 palabras exactas, para que dure entre 65 y 78 segundos (más de 1 minuto)."
        )

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Actúa como un director creativo de videos virales cristianos y psicólogo consejero cercano.
        Situación de hoy: {situacion}.
        Idioma del guion y títulos: {'Español natural y cotidiano' if idioma == 'es' else 'Inglés (USA) natural, cálido y cotidiano'}.
        Extensión del guion: {ext}

        REGLAS DE ESTILO PARA QUE SUENE 100% HUMANO Y SUAVE AL ESCUCHAR:
        - Usa palabras sencillas y cotidianas, como platicando con un amigo que necesita ánimo.
        - Estructura:
          1. Empieza validando lo que siente la persona hoy (primeros 4 segundos).
          2. Comparte 1 o 2 versículos bíblicos (Reina-Valera 1960 en español / ESV en inglés) explicados de forma simple.
          3. Da 3 consejos prácticos y fáciles de hacer hoy mismo.
          4. Cierra con una oración corta y suave, invitando a guardar el video o enviárselo a alguien.
        - Escribe ÚNICAMENTE el texto hablado en "guion" (sin emojis, sin títulos ni corchetes).

        Devuelve un JSON estricto con estas 5 claves:
        1. "titulo": Título sencillo, cálido y llamativo para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "descripcion": Descripción cálida con el versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags (#PazMental #Fe #ConsejosBiblicos #SaludEmocional #Dios #Shorts).
        4. "texto_portada": Frase corta de máximo 4 palabras para la portada.
        5. "escenas_prompts": Una lista exacta de 4 descripciones en INGLÉS (10 a 15 palabras cada una) de escenas visuales simbólicas para ilustrar la historia (ej: "a person sitting calmly by a window watching sunrise light, peaceful mood", "an open glowing bible on a wooden table with warm morning sunbeams").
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

        escenas = resultado.get("escenas_prompts", [
            "peaceful sunrise over calm mountains with golden light",
            "an open bible on a wooden desk with warm sunlight",
            "person walking peacefully on a forest path at dawn",
            "warm golden rays of light breaking through clouds"
        ])
        rutas_imgs = generar_4_ilustraciones_ia(escenas, estilo, marca_canal, horizontal=es_largo)

        ruta_video = f"static/videos/estudio_pro_{uid}.mp4"
        exito = ensamblar_video_estudio_pro(rutas_imgs, ruta_audio, ruta_srt, ruta_video, segundos_totales, horizontal=es_largo)

        resultado["video_url"] = f"/{ruta_video}" if exito else ""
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
