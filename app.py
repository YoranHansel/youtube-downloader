import os
import re
import shutil
import tempfile

from flask import Flask, render_template_string, request, send_file
from yt_dlp import YoutubeDL

app = Flask(__name__)

HTML_TEMPLATE = """
<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>youtube-downloader</title>
    <style>
      body { font-family: Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 0; }
      .container { max-width: 720px; margin: 80px auto; padding: 32px; background: #111827; border-radius: 16px; box-shadow: 0 20px 40px rgba(0,0,0,0.3); }
      h1 { margin-top: 0; }
      form { display: flex; flex-direction: column; gap: 16px; }
      label { font-weight: 600; }
      input, select { padding: 12px; border-radius: 8px; border: 1px solid #64748b; background: #0f172a; color: #f8fafc; }
      button { padding: 12px 16px; border: none; border-radius: 8px; background: #2563eb; color: white; cursor: pointer; font-size: 16px; }
      .message { margin-top: 16px; padding: 12px; border-radius: 8px; background: #1e293b; }
    </style>
  </head>
  <body>
    <div class="container">
      <h1>youtube-downloader</h1>
      <p>Insira o link do vídeo e escolha o nome do arquivo final.</p>
      <form method="post">
        <label for="video_url">Link do vídeo</label>
        <input id="video_url" name="video_url" type="url" placeholder="https://www.youtube.com/watch?v=..." required>
        <label for="file_name">Nome do arquivo</label>
        <input id="file_name" name="file_name" type="text" placeholder="meu-video" required>
        <label for="quality">Qualidade</label>
        <select id="quality" name="quality">
          <option value="1080">1080p</option>
          <option value="720">720p</option>
          <option value="480">480p</option>
          <option value="best">Melhor disponível</option>
        </select>
        <button type="submit">Baixar vídeo</button>
      </form>
      {% if message %}
        <div class="message">{{ message }}</div>
      {% endif %}
    </div>
  </body>
</html>
"""


def sanitize_filename(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9._-]+", "-", name.strip())
    name = name.strip(".-")
    return name or "video"


def is_ffmpeg_installed() -> bool:
    ffmpeg = shutil.which('ffmpeg')
    return ffmpeg is not None


def get_ffmpeg_path() -> str | None:
    possible_paths = [
        shutil.which('ffmpeg'),
        os.path.join(os.getenv('ProgramFiles', ''), 'ffmpeg', 'bin', 'ffmpeg.exe'),
        os.path.join(os.getenv('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Packages', 'Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe', 'ffmpeg-8.1.2-full_build', 'bin', 'ffmpeg.exe'),
        os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Microsoft', 'WinGet', 'Packages', 'Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe', 'ffmpeg-8.1.2-full_build', 'bin', 'ffmpeg.exe'),
    ]
    for path in possible_paths:
        if path and os.path.exists(path):
            return path
    return None


def get_ffprobe_path() -> str | None:
    possible_paths = [
        shutil.which('ffprobe'),
        os.path.join(os.getenv('ProgramFiles', ''), 'ffmpeg', 'bin', 'ffprobe.exe'),
        os.path.join(os.getenv('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Packages', 'Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe', 'ffmpeg-8.1.2-full_build', 'bin', 'ffprobe.exe'),
        os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Microsoft', 'WinGet', 'Packages', 'Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe', 'ffmpeg-8.1.2-full_build', 'bin', 'ffprobe.exe'),
    ]
    for path in possible_paths:
        if path and os.path.exists(path):
            return path
    return None


@app.route('/', methods=['GET', 'POST'])
def index():
    message = None
    if request.method == 'POST':
        video_url = request.form.get('video_url', '').strip()
        file_name = request.form.get('file_name', '').strip()
        quality = request.form.get('quality', '1080')

        if not video_url:
            return render_template_string(HTML_TEMPLATE, message='Por favor, insira um link do vídeo.')

        if not file_name:
            file_name = 'video'

        sanitized_name = sanitize_filename(file_name)
        temp_dir = tempfile.mkdtemp(prefix='yt-dlp-', dir=tempfile.gettempdir())
        output_template = os.path.join(temp_dir, f'{sanitized_name}.%(ext)s')

        quality_map = {
            '1080': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[ext=mp4]/best',
            '720': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[ext=mp4]/best',
            '480': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best[ext=mp4]/best',
            'best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        }

        selected_format = quality_map.get(quality, quality_map['best'])
        ffmpeg_path = get_ffmpeg_path()
        ffprobe_path = get_ffprobe_path()
        use_ffmpeg = bool(ffmpeg_path and ffprobe_path)
        if use_ffmpeg:
            format_string = selected_format
            merge_output_format = 'mp4'
        else:
            format_string = quality_map.get(quality, quality_map['best']).split('+')[0]
            merge_output_format = None

        ydl_opts = {
            'outtmpl': output_template,
            'quiet': True,
            'noplaylist': True,
            'format': format_string,
            'no_warnings': True,
            'prefer_ffmpeg': use_ffmpeg,
            'postprocessors': [],
            'socket_timeout': 30,
            'retries': 3,
            'restrictfilenames': False,
            'merge_output_format': merge_output_format,
            'ffmpeg_location': ffmpeg_path,
            'ffprobe_location': ffprobe_path,
        }

        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(video_url, download=True)
            title = info.get('title', sanitized_name) if isinstance(info, dict) else sanitized_name
            final_name = sanitize_filename(title)
            downloaded_file = None
            selected_resolution = 'desconhecida'
            for entry in os.listdir(temp_dir):
                if entry.startswith(f'{sanitized_name}.') or entry.startswith(f'{final_name}.'):
                    downloaded_file = os.path.join(temp_dir, entry)
                    break

            if not downloaded_file:
                for entry in os.listdir(temp_dir):
                    if entry.endswith(('.mp4', '.m4a', '.webm', '.mkv', '.avi')):
                        downloaded_file = os.path.join(temp_dir, entry)
                        break

            if not downloaded_file:
                raise FileNotFoundError('Arquivo não encontrado após o download.')

            if isinstance(info, dict):
                formats = info.get('formats', [])
                selected_format = None
                for fmt in formats:
                    if fmt.get('ext') == 'mp4' and fmt.get('vcodec') not in ('none', None):
                        if fmt.get('height'):
                            selected_format = fmt
                            selected_resolution = f"{fmt.get('height')}p"
                            break
                if selected_format is None and formats:
                    selected_format = formats[0]
                    selected_resolution = str(selected_format.get('height') or 'desconhecida')

            download_name = f'{sanitized_name}{os.path.splitext(downloaded_file)[1]}'
            final_path = os.path.join(temp_dir, download_name)
            os.rename(downloaded_file, final_path)
            return send_file(final_path, as_attachment=True, download_name=download_name)
        except Exception as exc:
            message = f'Falha ao baixar o vídeo: {exc}'
            return render_template_string(HTML_TEMPLATE, message=message)

    return render_template_string(HTML_TEMPLATE, message=message)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)
