import pytest
from app import app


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
