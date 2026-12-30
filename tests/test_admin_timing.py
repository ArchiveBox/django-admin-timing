import os
import re
import subprocess
from http.cookiejar import MozillaCookieJar
from pathlib import Path
from secrets import token_urlsafe

import pytest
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


@pytest.mark.django_db
@pytest.mark.parametrize("is_authenticated", (False, True))
def test_nonstaff_timing_query_never_emits_metrics(client, django_user_model, is_authenticated):
    if is_authenticated:
        password = token_urlsafe()
        user = django_user_model.objects.create_user(username="nonadmin-query-timing", password=password)
        assert client.login(username=user.username, password=password)
    response = client.get(PATH, query_params={"_admin_timing": "1"})
    assert response.status_code == 302
    assert "Server-Timing" not in response


def test_embedded_list_is_part_of_the_parent_timing(admin_client, settings):
    settings.ADMIN_TIMING_EXCLUDE_QUERY = {"_popup": "1"}
    response = admin_client.get(PATH, {"_popup": "1"}, HTTP_X_ADMIN_TIMING="1")
    assert response.status_code == 200
    assert "Server-Timing" not in response
    assert_metrics(admin_client.get(PATH, HTTP_X_ADMIN_TIMING="1"))


def test_runnable_counter_omits_unknown_and_nonmatching_samples(tmp_path):
    from django_admin_timing import _read_schedstat, _runnable_metric

    source = tmp_path / "schedstat"
    assert _read_schedstat(source) is None
    for unavailable in (b"not a counter", b"1 2", b"1 -1 2", b"1 2 3 4", b"1 \xff 2", b"1 18446744073709551616 2"):
        source.write_bytes(unavailable)
        assert _read_schedstat(source) is None

    source.write_text("12345678 0 1\n")
    before = _read_schedstat(source)
    assert before is not None
    assert _runnable_metric("prepare", before, before) is None
    source.write_text("42745678 368130000 67\n")
    after = _read_schedstat(source)
    assert after is not None
    assert _runnable_metric("prepare", before, after) == "admin_prepare_runnable;dur=368.1"
    assert _runnable_metric("render", before, after) == "admin_render_runnable;dur=368.1"
    assert _runnable_metric("render", before, (after[0] + 1, after[1])) is None
    assert _runnable_metric("render", after, before) is None
    assert _runnable_metric("render", None, after) is None
