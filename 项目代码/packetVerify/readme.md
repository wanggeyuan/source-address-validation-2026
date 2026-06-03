# 源地址验证系统 - 控制平面
## 运行方式

### 本地开发环境 
```shell
python manage.py runserver 8000
```
### 与路由器联调环境
```shell
单地址：DATA_PLANE_HOST=http://172.31.69.208:8001 python manage.py runserver 0.0.0.0:8000
多地址：DATA_PLANE_HOSTS=http://172.31.69.208:8001,http://172.31.69.209:8001 python manage.py runserver 0.0.0.0:8000

DATA_PLANE_HOSTS=http://192.168.0.105:8001,http://192.168.0.106:8001,http://192.168.0.107:8001,http://192.168.0.108:8001,http://192.168.0.109:8001 python manage.py runserver 0.0.0.0:8000;

DATA_PLANE_HOSTS=http://192.168.0.102:8001,http://192.168.0.103:8001,http://192.168.0.104:8001,http://192.168.0.100:8001,http://192.168.0.101:8001 /Users/wanggeyuan/anaconda3/bin/python manage.py runserver 0.0.0.0:8000
```
其中 `http://172.31.69.208:8001` 是数据平面(路由器)的地址。

DATA_PLANE_HOSTS=http://192.168.0.103:8001,http://192.168.0.104:8001,http://192.168.0.105:8001 python manage.py runserver 0.0.0.0:8000;