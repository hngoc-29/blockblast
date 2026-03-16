# Hướng dẫn Nhanh - Block Blast

## 🚀 Chạy nhanh trong 5 phút

### Bước 1: Chuẩn bị MySQL và Redis

**Cách nhanh nhất - Chạy container riêng:**

```bash
# MySQL
docker run -d --name mysql \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=blockblast \
  -e MYSQL_USER=blockblast \
  -e MYSQL_PASSWORD=blockblast123 \
  mysql:8.0

# Redis  
docker run -d --name redis \
  -p 6379:6379 \
  redis:7-alpine

# Đợi 10 giây cho MySQL khởi động
sleep 10
```

### Bước 2: Build và Chạy Web

```bash
# Build image
docker build -t blockblast:latest .

# Chạy container
docker run -d --name blockblast \
  -p 8000:8000 \
  --add-host=host.docker.internal:host-gateway \
  -e DATABASE_URL=mysql://blockblast:blockblast123@host.docker.internal:3306/blockblast \
  -e REDIS_URL=redis://host.docker.internal:6379/1 \
  -e SECRET_KEY=dev-secret-key-change-in-production \
  -e DEBUG=True \
  blockblast:latest

# Khởi tạo database
docker exec blockblast python manage.py migrate
docker exec blockblast python manage.py init_achievements

# (Tùy chọn) Tạo admin user
docker exec -it blockblast python manage.py createsuperuser
```

### Bước 3: Mở trình duyệt

```
http://localhost:8000
```

Xong! Game đã chạy! 🎮

---

## 🌐 Production Deployment

### Với AWS

```bash
# Giả sử bạn có:
# - RDS MySQL: mydb.abc123.us-east-1.rds.amazonaws.com
# - ElastiCache Redis: myredis.abc123.use1.cache.amazonaws.com

docker run -d --name blockblast \
  -p 8000:8000 \
  -e DATABASE_URL=mysql://admin:MyPassword@mydb.abc123.us-east-1.rds.amazonaws.com:3306/blockblast \
  -e REDIS_URL=redis://myredis.abc123.use1.cache.amazonaws.com:6379/1 \
  -e SECRET_KEY=$(openssl rand -base64 48) \
  -e DEBUG=False \
  -e ALLOWED_HOSTS=myapp.com \
  -e CSRF_TRUSTED_ORIGINS=https://myapp.com \
  blockblast:latest

# Init database (chỉ lần đầu)
docker exec blockblast python manage.py migrate
docker exec blockblast python manage.py init_achievements
```

### Với Google Cloud

```bash
# Giả sử bạn có:
# - Cloud SQL MySQL
# - Memorystore Redis

docker run -d --name blockblast \
  -p 8000:8000 \
  -e DATABASE_URL=mysql://root:password@<CLOUD_SQL_IP>:3306/blockblast \
  -e REDIS_URL=redis://<MEMORYSTORE_IP>:6379/1 \
  -e SECRET_KEY=your-secret-key \
  -e DEBUG=False \
  -e ALLOWED_HOSTS=myapp.com \
  blockblast:latest
```

---

## 🔧 Quản lý Container

```bash
# Xem logs
docker logs -f blockblast

# Restart
docker restart blockblast

# Stop
docker stop blockblast

# Remove
docker stop blockblast && docker rm blockblast

# Update code
docker build -t blockblast:latest .
docker stop blockblast && docker rm blockblast
docker run -d --name blockblast -p 8000:8000 -e DATABASE_URL=... blockblast:latest
docker exec blockblast python manage.py migrate
```

---

## 🐛 Troubleshooting

### Lỗi: Can't connect to MySQL

```bash
# Kiểm tra MySQL đang chạy
docker ps | grep mysql

# Test kết nối
docker exec blockblast python manage.py dbshell

# Kiểm tra DATABASE_URL
docker exec blockblast env | grep DATABASE_URL
```

### Lỗi: Can't connect to Redis

```bash
# Kiểm tra Redis đang chạy
docker ps | grep redis

# Test kết nối
docker exec blockblast python -c "import redis; r = redis.from_url('redis://host.docker.internal:6379/1'); print(r.ping())"
```

### Port 8000 đã được sử dụng

```bash
# Đổi port
docker run -d --name blockblast -p 8080:8000 ...

# Truy cập: http://localhost:8080
```

---

## 📊 Monitoring

```bash
# Resource usage
docker stats blockblast

# Disk usage
docker exec blockblast df -h

# Active users
docker exec blockblast python manage.py shell -c \
  "from django.contrib.auth.models import User; print(f'Users: {User.objects.count()}')"

# Total games
docker exec blockblast python manage.py shell -c \
  "from game.models import Score; print(f'Games: {Score.objects.count()}')"
```

---

## 🔐 Tạo SECRET_KEY mạnh

```bash
# Linux/Mac
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Hoặc
openssl rand -base64 48

# Copy output và dùng làm SECRET_KEY
```

---

## 📦 Backup & Restore

### Backup

```bash
# Backup database
docker exec mysql mysqldump -u blockblast -pblockblast123 blockblast > backup.sql

# Backup với timestamp
docker exec mysql mysqldump -u blockblast -pblockblast123 blockblast > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Restore

```bash
# Restore database
cat backup.sql | docker exec -i mysql mysql -u blockblast -pblockblast123 blockblast
```

---

Để biết thêm chi tiết, xem `README.md`
