# django-admin-timing

[![Tests](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

⏱️ A slow admin page can spend time looking up records or turning them into HTML. Your browser’s Network panel shows the overall wait. Use this package when you need to know which part of Django to investigate first.

On the admin **Groups** page below, Django spent 1.6 ms preparing the page and 2.2 ms rendering it. The numbers appear in `Server-Timing`, a response header your browser receives alongside the page.

![The Groups list request with timing enabled and the two durations in the response headers](docs/images/changelist.png)

```sh
uv add git+https://github.com/ArchiveBox/django-admin-timing.git
```

```mermaid
flowchart LR
    A["Staff request"] --> B["Prepare view"] --> C["Render template"] --> D["Server-Timing header"]
```

A Django **view** is the function that answers a request. In your app’s `admin.py`, wrap the views for listing groups and adding a group. This keeps Django’s existing group editor and adds timing to those two pages.

```python
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.models import Group
from django_admin_timing import timed_admin_view


class TimedGroupAdmin(GroupAdmin):
    changelist_view = timed_admin_view(GroupAdmin.changelist_view)
    add_view = timed_admin_view(GroupAdmin.add_view)


admin.site.unregister(Group)
admin.site.register(Group, TimedGroupAdmin)
```

Sign in as an active staff member with access to Groups. Open the browser’s Network panel, visit `/admin/auth/group/` and inspect the response headers for the page. Timing is off by default.

![An ordinary signed-in Groups request returns the standard Django response headers](docs/images/plain.png)

Add `?_admin_timing=1` to the URL for a single measurement. To measure a page while keeping the URL unchanged, send the `X-Admin-Timing` request header with value `1`. Here the add form takes 0.9 ms to prepare and 3.7 ms to render.

![A curl request enables timing on the Add group form with a request header](docs/images/add.png)

Compare `admin_prepare` with `admin_render` in milliseconds. The `_cpu` numbers show how much of each interval the thread spent executing. On Linux, `_runnable` shows time waiting for CPU access when the system reports it. Use `ADMIN_TIMING_HEADER` in `settings.py` to change the request header name.

For a breakdown of individual database queries, see [Django Debug Toolbar on PyPI](https://pypi.org/project/django-debug-toolbar/) and [GitHub](https://github.com/django-commons/django-debug-toolbar). [MDN explains the response header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Server-Timing), and [ArchiveBox’s admin timing code](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/admin_timing.py) shows how an application chooses which requests to measure.
