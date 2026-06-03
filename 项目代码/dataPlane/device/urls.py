from django.contrib import admin
from django.urls import path
from device.views import *

urlpatterns = [
    path("index",index),


    # 被动
    path("infoSet", infoSet),
    path("netInfo", netInfo),
    path("portInfo", portInfo),
    path("verifySwitch", verifySwitch),
    path("routeAdd", routeAdd),
    path("routeDel", routeDel),
    path("routeList", routeList),
    path("verifyAdd", verifyAdd),
    path("verifyDel", verifyDel),
    path("verifyList", verifyList),
    path("deviceInfo", deviceInfo),
    path("log", log),
    path("vpn", vpn),
    path("addDevice", addDevice),
    path("addPortInfo", addPortInfo),
    path("deleteDevice", deleteDevice),
    path('deleteDevicePorts', deleteDevicePorts, name='deleteDevicePorts'),
    path('deletePort', deletePort, name='deletePort'),
    path('receiveRouteTable', receiveRouteTable, name='receiveRouteTable'),
    path('executeSRv6Operations', executeSRv6Operations, name='executeSRv6Operations'),
    path('executeReverseSRv6Operations', executeReverseSRv6Operations, name='executeReverseSRv6Operations'),
    path('health', health, name='health'),
    path('router_name', router_name, name='router_name'),
]
