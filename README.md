# django-admin-timing

Measure how long Django spends preparing and rendering an admin page. Staff can add `?_admin_timing=1` to a URL and inspect the `Server-Timing` response header.

![Django admin group list timings requested in the URL](docs/images/changelist.png)

```sh
uv add git+https://github.com/ArchiveBox/django-admin-timing.git
```

Wrap the admin methods you want to measure. For example, enable timings for the built-in group list and add form in `admin.py`.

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

To keep the URL unchanged, send `X-Admin-Timing: 1` on a signed-in GET request. Set `ADMIN_TIMING_HEADER` in your Django settings to choose a different request header.

![Django admin add form timings requested by header](docs/images/add.png)

`admin_prepare` measures the view and `admin_render` measures template rendering. Durations are in milliseconds. The `_cpu` values show time spent on the CPU. On Linux, `_runnable` shows how long the thread waited to run when that counter is available.
