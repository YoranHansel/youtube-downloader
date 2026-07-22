import os

import pytest
import app as app_module

app = app_module.app


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def test_home_page_renders_form(client):
    response = client.get('/')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'youtube-downloader' in html.lower()
    assert 'link do vídeo' in html.lower()


def test_download_requires_video_url(client):
    response = client.post('/', data={'video_url': '', 'file_name': 'meu-video'})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'insira um link' in html.lower()


def test_download_uses_quality_based_video_audio_merge(client, monkeypatch):
    captured = {}

    class FakeYoutubeDL:
        def __init__(self, options):
            self.options = options

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def extract_info(self, url, download=True):
            captured['format'] = self.options['format']
            captured['merge_output_format'] = self.options['merge_output_format']
            output_path = self.options['outtmpl'].replace('%(ext)s', 'mp4')
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'wb') as handle:
                handle.write(b'fake-video-data')
            return {'title': 'demo-video'}

    monkeypatch.setattr(app_module, 'YoutubeDL', FakeYoutubeDL)
    monkeypatch.setattr(app_module, 'get_ffmpeg_path', lambda: r'C:\ffmpeg\bin\ffmpeg.exe')
    monkeypatch.setattr(app_module, 'get_ffprobe_path', lambda: r'C:\ffmpeg\bin\ffprobe.exe')

    response = client.post('/', data={'video_url': 'https://youtube.com/watch?v=abc', 'file_name': 'demo', 'quality': '1080'})

    assert response.status_code == 200
    assert captured['format'].startswith('bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]')
    assert captured['merge_output_format'] == 'mp4'
    assert response.mimetype == 'video/mp4'
    assert 'attachment' in response.headers.get('Content-Disposition', '').lower()


def test_download_falls_back_to_video_only_when_ffmpeg_missing(client, monkeypatch):
    captured = {}

    class FakeYoutubeDL:
        def __init__(self, options):
            self.options = options

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def extract_info(self, url, download=True):
            captured['format'] = self.options['format']
            captured['merge_output_format'] = self.options['merge_output_format']
            output_path = self.options['outtmpl'].replace('%(ext)s', 'mp4')
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'wb') as handle:
                handle.write(b'fake-video-data')
            return {'title': 'demo-video'}

    monkeypatch.setattr(app_module, 'YoutubeDL', FakeYoutubeDL)
    monkeypatch.setattr(app_module, 'get_ffmpeg_path', lambda: None)
    monkeypatch.setattr(app_module, 'get_ffprobe_path', lambda: None)

    response = client.post('/', data={'video_url': 'https://youtube.com/watch?v=abc', 'file_name': 'demo', 'quality': '720'})

    assert response.status_code == 200
    assert captured['format'].startswith('bestvideo[height<=720][ext=mp4]')
    assert captured['merge_output_format'] is None
    assert response.mimetype == 'video/mp4'


def test_download_passes_explicit_ffmpeg_path_when_available(client, monkeypatch):
    captured = {}

    class FakeYoutubeDL:
        def __init__(self, options):
            self.options = options

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def extract_info(self, url, download=True):
            captured['ffmpeg_location'] = self.options.get('ffmpeg_location')
            captured['ffprobe_location'] = self.options.get('ffprobe_location')
            output_path = self.options['outtmpl'].replace('%(ext)s', 'mp4')
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'wb') as handle:
                handle.write(b'fake-video-data')
            return {'title': 'demo-video'}

    monkeypatch.setattr(app_module, 'YoutubeDL', FakeYoutubeDL)
    monkeypatch.setattr(app_module, 'get_ffmpeg_path', lambda: r'C:\ffmpeg\bin\ffmpeg.exe')
    monkeypatch.setattr(app_module, 'get_ffprobe_path', lambda: r'C:\ffmpeg\bin\ffprobe.exe')

    response = client.post('/', data={'video_url': 'https://youtube.com/watch?v=abc', 'file_name': 'demo', 'quality': '1080'})

    assert response.status_code == 200
    assert captured['ffmpeg_location'] == r'C:\ffmpeg\bin\ffmpeg.exe'
    assert captured['ffprobe_location'] == r'C:\ffmpeg\bin\ffprobe.exe'
