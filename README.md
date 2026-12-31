# django-admin-timing

[![Tests](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

⏱️ Measure how long Django spends preparing an admin page and rendering its HTML. When a page loads slowly, compare the two durations to decide whether to investigate the view that gathers the data or the template that displays it.

![The Groups list request with timing enabled and the two durations in the response headers](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/changelist.png)

1. **Install**

   ```sh
   uv add git+https://github.com/ArchiveBox/django-admin-timing.git
   ```

2. **`admin.py`**

   ```python
   from django.contrib import admin
   from django_admin_timing import timed_admin_view


   class TimedAdmin(admin.ModelAdmin):
       changelist_view = timed_admin_view(admin.ModelAdmin.changelist_view)
       add_view = timed_admin_view(admin.ModelAdmin.add_view)
   ```

3. **Signed-in staff request**

   ```http
   GET /admin/auth/group/?_admin_timing=1 HTTP/1.1
   ```

   - Alternative request header · `X-Admin-Timing: 1`
   - Custom header in `settings.py` · `ADMIN_TIMING_HEADER = "X-Django-Admin-Timing"`
   - Skip popup requests in `settings.py` · `ADMIN_TIMING_EXCLUDE_QUERY = {"_popup": "1"}`
   - Custom admin methods · `@timed_admin_view`

```mermaid
flowchart LR
    A["Staff request"] --> B["Prepare view"] --> C["Render template"] --> D["Server-Timing header"]
```

Timing is off by default. Timed pages report durations in the `Server-Timing` response header, visible in the browser’s Network panel.

![An ordinary signed-in Groups request returns the standard Django response headers](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/plain.png)

- `admin_prepare` measures the view and `admin_render` measures template rendering, both in milliseconds.
- `_cpu` shows time spent executing. On Linux, `_runnable` shows how long the thread waited for CPU access when the system reports it.

![A curl request enables timing on the Add group form with a request header](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/add.png)

[Server-Timing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Server-Timing) · django-debug-toolbar ([PyPI](https://pypi.org/project/django-debug-toolbar/), [GitHub](https://github.com/django-commons/django-debug-toolbar))

## API Reference

[`Server-Timing`](#server-timing) · [`timed_admin_view`](#timed_admin_view)

### `Server-Timing`

Request a decorated admin page with `?_admin_timing=1` or the header `X-Admin-Timing: 1`.
Set `ADMIN_TIMING_HEADER` to use a different request header.

For an active staff member, the [decorator](https://github.com/ArchiveBox/django-admin-timing/blob/main/django_admin_timing/__init__.py) measures the view
and the template separately. Inspect the response in the browser’s Network panel.
`admin_prepare` and `admin_render` give elapsed milliseconds for this request.
The matching `_cpu` entries show how much of that time the thread spent on the CPU.

### `timed_admin_view`

[`from django_admin_timing import timed_admin_view`](https://github.com/ArchiveBox/django-admin-timing/blob/main/django_admin_timing/__init__.py#L41)

Decorate an admin view method to measure how long Django takes to prepare and render its page.

For a staff GET request with `?_admin_timing=1`, the decorator removes the timing flag before Django applies
list filters. When rendering finishes, it adds both durations in milliseconds to that response's `Server-Timing` header.

`timed_admin_view(view)`
