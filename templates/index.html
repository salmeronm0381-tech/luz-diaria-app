<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Estudio Pro - Fábrica de Videos Cristianos</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 16px; display: flex; justify-content: center; }
    .container { max-width: 620px; width: 100%; background: #1e293b; padding: 22px; border-radius: 16px; border: 1px solid #334155; }
    h1 { font-size: 1.4rem; margin-top: 0; color: #fbbf24; }
    label { display: block; margin-top: 12px; font-size: 0.9rem; color: #cbd5e1; }
    select, input, button { width: 100%; padding: 12px; border-radius: 10px; border: none; font-size: 1rem; margin-top: 6px; box-sizing: border-box; }
    select, input { background: #0f172a; color: #fff; border: 1px solid #475569; }
    .fila { display: flex; gap: 10px; }
    .fila > div { flex: 1; }
    .btn-main { background: linear-gradient(90deg, #d97706, #f59e0b); color: #0f172a; font-weight: bold; margin-top: 18px; cursor: pointer; }
    .btn-main:disabled { opacity: 0.6; cursor: wait; }
    .badge-ok { background: #065f46; color: #6ee7b7; padding: 8px 12px; border-radius: 8px; font-weight: bold; text-align: center; margin-top: 14px; }
    .bloque { background: #0f172a; padding: 14px; border-radius: 10px; margin-top: 14px; border: 1px solid #334155; }
    .bloque-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .btn-copy { width: auto; padding: 6px 12px; font-size: 0.85rem; background: #2563eb; color: #fff; margin: 0; cursor: pointer; }
    pre { white-space: pre-wrap; font-family: inherit; margin: 0; font-size: 0.95rem; color: #e2e8f0; }
    video, audio { width: 100%; margin-top: 8px; border-radius: 10px; background: #000; }
    .btn-dl { display: block; text-align: center; background: #10b981; color: #fff; text-decoration: none; padding: 12px; border-radius: 8px; font-weight: bold; margin-top: 8px; }
    .btn-wa { display: block; text-align: center; background: #16a34a; color: #fff; text-decoration: none; padding: 12px; border-radius: 10px; font-weight: bold; margin-top: 14px; }
    .portada-preview { max-width: 240px; border-radius: 8px; border: 2px solid #f59e0b; display: block; margin: 8px auto; }
  </style>
</head>
<body>
  <div class="container">
    <h1>🕊️ Fábrica Automática de Videos</h1>
    <p style="font-size:0.9rem; color:#94a3b8;">Te entrega el video .MP4 ya terminado con voz suave, subtítulos, portada y descripción.</p>

    <label>Elige una situación de la vida:</label>
    <select id="categoria">
      <option value="ansiedad">🌿 Ansiedad, sobrepensamiento o miedo</option>
      <option value="finanzas">💼 Deudas, trabajo y provisión financiera</option>
      <option value="familia">🏡 Paz en el matrimonio y la familia</option>
      <option value="perdon">🤍 Cómo perdonar y sanar heridas emocionales</option>
      <option value="fe">🔥 Fortalecer la fe cuando Dios parece en silencio</option>
      <option value="decisiones">🧭 Cómo tomar decisiones sabias</option>
      <option value="hijos">👨‍👩‍👧‍👦 Guiar y orar por los hijos</option>
      <option value="duelo">🕊️ Consuelo tras una pérdida o duelo</option>
    </select>

    <label>O escribe una situación específica (opcional):</label>
    <input type="text" id="temaLibre" placeholder="Ej: Qué hacer cuando te sientes solo...">

    <div class="fila">
      <div>
        <label>Formato:</label>
        <select id="duracion">
          <option value="short">⚡ Vertical 9:16 (+1 min Shorts/TikTok)</option>
          <option value="largo">🎥 Horizontal 16:9 (YouTube Largo)</option>
        </select>
      </div>
      <div>
        <label>Voz de Estudio:</label>
        <select id="genero">
          <option value="hombre">🎙️ Hombre (Suave)</option>
          <option value="mujer">🎙️ Mujer (Cálida)</option>
        </select>
      </div>
    </div>

    <label>Idioma:</label>
    <select id="idioma">
      <option value="es">🇪🇸 Español</option>
      <option value="en">🇺🇸 Inglés (USA)</option>
    </select>

    <button id="btnCrear" class="btn-main" onclick="generarMensaje()">🎬 Fabricar Video Completo Ahora</button>
    <p id="status" style="text-align:center; color:#fbbf24; margin-top:12px;"></p>

    <div id="resultados" style="display:none;">
      <div id="badgeDuracion" class="badge-ok"></div>

      <div class="bloque" id="bloqueVideo">
        <div class="bloque-header"><strong>🎬 Tu Video .MP4 Listo para Publicar</strong></div>
        <video id="videoPlayer" controls></video>
        <a id="btnVideo" class="btn-dl" style="background:#ef4444; font-size:1.05rem;" download="video_listo_publicar.mp4">⬇️ DESCARGAR VIDEO .MP4 TERMINADO</a>
      </div>

      <div class="bloque">
        <div class="bloque-header"><strong>🖼️ Portada / Miniatura Lista</strong></div>
        <img id="imgPortada" class="portada-preview" alt="Portada generada">
        <a id="btnPortada" class="btn-dl" style="background:#d97706;" download="portada_youtube.jpg">⬇️ Descargar Portada</a>
      </div>

      <div class="bloque">
        <div class="bloque-header"><strong>📋 Título del Video</strong><button class="btn-copy" onclick="copiar('titulo')">Copiar</button></div>
        <pre id="titulo"></pre>
      </div>

      <div class="bloque">
        <div class="bloque-header"><strong>📝 Descripción + Versículo + Hashtags</strong><button class="btn-copy" onclick="copiar('descripcion')">Copiar</button></div>
        <pre id="descripcion"></pre>
      </div>

      <div class="bloque">
        <div class="bloque-header"><strong>🎙️ Respaldo (Audio MP3 y Subtítulos .SRT)</strong></div>
        <audio id="audioPlayer" controls></audio>
        <a id="btnAudio" class="btn-dl" download="audio.mp3">⬇️ Descargar Solo Audio MP3</a>
        <a id="btnSrt" class="btn-dl" style="background:#0284c7;" download="subtitulos.srt">⬇️ Descargar Subtítulos .SRT</a>
      </div>

      <a id="btnWhatsapp" class="btn-wa" target="_blank">📲 Enviarme Título y Descripción a WhatsApp</a>
    </div>
  </div>

  <script>
    async function generarMensaje() {
      const btn = document.getElementById("btnCrear");
      const status = document.getElementById("status");
      const resDiv = document.getElementById("resultados");

      btn.disabled = true;
      resDiv.style.display = "none";
      status.innerText = "⏳ Grabando voz, descargando clips y armando tu video .MP4... (tarda ~25 seg)";

      try {
        const resp = await fetch("/api/generar-mensaje", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            categoria: document.getElementById("categoria").value,
            tema_libre: document.getElementById("temaLibre").value,
            duracion: document.getElementById("duracion").value,
            genero: document.getElementById("genero").value,
            idioma: document.getElementById("idioma").value
          })
        });
        const data = await resp.json();

        if (data.ok) {
          status.innerText = "✅ ¡Video fabricado! Descárgalo y súbelo directo a YouTube y TikTok.";
          document.getElementById("badgeDuracion").innerText =
            `⏱️ Duración: ${data.duracion_real} ${data.apto_monetizar ? '• ✅ Apto para monetizar (+1 min)' : ''}`;

          const bloqueVideo = document.getElementById("bloqueVideo");
          if (data.video_url) {
            document.getElementById("videoPlayer").src = data.video_url;
            document.getElementById("btnVideo").href = data.video_url;
            bloqueVideo.style.display = "block";
          } else {
            bloqueVideo.style.display = "none";
          }

          document.getElementById("audioPlayer").src = data.audio_url;
          document.getElementById("btnAudio").href = data.audio_url;
          document.getElementById("btnSrt").href = data.srt_url;

          document.getElementById("imgPortada").src = data.portada_url;
          document.getElementById("btnPortada").href = data.portada_url;

          document.getElementById("titulo").innerText = data.titulo;
          document.getElementById("descripcion").innerText = data.descripcion;

          const textoWa = encodeURIComponent(`*${data.titulo}*\n\n${data.descripcion}`);
          document.getElementById("btnWhatsapp").href = `https://wa.me{textoWa}`;

          resDiv.style.display = "block";
        } else {
          status.innerText = "❌ Error: " + data.error;
        }
      } catch (e) {
        status.innerText = "❌ Error de conexión (si elegiste video largo, asegúrate de poner --timeout 180 en Render).";
      } finally {
        btn.disabled = false;
      }
    }

    function copiar(id) {
      navigator.clipboard.writeText(document.getElementById(id).innerText);
      alert("¡Copiado!");
    }
  </script>
</body>
</html>
