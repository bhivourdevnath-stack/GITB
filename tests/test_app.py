import json
from pathlib import Path
from urllib.parse import urlparse

import catalog as catalog_module
from app import app, validate_catalog


DATA_DIR = Path(__file__).parent.parent / "data"


DATA_DIR = Path(__file__).parent.parent / "data"


def test_home_page():
    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200
    assert b"GITB" in response.data
    assert b"Agar.io" in response.data


def test_requested_games_are_featured_on_homepage():
    response = app.test_client().get("/")

    assert response.status_code == 200
    for game_name in (b"Geometry Dash", b"Web GTA", b"Buckshot Roulette", b"GTA Vice City"):
        assert game_name in response.data

    games = json.loads((DATA_DIR / "games.json").read_text(encoding="utf-8"))
    requested_urls = {
        "https://playgdweb.itch.io/geometry-dash",
        "https://teozeng.dev/web-gta/",
        "https://truffled.lol/iframe.html?url=/games/buckshot/index.html",
        "https://quenq.com/apps/vice-city/",
    }
    featured_urls = {
        game["url"] for game in games
        if game["featured"] and game["url"] in requested_urls
    }
    assert featured_urls == requested_urls


def test_google_site_verification_file_is_served_from_root():
    response = app.test_client().get("/google164e75b51e8f2f1b.html")

    assert response.status_code == 200
    assert response.data == b"google-site-verification: google164e75b51e8f2f1b.html"


def test_directory_page():
    client = app.test_client()
    response = client.get("/directory")

    assert response.status_code == 200
    assert b"Find your next browser game" in response.data


def test_directory_sections_have_show_all_links():
    response = app.test_client().get("/directory")

    assert response.status_code == 200
    assert b"Show all" in response.data
    assert b"/directory?category=action&amp;" in response.data


def test_action_category_pagination():
    client = app.test_client()

    first_page = client.get("/directory?category=action&page=1")
    second_page = client.get("/directory?category=action&page=2")

    assert first_page.status_code == 200
    assert second_page.status_code == 200
    assert b'aria-label="Directory pages"' in second_page.data
    assert b'aria-current="page"' in second_page.data


def test_contribute_page():
    client = app.test_client()
    response = client.get("/contribute")

    assert response.status_code == 200
    assert b"Help improve GITB" in response.data
    assert b"Valid URL" in response.data
    assert b"No duplicates" in response.data
    assert b"Submit a game link" in response.data
    assert b"issues/new?template=suggest-resource.yml" in response.data
    assert b"github.com/bhivourdevnath-stack/GameLink" in response.data


def test_catalog_schema_and_values():
    validate_catalog()

    games = json.loads((DATA_DIR / "games.json").read_text(encoding="utf-8"))
    websites = json.loads((DATA_DIR / "websites.json").read_text(encoding="utf-8"))
    resources = games + websites

    ids = [resource["id"] for resource in resources]
    assert len(ids) == len(set(ids))
    for resource in resources:
        parsed = urlparse(resource["url"])
        assert parsed.scheme in {"http", "https"}
        assert parsed.netloc


def test_directory_filters_catalog_data():
    client = app.test_client()

    response = client.get("/directory?q=krunker&type=game")
    assert response.status_code == 200
    assert b"Krunker.io" in response.data
    assert b"Agar.io" not in response.data

    response = client.get("/directory?type=games")
    assert response.status_code == 200
    assert b"Krunker.io" in response.data
    assert b"Poki" not in response.data

    response = client.get("/directory?type=websites")
    assert response.status_code == 200
    assert b"Poki" in response.data
    assert b"Krunker.io" not in response.data

    response = client.get("/directory?q=racing&type=games")
    assert response.status_code == 200
    assert b"Slope Game" in response.data

    response = client.get("/directory?category=not-a-category&type=invalid")
    assert response.status_code == 200
    assert b"Agar.io" in response.data


def test_directory_no_results_message():
    response = app.test_client().get("/directory?q=definitely-not-a-resource")

    assert response.status_code == 200
    assert b"No matching links found" in response.data


def test_malformed_catalog_fails_safely(monkeypatch, tmp_path):
    (tmp_path / "games.json").write_text("not json", encoding="utf-8")
    (tmp_path / "websites.json").write_text("[]", encoding="utf-8")
    (tmp_path / "categories.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(catalog_module, "DATA_DIR", tmp_path)
    client = app.test_client()

    assert client.get("/").status_code == 200
    assert client.get("/directory").status_code == 200


def test_games_use_genre_categories():
    games = json.loads((DATA_DIR / "games.json").read_text(encoding="utf-8"))
    valid_categories = {"action", "arcade", "puzzle", "strategy", "racing", "sports", "multiplayer"}

    assert all(game["category"] in valid_categories for game in games)
    assert all("PC Game" not in game["tags"] for game in games)
    assert b"BO1 Zombies" in app.test_client().get("/directory?category=action").data
    assert b"Browser Games" not in app.test_client().get("/directory").data


def test_propeloton_manager_is_in_directory():
    response = app.test_client().get("/directory?category=sports")

    assert response.status_code == 200
    assert b"ProPeloton Manager" in response.data


def test_catalog_categories_are_ordered():
    categories = json.loads((DATA_DIR / "categories.json").read_text(encoding="utf-8"))
    orders = [category["order"] for category in categories]

    assert len(orders) == len(set(orders))


def test_health_route():
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_unknown_route_uses_custom_404():
    client = app.test_client()
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert b"Page not found" in response.data
