from django.db import models
# from api.models import *

class RIB_Model(models.Model):
    id=models.AutoField(primary_key=True)
    deviceId = models.ForeignKey('api.deviceModel', on_delete=models.CASCADE)
    srcIP = models.CharField(max_length=17)
    dstIP = models.CharField(max_length=17)
    nextHop = models.CharField(max_length=15)
    inInterfaceId = models.IntegerField()
    outInterfaceId = models.IntegerField()
    controller_ip = models.CharField(max_length=15,default='192.168.0.1')

class FIB_Model(models.Model):
    id = models.AutoField(primary_key=True)
    deviceId = models.ForeignKey('api.deviceModel', on_delete=models.CASCADE)
    dstIP = models.CharField(max_length=17)
    outInterfaceId = models.CharField(max_length=15)

class verifyTable_Model(models.Model):
    id = models.AutoField(primary_key=True)
    deviceId = models.ForeignKey('api.deviceModel', on_delete=models.CASCADE)
    srcIP = models.CharField(max_length=17)
    inInterfaceId = models.CharField(max_length=15)

class RIB_WGY_Model(models.Model):
    id = models.AutoField(primary_key=True)
    interface = models.CharField(max_length=20)
    target = models.CharField(max_length=50)
    gateway = models.CharField(max_length=50)
    metric = models.CharField(max_length=10)
    table = models.CharField(max_length=10)
    description = models.TextField()
    deviceName = models.CharField(max_length=50)