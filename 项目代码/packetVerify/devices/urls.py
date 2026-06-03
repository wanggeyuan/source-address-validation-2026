from django.urls import path
from devices.views import *

urlpatterns = [
    path("showDevice", showDevice),
    path("getPort", getPort),
    path("verifySet", verifySet),
    path("addDevice", addDevice),
    path("addPort", addPort),
    path("deleteDevice", deleteDevice),
    path("deletePort", deletePort),
]