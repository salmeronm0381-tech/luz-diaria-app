import os
import json
import math
import asyncio
import random
import textwrap
import subprocess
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

def dibujar_escena_turbo(frame_idx, fps, duracion_total, texto_actual, w, h, font_sub):
    """Dibuja animación 2D directa y ultra rápida."""
    t = frame_idx / fps
    progreso = min(t / max(duracion_total, 1), 1.0)

    r_bg = int(14 + 28 * progreso)
    g_bg = int(22 + 24 * progreso)
    b_bg = int(42 + 12 * progreso)
    img = Image.new("RGB", (w, h), (r_bg, g_bg, b_bg))
    draw = ImageDraw.Draw(img)

    cx, cy = w // 2, int(h * 0.42)
    radio_aura = int(130 + 90 * progreso + 10 * math.sin(t * 2.2))
    color_aura = (36, 52, 84) if progreso < 0.4 else ((60, 68, 95) if progreso < 0.75 else (110, 82, 34))
    draw.ellipse([cx - radio_aura, cy - radio_aura, cx + radio_aura, cy + radio_aura], fill=color_aura)

    if progreso < 0.35:
        for idx_n, offset_n in enumerate([-130, 120]):
            nx = int(cx + offset_n + math.sin(t + idx_n) * 15)
            ny = int(h * 0.22 + idx_n * 20)
            draw.ellipse([nx - 45, ny - 22, nx + 45, ny + 22], fill=(51, 65, 85))
    elif progreso < 0.72:
        for i in range(8):
            ang = (i * 45 + t * 18) * math.pi / 180
            rx = int(cx + math.cos(ang) * 125)
            ry = int(cy + math.sin(ang) * 125)
            draw.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=(251, 191, 36))
    else:
        horizonte = int(h * 0.56)
        draw.polygon([(0, horizonte + 90), (int(w * 0.28), horizonte - 20), (int(w * 0.58), horizonte + 90)], fill=(30, 41, 59))
        draw.polygon([(int(w * 0.42), horizonte + 90), (int(w * 0.75), horizonte - 30), (w, horizonte + 90)], fill=(24, 34, 52))

    resp_y = int(math.sin(t * 2.8) * 5)
    hx, hy = cx, cy + resp_y

    # Torso y cabeza
    draw.pieslice([cx - 105, cy + 75 + resp_y, cx + 105, cy + 240 + resp_y], 180, 360, fill=(248, 250, 252), outline=(30, 41, 59), width=4)
    draw.ellipse([hx - 66, hy - 66, hx + 66, hy + 66], fill=(255, 255, 255), outline=(30, 41, 59), width=5)

    # Ojos con parpadeo
    parpadeo = (frame_idx % int(fps * 3.5)) < 2
    ojo_y = hy - 11
    if parpadeo:
        draw.line([hx - 31, ojo_y, hx - 12, ojo_y], fill=(15, 23, 42), width=4)
        draw.line([hx + 12, ojo_y, hx + 31, ojo_y], fill=(15, 23, 42), width=4)
    else:
        draw.ellipse([hx - 28, ojo_y - 7, hx - 14, ojo_y + 7], fill=(15, 23, 42))
        draw.ellipse([hx + 14, ojo_y - 7, hx + 28, ojo_y + 7], fill=(15, 23, 42))

    # Cejas
    if progreso < 0.35:
        draw.line([hx - 33, ojo_y - 15, hx - 12, ojo_y - 21], fill=(15, 23, 42), width=4)
        draw.line([hx + 12, ojo_y - 21, hx + 33, ojo_y - 15], fill=(15, 23, 42), width=4)
    else:
        draw.arc([hx - 33, ojo_y - 24, hx - 10, ojo_y - 9], 180, 360, fill=(15, 23, 42), width=4)
        draw.arc([hx + 10, ojo_y - 24, hx + 33, ojo_y - 9], 180, 360, fill=(15, 23, 42), width=4)

    # Boca hablando
    boca_y = hy + 23
    apertura = abs(math.sin(t * 13.5)) * 12
    if apertura > 3:
        draw.ellipse([hx - 13, boca_y - apertura / 2, hx + 13, boca_y + apertura / 2], fill=(15, 23, 42))
    else:
        draw.arc([hx - 17, boca_y - 5, hx + 17, boca_y + 8], 10, 170, fill=(15, 23, 42), width=4)

    # Barra progreso
    draw.rectangle([0, 0, int(w * progreso), 10], fill=(245, 158, 11))

    # Subtítulo
    if texto_actual:
        lineas = textwrap.wrap(texto_actual.upper(), width=19 if w < h else 34)
        bloque = "\n".join(lineas[:3])
        sub_y = int(h * 0.77)

        bbox = draw.multiline_textbbox((w // 2, sub_y), bloque, font=font_sub, align="center", anchor="mm")
        pad = 16
        draw.rounded_rectangle(
            [bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad],
            radius=14, fill=(11, 17, 32), outline=(245, 158, 11), width=3
        )
        draw.multiline_text((w // 2, sub_y), bloque, font=font_sub, fill=(255, 255, 255), align="center", anchor="mm")

    return img

def generar_video_animado_mp4(guion, ruta_audio, ruta_salida, duracion_seg, horizontal=False):
    w, h = (960, 540) if horizontal else (540, 960)
    fps = 8
    total_frames = int((duracion_seg + 0.5) * fps)

    try:
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34 if w < h else 32)
    except Exception:
        font_sub = ImageFont.load_default()

    palabras = guion.split()
    bloques = [" ".join(palabras[i:i + 4]) for i in range(0, len(palabras), 4)]
    frames_por_bloque = max(total_frames // max(len(bloques), 1), 1)

    # Incluye música ambiental suave generada directo por FFmpeg en 0.1 seg (cero copyright)
    comando = [
        FFMPEG_EXE, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-i", ruta_audio,
        "-f", "lavfi", "-t", str(duracion_seg + 1),
        "-i", "anoisesrc=color=pink:amplitude=0.012",
        "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        ruta_salida
    ]

    proceso = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f_idx in range(total_frames):
        idx_bloque = min(f_idx // frames_por_bloque, len(bloques) - 1) if bloques else 0
        texto_frase = bloques[idx_bloque] if bloques else ""
        frame_img = dibujar_escena_turbo(f_idx, fps, duracion_seg, texto_frase, w, h, font_sub)
        proceso.stdin.write(frame_img.tobytes())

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
        Actúa como un amigo sabio, psicólogo cristiano y consejero cercano que habla con mucha calma, sencillez y cariño.
        Situación de hoy: {situacion}.
        Idioma: {'Español natural y cotidiano' if idioma == 'es' else 'Inglés (USA) natural, cálido y cotidiano'}.
        Extensión del guion: {ext}

        REGLAS DE ESTILO PARA QUE SUENE 100% HUMANO Y SUAVE AL ESCUCHAR:
        - Usa palabras sencillas y cotidianas, como si estuvieras platicando tomando un café con alguien que necesita ánimo.
        - Evita palabras rebuscadas o sermones regañones. Habla con empatía y paz.
        - Estructura:
          1. Empieza validando lo que siente la persona hoy (primeros 4 segundos).
          2. Comparte 1 o 2 versículos bíblicos (Reina-Valera 1960 en español / ESV en inglés) explicados en palabras súper simples.
          3. Da 3 consejos prácticos y fáciles de hacer hoy mismo.
          4. Cierra con una oración corta y suave, invitando a guardar el video o enviárselo a alguien que lo necesite.
        - Escribe ÚNICAMENTE el texto que se leerá en voz alta (sin emojis, sin títulos ni corchetes).

        Devuelve un JSON estricto con estas 4 claves:
        1. "titulo": Título sencillo, cálido y llamativo para YouTube (máximo 60 caracteres).
        2. "guion": El texto completo listo para narrar.
        3. "descripcion": Descripción cálida con el versículo clave, resumen, este enlace: {ENLACE_MONETIZACION} y 6 hashtags (#PazMental #Fe #ConsejosBiblicos #SaludEmocional #Dios #Shorts).
        4. "texto_portada": Frase corta de máximo 4 palabras para la portada.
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

        ruta_video = f"static/videos/animacion_{uid}.mp4"
        exito = generar_video_animado_mp4(resultado["guion"], ruta_audio, ruta_video, segundos_totales, horizontal=es_largo)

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
