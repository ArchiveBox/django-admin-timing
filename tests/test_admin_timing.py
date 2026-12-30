import os
import re
import subprocess
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from secrets import token_urlsafe

import requests

PATH = "/admin/auth/group/"


def assert_metrics(response):
    assert response.status_code == 200
    header = response.headers["Server-Timing"]
    assert re.fullmatch(
        r"admin_prepare;dur=\d+\.\d, admin_prepare_cpu;dur=\d+\.\d, "
        r"admin_render;dur=\d+\.\d, admin_render_cpu;dur=\d+\.\d"
        r"(?:, admin_prepare_runnable;dur=\d+\.\d)?(?:, admin_render_runnable;dur=\d+\.\d)?",
        header,
    )
    assert set(response.headers["Cache-Control"].replace(" ", "").split(",")) >= {"private", "no-store"}


def test_admin_timing(live_server, django_user_model, tmp_path):
    url = live_server.url + PATH
    login = live_server.url + "/admin/login/"
    with requests.Session() as session:
        user = os.environ.get("USER") or "admin"
        password = token_urlsafe()
        django_user_model.objects.create_superuser(username=user, password=password)
        denied = session.get(url, headers={"X-Admin-Timing": "1"}, allow_redirects=False)
        assert denied.status_code == 302 and "Server-Timing" not in denied.headers
        page = session.get(login)
        csrf = re.search('name="csrfmiddlewaretoken" value="([^"]+)"', page.text)
        assert csrf
        result = session.post(login, data={"username": user, "password": password, "csrfmiddlewaretoken": csrf[1], "next": "/admin/"})
        assert result.url == live_server.url + "/admin/"
        plain = session.get(url)
        assert plain.status_code == 200 and "Server-Timing" not in plain.headers
        measured = session.get(url + "?_admin_timing=1")
        assert_metrics(measured)
        assert "_admin_timing" not in measured.text
        form = session.get(url + "add/", headers={"X-Admin-Timing": "1"})
        assert_metrics(form)
        assert 'name="permissions"' in form.text
        if output := os.environ.get("SCREENSHOT_DIR"):
            # curl uses the logged-in session from disk so no credential appears
            # in either the displayed command or its response headers.
            assert "Set-Cookie" not in measured.headers and "Set-Cookie" not in form.headers
            cookies = MozillaCookieJar(str(tmp_path / "cookies"))
            for cookie in session.cookies:
                cookies.set_cookie(cookie)
            cookies.save(ignore_discard=True)
            script = Path(__file__).with_name("screenshots.sh").resolve()
            subprocess.run(["bash", script, url, Path(output).resolve()], cwd=tmp_path, check=True)


def test_admin_filters(admin_client, settings):
    settings.ADMIN_TIMING_HEADER = "X-Django-Admin-Timing"
    assert "Server-Timing" not in admin_client.get(PATH, headers={"X-Admin-Timing": "1"})
    assert_metrics(admin_client.get(PATH, headers={"X-Django-Admin-Timing": "1"}))
    query = admin_client.get(PATH, {"q": "admin", "_admin_timing": "1"})
    assert_metrics(query)
    assert query.wsgi_request.get_full_path() == PATH + "?q=admin"
    assert query.context_data["admin_timing_clean_url"] == PATH + "?q=admin"
    assert "Server-Timing" not in admin_client.post(PATH + "add/", {"name": ""}, headers={"X-Django-Admin-Timing": "1"})
