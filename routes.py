import math

from flask import Blueprint, current_app, render_template, request, send_from_directory

from catalog import load_catalog_safely

routes = Blueprint("routes", __name__)


@routes.route("/")
def index():
    games, websites, categories = load_catalog_safely()
    resources = games + websites
    featured = [resource for resource in resources if resource.get("featured")]
    category_names = {category["id"]: category["name"] for category in categories}
    collections = []
    for category in categories:
        category_resources = [
            resource for resource in resources
            if resource.get("category") == category["id"] and resource.get("type") == "game"
        ][:6]
        if category_resources:
            collections.append({
                "id": category["id"],
                "name": category["name"],
                "resources": category_resources,
            })
    return render_template(
        "index.html",
        featured_resources=featured[:6],
        categories=categories,
        category_names=category_names,
        collections=collections,
    )


@routes.route("/google164e75b51e8f2f1b.html")
def google_site_verification():
    return send_from_directory(current_app.root_path, "google164e75b51e8f2f1b.html")


@routes.route("/directory")
def directory():
    games, websites, categories = load_catalog_safely()
    resources = games + websites
    categories.sort(key=lambda item: item["order"])
    query = request.args.get("q", "", type=str).strip()
    resource_type = request.args.get("type", "all").strip().lower()
    category = request.args.get("category", "all").strip().lower()

    type_aliases = {"games": "game", "websites": "website"}
    resource_type = type_aliases.get(resource_type, resource_type)
    valid_types = {"all", "game", "website"}
    valid_categories = {"all", *(item["id"] for item in categories)}
    if resource_type not in valid_types:
        resource_type = "all"
    if category not in valid_categories:
        category = "all"

    category_names = {item["id"]: item["name"] for item in categories}
    filtered = []
    for resource in resources:
        category_id = resource.get("category", "")
        searchable = " ".join([
            resource.get("name", ""),
            resource.get("description", ""),
            resource.get("url", ""),
            category_id,
            category_names.get(category_id, ""),
            " ".join(resource.get("tags", [])),
        ]).lower()
        normalized_query = query.lower()
        type_matches = resource_type == "all" or resource.get("type") == resource_type
        category_matches = category == "all" or resource.get("category") == category
        search_matches = not normalized_query or normalized_query in searchable
        if type_matches and category_matches and search_matches:
            filtered.append(resource)

    grouped = []
    for category_item in categories:
        category_resources = [item for item in filtered if item.get("category") == category_item["id"]]
        if category_resources and category == "all":
            grouped.append({
                "id": category_item["id"],
                "name": category_item["name"],
                "resources": category_resources[:20],
                "show_all": True,
            })

    page = request.args.get("page", 1, type=int)
    if page < 1:
        page = 1

    pagination = None
    if category != "all":
        category_resources = [
            item for item in filtered if item.get("category") == category
        ]
        page_size = 100
        show_all = request.args.get("show_all") == "1"
        if show_all:
            start = 0
            end = len(category_resources)
        else:
            total_pages = max(1, math.ceil(len(category_resources) / page_size))
            page = min(page, total_pages)
            start = (page - 1) * page_size
            end = start + page_size
        category_name = category_names.get(category, category)
        grouped = [{
            "id": category,
            "name": category_name,
            "resources": category_resources[start:end],
            "show_all": False,
        }] if category_resources else []
        if not show_all:
            pagination = {
                "page": page,
                "pages": total_pages,
                "has_prev": page > 1,
                "has_next": page < total_pages,
            }

    return render_template(
        "directory.html",
        categories=categories,
        grouped_resources=grouped,
        query=query,
        resource_type=resource_type,
        category=category,
        page=page,
        pagination=pagination,
    )


@routes.route("/contribute")
def contribute():
    return render_template("contribute.html")


@routes.route("/about")
def about():
    return render_template("about.html")


@routes.route("/health")
def health():
    return {"status": "ok"}
