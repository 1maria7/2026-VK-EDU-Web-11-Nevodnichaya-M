from questions.services import get_popular_tags, get_best_members


def sidebar(request):
    return {
        "popular_tags": get_popular_tags(),
        "best_members": get_best_members(),
    }