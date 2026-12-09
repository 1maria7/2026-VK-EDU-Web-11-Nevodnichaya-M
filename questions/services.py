from django.core.cache import cache

from .models import Tag, best_members


POPULAR_TAGS_KEY = "popular_tags"
BEST_MEMBERS_KEY = "best_members"


def refresh_popular_tags():
    data = list(
        Tag.objects.popular().values(
            "name", "questions_count"
        )
    )

    cache.set(POPULAR_TAGS_KEY, data)

    return data


def refresh_best_members():
    data = best_members()

    cache.set(BEST_MEMBERS_KEY, data)

    return data


def get_popular_tags():
    data = cache.get(POPULAR_TAGS_KEY)

    if data is None:
        data = refresh_popular_tags()

    return data


def get_best_members():
    data = cache.get(BEST_MEMBERS_KEY)

    if data is None:
        data = refresh_best_members()

    return data