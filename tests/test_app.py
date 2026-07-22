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

    response = client.post('/', data={'video_url': 'https://youtube.com/watch?v=abc', 'file_name': 'demo', 'quality': '1080'})

    assert response.status_code == 200
    assert captured['format'].startswith('bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]')
    assert captured['merge_output_format'] == 'mp4'
    assert response.mimetype == 'video/mp4'
    assert 'attachment' in response.headers.get('Content-Disposition', '').lower()
