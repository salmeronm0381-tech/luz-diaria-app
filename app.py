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

def generar_4_ilustraciones_ia(prompts_escenas, estilo_key, horizontal=False):
    w, h = (960, 540) if horizontal else (540, 960)
    estilo_desc = ESTILOS_VISUALES.get(estilo_key, ESTILOS_VISUALES["editorial"])
    imagenes = []

    for idx, escena in enumerate(prompts_escenas[:4]):
        prompt_completo = f"{escena}, {estilo_desc}"
        encoded = urllib.parse.quote(prompt_completo)
        seed = random.randint(1, 99999)
        base_img = "https://pollinations.ai" + f"/prompt/{encoded}?width={w}&height={h}&seed={seed}&nologo=true"

        try:
            resp = requests.get(base_img, timeout=18)
            if resp.status_code == 200 and len(resp.content) > 4000:
                ruta_tmp = f"static/videos/escena_{idx}_{seed}.jpg"
                with open(ruta_tmp, "wb") as f:
                    f.write(resp.content)
                img = Image.open(ruta_tmp).convert("RGB").resize((w, h))
                os.remove(ruta_tmp)
            else:
                raise Exception("Fallback")
        except Exception:
            # Fondo degradado elegante si la red tarda
            img = Image.new("RGB", (w, h), (18 + idx * 12, 28 + idx * 10, 54))

        # Oscurecer suavemente para que los subtítulos blancos y dorados destaquen perfecto
        img = img.point(lambda p: int(p * 0.78))
        imagenes.append(img)

    return imagenes

def ensamblar_video_blindado(imagenes_base, guion, marca_canal, ruta_audio, ruta_salida, duracion_seg, horizontal=False):
    """Renderiza el video con zoom suave y subtítulos dibujados directo en Python (cero errores de FFmpeg)."""
    w, h = (960, 540) if horizontal else (540, 960)
    fps = 10
    total_frames = int((duracion_seg + 0.5) * fps)
    frames_por_escena = max(total_frames // max(len(imagenes_base), 1), 1)

    palabras = guion.split()
    bloques = [" ".join(palabras[i:i + 4]) for i in range(0, len(palabras), 4)]
    frames_por_bloque = max(total_frames // max(len(bloques), 1), 1)

    try:
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34 if w < h else 32)
        font_marca = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        font_sub = ImageFont.load_default()
        font_marca = ImageFont.load_default()

    # Música ambiental suave generada por FFmpeg (100% compatible y sin copyright)
    comando = [
        FFMPEG_EXE, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-i", ruta_audio,
        "-f", "lavfi", "-t", f"{duracion_seg + 1:.2f}",
        "-i", "anoisesrc=color=pink:amplitude=0.012",
        "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        ruta_salida
    ]

    proceso = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f_idx in range(total_frames):
        idx_escena = min(f_idx // frames_por_escena, len(imagenes_base) - 1)
        progreso_escena = (f_idx % frames_por_escena) / max(frames_por_escena, 1)

        # Zoom suave hacia adelante (Ken Burns) directo en Pillow
        zoom = 1.0 + 0.08 * progreso_escena
        zw, zh = int(w * zoom), int(h * zoom)
        img_zoom = imagenes_base[idx_escena].resize((zw, zh), Image.Resampling.BILINEAR)
        left = (zw - w) // 2
        top = (zh - h) // 2
        frame = img_zoom.crop((left, top, left + w, top + h))

        draw = ImageDraw.Draw(frame)

        # Barra de progreso superior dorada
        progreso_total = min(f_idx / max(total_frames, 1), 1.0)
        draw.rectangle([0, 0, int(w * progreso_total), 8], fill=(245, 158, 11))

        # Marca del canal arriba
        if marca_canal:
            draw.text((w // 2, 36), marca_canal, font=font_marca, fill=(226, 232, 240), anchor="mm")

        # Subtítulo sincronizado en caja oscura elegante
        idx_bloque = min(f_idx // frames_por_bloque, len(bloques) - 1) if bloques else 0
        texto_frase = bloques[idx_bloque] if bloques else ""
        if texto_frase:
            lineas = textwrap.wrap(texto_frase.upper(), width=19 if w < h else 34)
            bloque = "\n".join(lineas[:3])
            sub_y = int(h * 0.78)
            bbox = draw.multiline_textbbox((w // 2, sub_y), bloque, font=font_sub, align="center", anchor="mm")
            pad = 15
            draw.rounded_rectangle(
                [bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad],
                radius=14, fill=(11, 17, 32), outline=(245, 158, 11), width=3
            )
            draw.multiline_text((w // 2, sub_y), bloque, font=font_sub, fill=(255, 255, 255), align="center", anchor="mm")

        proceso.stdin.write(frame.tobytes())

    proceso.stdin.close()
    proceso.wait()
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
        5. "escenas_prompts": Lista exacta de 4 descripciones en INGLÉS (10 a 15 palabras cada una) de escenas visuales simbólicas para ilustrar la historia (ej: "a person sitting calmly by a window watching sunrise light, peaceful mood", "an open glowing bible on a wooden table with warm morning sunbeams").
        Responde SOLO con el JSON válido.
        """

        response = None
        for modelo_backup in ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                response = client.models.generate_content(
                    model=modelo_backup,
                    contents=prompt,
                )
                if response and response.text:
                    break
            except Exception:
                continue

        if not response or not response.text:
            raise Exception("Los servidores de IA están ocupados en este instante. Intenta de nuevo en 10 segundos.")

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
        imagenes_ia = generar_4_ilustraciones_ia(escenas, estilo, horizontal=es_largo)

        ruta_video = f"static/videos/estudio_pro_{uid}.mp4"
        exito = ensamblar_video_blindado(imagenes_ia, resultado["guion"], marca_canal, ruta_audio, ruta_video, segundos_totales, horizontal=es_largo)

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
