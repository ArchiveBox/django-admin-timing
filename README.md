# django-admin-timing

[![Tests](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-admin-timing/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

⏱️ **Find out what slows down a Django admin page.**

- Measure page loads from the browser’s Network panel.
- Compare time spent preparing data and rendering the page.
- Check CPU time against total load time.
- Time individual searches, filtered lists and edit forms.

![The Groups list request with timing enabled and the two durations in the response headers](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/changelist.png)

1. **Install**

   ```sh
   uv add git+https://github.com/ArchiveBox/django-admin-timing.git
   ```

2. **`admin.py`** · [Django’s Groups admin](https://github.com/ArchiveBox/django-admin-timing/blob/main/tests/urls.py)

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

3. **Measure a request** · sign in as staff and open either URL

   - All groups · `/admin/auth/group/?_admin_timing=1`
   - Search results · `/admin/auth/group/?q=editors&_admin_timing=1`

4. **Browser developer tools** → **Network** → page request → **Server-Timing**

```mermaid
flowchart LR
    A["Staff request"] --> B["Prepare view"] --> C["Render template"] --> D["Server-Timing header"]
```

![An ordinary signed-in Groups request returns the standard Django response headers](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/plain.png)

**Authenticated requests** · `X-Admin-Timing: 1`

![A curl request enables timing on the Add group form with a request header](https://raw.githubusercontent.com/ArchiveBox/django-admin-timing/main/docs/images/add.png)

[ArchiveBox admin](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/base_models/admin.py) · [Server-Timing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Server-Timing) · django-debug-toolbar ([PyPI](https://pypi.org/project/django-debug-toolbar/), [GitHub](https://github.com/django-commons/django-debug-toolbar))

## API Reference

[`Server-Timing`](#server-timing) · [`timed_admin_view`](#timed_admin_view)

### `Server-Timing`

| Metric | What it measures in milliseconds |
|---|---|
| `admin_prepare` | Time until the view returns a template response |
| `admin_render` | Time to render that response, including any queries the template triggers |
| `admin_prepare_cpu`, `admin_render_cpu` | CPU time used by the thread in each phase |
| `admin_prepare_runnable`, `admin_render_runnable` | Time waiting for a CPU, when Linux reports a measurable wait |

Django appends these measurements to existing `Server-Timing` entries. Timed responses use `Cache-Control:
private, no-store`.

### `timed_admin_view`

[`from django_admin_timing import timed_admin_view`](https://github.com/ArchiveBox/django-admin-timing/blob/main/django_admin_timing/__init__.py#L43)

```python
def timed_admin_view(view): ...
```

- Apply `@timed_admin_view` to a custom admin method or wrap an inherited method as above.
- The decorator measures successful GET requests and removes `_admin_timing` before Django applies list
  filters. The template can link back to `admin_timing_clean_url` to repeat the same query with ordinary
  headers.

Optional `settings.py` overrides

```python
ADMIN_TIMING_HEADER = "X-Django-Admin-Timing"
ADMIN_TIMING_EXCLUDE_QUERY = {"_popup": "1"}
```
