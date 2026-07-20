"""Helpers for parsing pagination/sorting query params and building meta."""
from flask import request


def parse_pagination_args():
    """Read page, page_size, sort_by, sort_order, keyword from the query string."""
    try:
        page = max(int(request.args.get("page", 1)), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(request.args.get("page_size", 20))
    except (TypeError, ValueError):
        page_size = 20
    page_size = min(max(page_size, 1), 100)

    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")
    sort_direction = -1 if sort_order.lower() != "asc" else 1
    keyword = request.args.get("keyword", "").strip()

    return {
        "page": page,
        "page_size": page_size,
        "skip": (page - 1) * page_size,
        "sort_by": sort_by,
        "sort_direction": sort_direction,
        "keyword": keyword,
    }


def build_pagination_meta(total_count, page, page_size):
    """Build a meta dict describing the current page of results."""
    total_pages = (total_count + page_size - 1) // page_size if page_size else 0
    return {
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
