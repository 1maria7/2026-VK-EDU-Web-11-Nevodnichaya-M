import jwt
import requests

from django.conf import settings
def get_connection_token(user):
    payload = {
        "sub": str(user.pk) if user.is_authenticated else "",
    }

    return jwt.encode(
        payload,
        settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY,
        algorithm="HS256",
    )


def publish_new_answer(question_id, answer_id):
    response = requests.post(
        settings.CENTRIFUGO_API_URL,
        headers={
            "X-API-Key": settings.CENTRIFUGO_HTTP_API_KEY,
        },
        json={
            "channel": f"questions:{question_id}",
            "data": {
                "answer_id": answer_id,
            },
        },
        timeout=5,
    )

    response.raise_for_status()

    result = response.json()

    if "error" in result:
        raise RuntimeError(f"Centrifugo API error: {result['error']}")