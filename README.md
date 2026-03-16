# Block Blast - Single Service Web Game

Ứng dụng web game Block Blast được đóng gói trong **một Docker container duy nhất**.

Database (MySQL) và Cache (Redis) sử dụng **dịch vụ bên ngoài**.

## 🏗️ Kiến trúc

```
┌─────────────────────────────────────┐
│   Web Container (Django)            │
│   - Game API                        │
│   - Authentication                  │
│   - Leaderboard                     │
│   - Static Files                    │
│   Port: 8000                        │
└──────────┬────────────┬─────────────┘
           │            │
           │            │ (External Services)
           ↓            ↓
    ┌──────────┐   ┌──────────┐
    │  MySQL   │   │  Redis   │
    │ (Ngoài)  │   │ (Ngoài)  │
    └──────────┘   └──────────┘
```

**Lưu ý quan trọng:**
- Container này **CHỈ chứa ứng dụng Django**
- MySQL và Redis phải được chuẩn bị sẵn bên ngoài
- Kết nối thông qua `DATABASE_URL` và `REDIS_URL`

## 🚀 Cách chạy

### Bước 1: Chuẩn bị MySQL (Bên ngoài)

**Option 1: Sử dụng dịch vụ Cloud**
- AWS RDS MySQL
- Google Cloud SQL
- Azure Database for MySQL
- DigitalOcean Managed Database

**Option 2: Chạy MySQL riêng**
```bash
# Ví dụ: MySQL trên server riêng
# Hoặc MySQL container riêng:
docker run -d \
  --name mysql_external \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=rootpass \
  -e MYSQL_DATABASE=blockblast \
  -e MYSQL_USER=blockblast \
  -e MYSQL_PASSWORD=blockblast123 \
  -v mysql_data:/var/lib/mysql \
  mysql:8.0
```

### Bước 2: Chuẩn bị Redis (Bên ngoài)

**Option 1: Sử dụng dịch vụ Cloud**
- AWS ElastiCache
- Google Cloud Memorystore
- Azure Cache for Redis
- Redis Cloud

**Option 2: Chạy Redis riêng**
```bash
# Ví dụ: Redis trên server riêng
# Hoặc Redis container riêng:
docker run -d \
  --name redis_external \
  -p 6379:6379 \
  -v redis_data:/data \
  redis:7-alpine redis-server --appendonly yes
```

### Bước 3: Build Web Container

```bash
cd blockblast_single
docker build -t blockblast:latest .
```

### Bước 4: Chạy Web Container

```bash
docker run -d \
  --name blockblast \
  -p 8000:8000 \
  -e DATABASE_URL=mysql://blockblast:blockblast123@<MYSQL_HOST>:3306/blockblast \
  -e REDIS_URL=redis://<REDIS_HOST>:6379/1 \
  -e SECRET_KEY=your-secret-key-here \
  -e DEBUG=False \
  -e ALLOWED_HOSTS=yourdomain.com \
  blockblast:latest
```

**Thay thế:**
- `<MYSQL_HOST>`: IP hoặc hostname của MySQL server
- `<REDIS_HOST>`: IP hoặc hostname của Redis server

### Bước 5: Khởi tạo Database

```bash
# Chạy migrations
docker exec blockblast python manage.py migrate

# Tạo achievements
docker exec blockblast python manage.py init_achievements

# Tạo admin user
docker exec -it blockblast python manage.py createsuperuser
```

### Bước 6: Truy cập

Mở trình duyệt: `http://localhost:8000`

## 📋 Ví dụ Deployment

### Ví dụ 1: MySQL và Redis trên localhost

```bash
# Giả sử MySQL chạy trên localhost:3306
# Và Redis chạy trên localhost:6379

docker run -d \
  --name blockblast \
  -p 8000:8000 \
  --add-host=host.docker.internal:host-gateway \
  -e DATABASE_URL=mysql://blockblast:password@host.docker.internal:3306/blockblast \
  -e REDIS_URL=redis://host.docker.internal:6379/1 \
  -e SECRET_KEY=django-secret-key \
  -e DEBUG=False \
  blockblast:latest
```

### Ví dụ 2: MySQL và Redis trên server riêng

```bash
docker run -d \
  --name blockblast \
  -p 8000:8000 \
  -e DATABASE_URL=mysql://user:pass@mysql.example.com:3306/blockblast \
  -e REDIS_URL=redis://redis.example.com:6379/1 \
  -e SECRET_KEY=production-secret-key \
  -e DEBUG=False \
  -e ALLOWED_HOSTS=myapp.com,www.myapp.com \
  -e CSRF_TRUSTED_ORIGINS=https://myapp.com \
  blockblast:latest
```

### Ví dụ 3: Sử dụng AWS RDS và ElastiCache

```bash
docker run -d \
  --name blockblast \
  -p 8000:8000 \
  -e DATABASE_URL=mysql://admin:password@mydb.abc123.us-east-1.rds.amazonaws.com:3306/blockblast \
  -e REDIS_URL=redis://myredis.abc123.use1.cache.amazonaws.com:6379/1 \
  -e SECRET_KEY=strong-random-secret \
  -e DEBUG=False \
  -e ALLOWED_HOSTS=myapp.com \
  blockblast:latest
```

## 🌍 Biến môi trường

### Bắt buộc

| Biến | Mô tả | Ví dụ |
|------|-------|-------|
| `DATABASE_URL` | MySQL connection string | `mysql://user:pass@host:3306/db` |
| `REDIS_URL` | Redis connection string | `redis://host:6379/1` |
| `SECRET_KEY` | Django secret key | `<random-50-chars>` |

### Tùy chọn

| Biến | Mô tả | Mặc định |
|------|-------|----------|
| `DEBUG` | Debug mode | `False` |
| `ALLOWED_HOSTS` | Domains allowed | `*` |
| `CSRF_TRUSTED_ORIGINS` | HTTPS origins | `http://localhost:8000` |

## 🔧 Format Connection String

### DATABASE_URL (MySQL)

**Cú pháp:**
```
mysql://username:password@hostname:port/database
```

**Ví dụ:**
```bash
# Local MySQL
DATABASE_URL=mysql://root:password@localhost:3306/blockblast

# Remote MySQL
DATABASE_URL=mysql://user:pass@db.example.com:3306/blockblast

# AWS RDS
DATABASE_URL=mysql://admin:pass@mydb.xyz.rds.amazonaws.com:3306/blockblast
```

### REDIS_URL

**Cú pháp:**
```
redis://hostname:port/database
```

**Ví dụ:**
```bash
# Local Redis
REDIS_URL=redis://localhost:6379/1

# Remote Redis
REDIS_URL=redis://cache.example.com:6379/1

# AWS ElastiCache
REDIS_URL=redis://myredis.xyz.cache.amazonaws.com:6379/1
```

## 🧪 Testing local (Tạo MySQL và Redis riêng)

```bash
# 1. Tạo MySQL container
docker run -d --name mysql_test -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=blockblast \
  -e MYSQL_USER=blockblast \
  -e MYSQL_PASSWORD=blockblast123 \
  mysql:8.0

# 2. Tạo Redis container
docker run -d --name redis_test -p 6379:6379 redis:7-alpine

# 3. Build web image
docker build -t blockblast:latest .

# 4. Chạy web container (kết nối đến MySQL và Redis trên host)
docker run -d --name blockblast -p 8000:8000 \
  --add-host=host.docker.internal:host-gateway \
  -e DATABASE_URL=mysql://blockblast:blockblast123@host.docker.internal:3306/blockblast \
  -e REDIS_URL=redis://host.docker.internal:6379/1 \
  -e SECRET_KEY=test-key \
  -e DEBUG=True \
  blockblast:latest

# 5. Init database
docker exec blockblast python manage.py migrate
docker exec blockblast python manage.py init_achievements

# 6. Access: http://localhost:8000
```

## ✨ Tính năng Game

- ✅ **Anti-cheat system** - Replay validation với seed
- ✅ **Online leaderboards** - Global, daily, weekly
- ✅ **Offline gameplay** - Chơi không cần login
- ✅ **Daily challenges** - Cùng puzzle mỗi ngày
- ✅ **14 Achievements** - Score, combo, games, lines
- ✅ **User authentication** - Register/login
- ✅ **Player profiles** - Stats và rankings
- ✅ **Game replays** - Xem lại ván đấu
- ✅ **PWA support** - Cài đặt như app

## 🎮 Gameplay

- Grid 8x8
- 3 blocks mỗi lượt
- Xóa hàng/cột đầy
- Combo system
- HTML5 Canvas rendering
- Touch + mouse support

## 📦 Cấu trúc Project

```
blockblast_single/
├── Dockerfile              # Build web container
├── requirements.txt        # Python dependencies
├── manage.py              # Django CLI
│
├── core/                  # Django settings
│   ├── settings.py       # Dùng DATABASE_URL, REDIS_URL
│   └── wsgi.py
│
├── game/                  # Game app
│   ├── models.py         # Database models
│   ├── views.py          # API endpoints
│   ├── engine.py         # Server-side game engine
│   ├── static/js/
│   │   ├── game.js       # Client game engine
│   │   └── ui.js         # UI controller
│   └── templates/game/
│       └── game.html     # Main page
│
└── README.md             # File này
```

## 🛠️ Các lệnh hữu ích

```bash
# Xem logs
docker logs -f blockblast

# Restart
docker restart blockblast

# Stop
docker stop blockblast && docker rm blockblast

# Shell vào container
docker exec -it blockblast bash

# Django shell
docker exec -it blockblast python manage.py shell

# Tạo admin
docker exec -it blockblast python manage.py createsuperuser

# Chạy tests
docker exec blockblast python manage.py test
```

## 🔒 Bảo mật Production

1. ✅ Sử dụng strong `SECRET_KEY` (50+ chars)
2. ✅ Set `DEBUG=False`
3. ✅ Configure `ALLOWED_HOSTS` với domain thật
4. ✅ Sử dụng HTTPS và set `CSRF_TRUSTED_ORIGINS`
5. ✅ Firewall MySQL và Redis (chỉ cho phép web container)
6. ✅ Backup database thường xuyên
7. ✅ Monitor logs
8. ✅ Sử dụng managed services cho MySQL và Redis

## 📈 Scale Horizontal

```bash
# Chạy nhiều web containers
docker run -d --name web1 -p 8001:8000 -e DATABASE_URL=... blockblast:latest
docker run -d --name web2 -p 8002:8000 -e DATABASE_URL=... blockblast:latest
docker run -d --name web3 -p 8003:8000 -e DATABASE_URL=... blockblast:latest

# Tất cả kết nối cùng MySQL và Redis
# Sử dụng load balancer (Nginx/HAProxy) phía trước
```

## 📝 License

MIT License

---

**Container đơn giản - Kết nối linh hoạt!** 🚀
