import json
from pathlib import Path
from urllib.parse import urlparse

from flask import current_app

DATA_DIR = Path(__file__).parent / "data"

REQUIRED_RESOURCE_FIELDS = {
    "id", "name", "url", "type", "category", "tags", "description", "featured", "status"
}


def load_json(filename):
    try:
        with (DATA_DIR / filename).open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError(f"{filename} must contain a JSON array")
        return data
    except (OSError, json.JSONDecodeError, ValueError) as error:
        current_app.logger.warning("Could not load catalog %s: %s", filename, error)
        return []


def valid_resource(resource):
    parsed = urlparse(resource.get("url", ""))
    return (
        parsed.scheme in {"http", "https"}
        and bool(parsed.netloc)
        and " " not in parsed.netloc
    )


def validate_catalog():
    categories = load_json("categories.json")
    games = load_json("games.json")
    websites = load_json("websites.json")
    category_ids = [category["id"] for category in categories if isinstance(category, dict) and category.get("id")]
    resources = games + websites
    errors = []

    if len(category_ids) != len(set(category_ids)):
        errors.append("Category IDs must be unique")

    for category in categories:
        if not isinstance(category, dict):
            errors.append("Every category must be an object")
        elif not {"id", "name", "icon", "order"}.issubset(category):
            errors.append(f"Category {category.get('id', '<unknown>')} is missing required fields")
        elif not isinstance(category["order"], int):
            errors.append(f"Category {category.get('id', '<unknown>')} order must be an integer")

    ids = [resource.get("id") for resource in resources if isinstance(resource, dict)]
    if len(ids) != len(set(ids)):
        errors.append("Resource IDs must be unique")

    for resource in resources:
        if not isinstance(resource, dict):
            errors.append("Every catalog resource must be an object")
            continue
        missing = REQUIRED_RESOURCE_FIELDS - resource.keys()
        if missing:
            errors.append(f"{resource.get('id', '<unknown>')} is missing: {', '.join(sorted(missing))}")
        if not isinstance(resource.get("tags"), list) or not all(isinstance(tag, str) for tag in resource.get("tags", [])):
            errors.append(f"{resource.get('id', '<unknown>')} tags must be a string list")
        if not isinstance(resource.get("featured"), bool):
            errors.append(f"{resource.get('id', '<unknown>')} featured must be a boolean")
        if resource.get("type") not in {"game", "website"}:
            errors.append(f"{resource.get('id', '<unknown>')} has an invalid type")
        if resource.get("status") not in {"active", "unverified"}:
            errors.append(f"{resource.get('id', '<unknown>')} has an invalid status")
        if resource.get("category") not in category_ids:
            errors.append(f"{resource.get('id', '<unknown>')} has an unknown category")
        if not valid_resource(resource):
            errors.append(f"{resource.get('id', '<unknown>')} has an invalid URL")

    for game in games:
        if isinstance(game, dict) and game.get("type") != "game":
            errors.append(f"{game.get('id', '<unknown>')} should be stored in games.json as a game")
    for website in websites:
        if isinstance(website, dict) and website.get("type") != "website":
            errors.append(f"{website.get('id', '<unknown>')} should be stored in websites.json as a website")

    if errors:
        raise ValueError("Invalid GITB catalog: " + "; ".join(errors))
    return games, websites, categories


def load_resources():
    games, websites, _ = validate_catalog()
    return games + websites


def load_catalog_safely():
    try:
        return validate_catalog()
    except (ValueError, TypeError, KeyError) as error:
        current_app.logger.warning("Catalog validation failed: %s", error)
        return [], [], []
