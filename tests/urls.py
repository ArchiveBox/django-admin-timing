from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.models import Group
from django.urls import path

from django_admin_timing import timed_admin_view


class TimedGroupAdmin(GroupAdmin):
    changelist_view = timed_admin_view(GroupAdmin.changelist_view)
    add_view = timed_admin_view(GroupAdmin.add_view)


admin.site.unregister(Group)
admin.site.register(Group, TimedGroupAdmin)
urlpatterns = [path("admin/", admin.site.urls)]
