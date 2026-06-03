# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a source address verification system (源地址验证系统) implementing a distributed network security solution with two main components:

- **Control Plane (packetVerify)**: Django-based web management interface and controller
- **Data Plane (dataPlane)**: Django-based router/device simulation and packet processing

## Architecture

The system follows a distributed control-data plane architecture where the control plane manages network topology and verification tables, while data planes handle packet processing and forwarding decisions.

### Control Plane (`项目代码/packetVerify/`)
- **packetVerify/**: Core Django settings, configuration, and unified response middleware
- **controller/**: Network topology management, RIB/FIB tables, verification logic, route conversion
- **api/**: REST API endpoints for device management and system metrics
- **myAdmin/**: Custom admin interface for system management
- **devices/**: Device registration and management

### Data Plane (`项目代码/dataPlane/`)
- **dataPlane/**: Core Django settings with CORS enabled for cross-origin communication
- **device/**: Router behavior simulation, network interface management, CPU monitoring

## Key Models & Data Flow

### Control Plane Models (`controller/models.py`, `api/models.py`)
- `RIB_Model`: Routing Information Base entries with source/destination IPs and interfaces
- `FIB_Model`: Forwarding Information Base for packet forwarding decisions
- `verifyTable_Model`: Source address verification table mapping IPs to interfaces
- `deviceModel`: Network device registration and performance metrics
- `RIB_WGY_Model`: Extended routing table with gateway and metric information

### Data Plane Models (`device/models.py`)
- `deviceInfoModel`: Device performance metrics (throughput, verify speed, delay, table usage)
- `portInfoModel`: Network interface information (IP, mask, traffic statistics)
- `netInfoModel`: Network configuration data for packet processing

## Development Commands

### Environment Setup
```bash
# Install dependencies (both projects use identical requirements)
pip install Django==4.2 Jinja2==3.1.3 matplotlib==3.8.4 networkx==3.1 Requests==2.31.0
```

### Database Management
```bash
# Apply migrations (run in both control and data plane directories)
python manage.py makemigrations
python manage.py migrate
```

### Control Plane Setup
```bash
cd 项目代码/packetVerify

# Local development
python manage.py runserver 8000

# Production with single data plane
DATA_PLANE_HOST=http://172.31.69.208:8001 python manage.py runserver 0.0.0.0:8000

# Production with multiple data planes
DATA_PLANE_HOSTS=http://192.168.0.105:8001,http://192.168.0.106:8001,http://192.168.0.107:8001 python manage.py runserver 0.0.0.0:8000
```

### Data Plane Setup
```bash
cd 项目代码/dataPlane

# Start data plane with device identifier (required parameter)
# Format: python manage.py runserver <host:port> <device_name>
python manage.py runserver 0.0.0.0:8001 S1
python manage.py runserver 0.0.0.0:8002 S2
python manage.py runserver 0.0.0.0:8003 S3
python manage.py runserver 0.0.0.0:8004 S4
python manage.py runserver 0.0.0.0:8005 S5

# Device names must be exactly S1, S2, S3, S4, S5
# Each data plane instance requires a unique port and device identifier
# The custom manage.py enforces this format and will exit with error message if incorrect
```

### Testing
```bash
# Run Django tests (execute in each component directory)
cd 项目代码/packetVerify
python manage.py test

cd 项目代码/dataPlane  
python manage.py test

# System integration tests documented in 文档/测试记录/新增测试用例.md
# 20 comprehensive test cases covering:
# - Functional: distributed verification, packet filtering, incremental deployment
# - Performance: large traffic scenarios, concurrent user stress tests  
# - Exception handling: controller restarts, device failures
# - Advanced: virtual network binding, path generation, device management
```

## Configuration & Communication

### Network Configuration
- **Router Names**: S1, S2, S3, S4, S5 (configurable router identifiers)
- **Interface Mapping**: Virtual interfaces (v6_x) map to physical interfaces (ethx)
  - v6_1 → eth5, v6_2 → eth2, v6_3 → eth3 (configurable in device/views.py)
- **IP Addressing**: IPv6-based addressing scheme for source verification

### Inter-Component Communication
- Control plane uses `packetVerify/config.py` with single environment variable `DATA_PLANE_HOST` 
- Data plane accepts environment variables: `DATA_PLANE_HOST` (single) or `DATA_PLANE_HOSTS` (multiple, comma-separated)
- Data plane device name set via `DEVICE_NAME` environment variable (automatically set by custom manage.py)
- CSRF middleware disabled for API compatibility between planes
- CORS enabled on data plane for cross-origin requests

### Database
- Both components use SQLite for local data storage
- Control plane manages global state (RIB, FIB, verification tables)
- Data plane manages local device state (interfaces, performance metrics)

## Frontend & Static Assets

Control plane includes comprehensive web interface:
- Bootstrap-based responsive UI in `static/bootstrap/`
- Custom CSS/JS for network topology visualization
- Admin interface components for device and port management
- Real-time performance monitoring dashboards

## Security Configuration

### Production Security
```bash
# IMPORTANT: Before production deployment
# 1. Change SECRET_KEY in both packetVerify/settings.py and dataPlane/settings.py
# 2. Set DEBUG = False
# 3. Configure proper ALLOWED_HOSTS (remove ['*'])
# 4. Review CORS_ALLOWED_ORIGINS for data plane security
```

### Development vs Production
- Development: Uses hardcoded SECRET_KEY, DEBUG=True, ALLOWED_HOSTS=['*']
- Production: Must update security settings before deployment
- CSRF disabled and CORS enabled for inter-plane API communication

## Troubleshooting

### Common Issues
- **Router naming conflicts**: Must use exactly S1, S2, S3, S4, S5 as device identifiers
- **Interface mapping errors**: Verify INTERFACE_MAPPING dictionary in device/views.py
- **Multi-host deployment**: Use DATA_PLANE_HOSTS with comma-separated URLs
- **Database migrations**: Run makemigrations/migrate in both plane directories
- **Performance monitoring**: CPU monitoring via cmdCPU.py scripts

### Development Status
- User logout functionality requires fixes
- Path conflict detection feature not yet implemented
- CPU monitoring scripts available in `dataPlane/device/cmdCPU.py`

## Key Implementation Details

### Custom manage.py for Data Plane
The data plane uses a custom `manage.py` that:
- Requires device identifier as third argument: `python manage.py runserver <port> <device_name>`
- Automatically sets `DEVICE_NAME` environment variable
- Validates proper argument format before starting server
- Shows error message "请指定设备名称,例如: python manage.py runserver 8001 S1" if format is incorrect

### Route Processing
- Control plane generates routing tables with SRv6 segment routing support
- Interface mapping in data plane: virtual interfaces (v6_x) map to physical (ethx)
- Router names S1-S5 are hardcoded and must match exactly across both planes

## Communication Protocol

中文和我对话 (Chinese communication preferred)

## Testing Documentation

Comprehensive test suite documented in `文档/测试记录/新增测试用例.md`:
- **Original 9 test cases**: Core functionality covering distributed verification, packet filtering, incremental deployment, virtual networks, path generation, device management
- **Extended to 20 test cases**: Added performance tests, exception handling, and advanced features
- **Test categories**: 
  - Functional: distributed node collaboration, spoofed packet filtering, incremental deployment compatibility
  - Performance: large traffic scenarios, concurrent user stress testing
  - Exception handling: controller restarts, device failures, network disruptions
  - Advanced: virtual network binding, SRv6 segment routing, dynamic path updates