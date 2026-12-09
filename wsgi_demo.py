from datetime import datetime, timezone
from pathlib import Path
import json
from urllib.parse import parse_qs


def application(environ, start_response):
    if environ.get("PATH_INFO") == "/sample.html":
        file_path = Path(__file__).resolve().parent / "static" / "sample.html"
        response = file_path.read_bytes()

        start_response(
            "200 OK",
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(response))),
            ],
        )

        return [response]
    if environ.get("PATH_INFO") == "/benchmark/dynamic/":
        timestamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")

        response = (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '    <meta charset="UTF-8">\n'
            "    <title>Sample page</title>\n"
            "</head>\n"
            "<body>\n"
            "    <h1>AskPupkin</h1>\n"
            f"    <p>{timestamp}</p>\n"
            "</body>\n"
            "</html>\n"
        ).encode("utf-8")

        start_response(
            "200 OK",
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(response))),
            ],
        )

        return [response]
    get_params = parse_qs(
        environ.get("QUERY_STRING", ""),
        keep_blank_values=True,
    )

    post_params = {}

    if environ.get("REQUEST_METHOD") == "POST":
        content_length = int(environ.get("CONTENT_LENGTH") or 0)
        body = environ["wsgi.input"].read(content_length)

        post_params = parse_qs(
            body.decode("utf-8"),
            keep_blank_values=True,
        )

    response = json.dumps(
        {
            "GET": get_params,
            "POST": post_params,
        },
        ensure_ascii=False,
        indent=4,
    ).encode("utf-8")

    start_response(
        "200 OK",
        [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(response))),
        ],
    )

    return [response]