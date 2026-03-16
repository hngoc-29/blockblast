# Chạy Development - Không dùng Docker

Hướng dẫn chạy Block Blast ở môi trường development **không cần build Docker**.

## 📋 Yêu cầu

- **Python 3.11+**
- **MySQL 8.0** (hoặc dùng Docker cho MySQL)
- **Redis 7+** (hoặc dùng Docker cho Redis)
- **pip** (Python package manager)

---

## 🚀 Cách 1: Python Local + MySQL/Redis Docker (Khuyến nghị)

Chạy MySQL và Redis trong Docker, nhưng Django chạy trực tiếp trên máy.

### Bước 1: Giải nén project

```bash
unzip blockblast.zip
cd blockblast_single
```

### Bước 2: Tạo MySQL container

```bash
docker run -d \
  --name mysql_dev \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=blockblast \
  -e MYSQL_USER=blockblast \
  -e MYSQL_PASSWORD=blockblast123 \
  -v mysql_dev_data:/var/lib/mysql \
  mysql:8.0

# Đợi MySQL khởi động (10-15 giây)
sleep 15
```

### Bước 3: Tạo Redis container

```bash
docker run -d \
  --name redis_dev \
  -p 6379:6379 \
  -v redis_dev_data:/data \
  redis:7-alpine
```

### Bước 4: Cài đặt Python dependencies

```bash
# Tạo virtual environment (khuyến nghị)
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# hoặc
venv\Scripts\activate  # Windows

# Cài dependencies
pip install -r requirements.txt
```

### Bước 5: Tạo file .env

```bash
cat > .env << EOF
DATABASE_URL=mysql://blockblast:blockblast123@localhost:3306/blockblast
REDIS_URL=redis://localhost:6379/1
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000
EOF
```

### Bước 6: Chạy migrations

```bash
python manage.py migrate
python manage.py init_achievements
```

### Bước 7: Tạo superuser (tùy chọn)

```bash
python manage.py createsuperuser
```

### Bước 8: Chạy development server

```bash
python manage.py runserver
```

### Bước 9: Mở trình duyệt

```
http://localhost:8000
```

✅ **Xong!** Django đang chạy local, kết nối MySQL và Redis trong Docker.

---

## 🔧 Cách 2: Tất cả chạy Local (Không dùng Docker)

Nếu bạn muốn cài MySQL và Redis trực tiếp trên máy.

### Bước 1: Cài MySQL

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
sudo systemctl enable mysql

# Tạo database và user
sudo mysql -u root -p
```

```sql
CREATE DATABASE blockblast;
CREATE USER 'blockblast'@'localhost' IDENTIFIED BY 'blockblast123';
GRANT ALL PRIVILEGES ON blockblast.* TO 'blockblast'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

**macOS (Homebrew):**
```bash
brew install mysql
brew services start mysql

# Tạo database
mysql -u root
```

```sql
CREATE DATABASE blockblast;
CREATE USER 'blockblast'@'localhost' IDENTIFIED BY 'blockblast123';
GRANT ALL PRIVILEGES ON blockblast.* TO 'blockblast'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

**Windows:**
- Download MySQL Installer từ mysql.com
- Cài đặt và tạo database như trên

### Bước 2: Cài Redis

**Ubuntu/Debian:**
```bash
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

**macOS (Homebrew):**
```bash
brew install redis
brew services start redis
```

**Windows:**
- Download Redis từ https://github.com/microsoftarchive/redis/releases
- Hoặc dùng WSL với Ubuntu

### Bước 3: Setup Python project

```bash
cd blockblast_single

# Virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### Bước 4: Tạo .env

```bash
# Linux/Mac
cat > .env << EOF
DATABASE_URL=mysql://blockblast:blockblast123@localhost:3306/blockblast
REDIS_URL=redis://localhost:6379/1
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000
EOF
```

```powershell
# Windows (PowerShell)
@"
DATABASE_URL=mysql://blockblast:blockblast123@localhost:3306/blockblast
REDIS_URL=redis://localhost:6379/1
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000
"@ | Out-File -FilePath .env -Encoding utf8
```

### Bước 5: Chạy migrations và server

```bash
python manage.py migrate
python manage.py init_achievements
python manage.py createsuperuser  # optional

python manage.py runserver
```

### Bước 6: Truy cập

```
http://localhost:8000
```

---

## 📁 Cấu trúc .env file

Tạo file `.env` trong thư mục root:

```bash
# Database (MySQL)
DATABASE_URL=mysql://blockblast:blockblast123@localhost:3306/blockblast

# Cache (Redis)
REDIS_URL=redis://localhost:6379/1

# Django Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
```

---

## 🛠️ Các lệnh hữu ích

```bash
# Kích hoạt virtual environment
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Chạy development server
python manage.py runserver

# Chạy trên port khác
python manage.py runserver 8080

# Chạy trên tất cả interfaces
python manage.py runserver 0.0.0.0:8000

# Migrations
python manage.py makemigrations
python manage.py migrate

# Tạo superuser
python manage.py createsuperuser

# Django shell
python manage.py shell

# Collect static files
python manage.py collectstatic

# Run tests
python manage.py test

# Xem tất cả URLs
python manage.py show_urls  # nếu có django-extensions

# Database shell
python manage.py dbshell
```

---

## 🔍 Kiểm tra kết nối

### Test MySQL

```bash
python manage.py dbshell
```

Hoặc:

```bash
mysql -u blockblast -pblockblast123 blockblast
```

### Test Redis

```python
python manage.py shell
```

```python
from django.core.cache import cache
cache.set('test', 'Hello Redis!')
print(cache.get('test'))  # Should print: Hello Redis!
```

Hoặc:

```bash
redis-cli ping  # Should return: PONG
```

---

## 🐛 Troubleshooting

### Lỗi: No module named 'MySQLdb'

**Giải pháp:**

**Ubuntu/Debian:**
```bash
sudo apt-get install python3-dev default-libmysqlclient-dev build-essential pkg-config
pip install mysqlclient
```

**macOS:**
```bash
brew install mysql-client pkg-config
export PKG_CONFIG_PATH="/usr/local/opt/mysql-client/lib/pkgconfig"
pip install mysqlclient
```

**Windows:**
- Download và cài Microsoft Visual C++ Build Tools
- Hoặc dùng pre-built wheel:
```bash
pip install mysqlclient-1.4.6-cp311-cp311-win_amd64.whl
```

### Lỗi: Can't connect to MySQL

```bash
# Kiểm tra MySQL đang chạy
sudo systemctl status mysql  # Linux
brew services list           # macOS

# Kiểm tra port 3306
netstat -an | grep 3306

# Test connection
mysql -u blockblast -pblockblast123 -h localhost blockblast
```

### Lỗi: Connection refused (Redis)

```bash
# Kiểm tra Redis đang chạy
sudo systemctl status redis  # Linux
brew services list           # macOS

# Test connection
redis-cli ping

# Kiểm tra port 6379
netstat -an | grep 6379
```

### Lỗi: SECRET_KEY not found

```bash
# Đảm bảo .env file tồn tại
cat .env

# Hoặc set trực tiếp
export SECRET_KEY=your-secret-key  # Linux/Mac
set SECRET_KEY=your-secret-key     # Windows CMD
$env:SECRET_KEY="your-secret-key"  # Windows PowerShell
```

---

## 🔄 Hot Reload

Django development server tự động reload khi code thay đổi:

```bash
python manage.py runserver
```

**Lưu ý:**
- Thay đổi `.py` files → Auto reload ✅
- Thay đổi templates → Auto reload ✅
- Thay đổi static files → Cần refresh browser
- Thay đổi models → Cần `makemigrations` và `migrate`

---

## 📊 Database Management

### Xem tables

```bash
python manage.py dbshell
```

```sql
SHOW TABLES;
DESCRIBE game_gamesession;
SELECT * FROM game_score LIMIT 10;
```

### Reset database

```bash
# Xóa tất cả tables
python manage.py flush

# Hoặc drop database và tạo lại
mysql -u root -p
```

```sql
DROP DATABASE blockblast;
CREATE DATABASE blockblast;
GRANT ALL PRIVILEGES ON blockblast.* TO 'blockblast'@'localhost';
```

```bash
python manage.py migrate
python manage.py init_achievements
```

### Backup database

```bash
mysqldump -u blockblast -pblockblast123 blockblast > backup.sql
```

### Restore database

```bash
mysql -u blockblast -pblockblast123 blockblast < backup.sql
```

---

## 🎨 Static Files Development

Static files được serve tự động bởi Django development server:

```
http://localhost:8000/static/js/game.js
http://localhost:8000/static/js/ui.js
http://localhost:8000/static/manifest.json
```

**Nếu static files không load:**

```bash
# Collect static files
python manage.py collectstatic --noinput

# Hoặc check settings
python manage.py findstatic js/game.js
```

---

## 🧪 Testing

```bash
# Run all tests
python manage.py test

# Run specific test
python manage.py test game.tests.GameEngineTestCase

# Run with coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

---

## 📝 Development Workflow

1. **Start services:**
   ```bash
   # MySQL và Redis trong Docker
   docker start mysql_dev redis_dev
   
   # Hoặc nếu cài local
   sudo systemctl start mysql redis
   ```

2. **Activate venv:**
   ```bash
   source venv/bin/activate
   ```

3. **Run server:**
   ```bash
   python manage.py runserver
   ```

4. **Code changes:**
   - Edit Python files → Auto reload
   - Edit templates → Auto reload
   - Edit static files → Refresh browser

5. **Database changes:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Stop:**
   - `Ctrl+C` để stop server
   - `deactivate` để thoát venv

---

## 🔒 Security Note

**Development settings trong .env:**
- `DEBUG=True` - **CHỈ dùng development**
- `SECRET_KEY=dev-key` - **ĐỔI khi production**
- `ALLOWED_HOSTS=*` - **Giới hạn khi production**

**Không commit .env file vào Git!**

---

## 💡 Tips

1. **Dùng virtual environment** - Tránh conflict dependencies
2. **Git ignore .env** - Không commit secrets
3. **Use django-extensions** - Thêm useful commands
4. **Install ipython** - Better Django shell
5. **Use django-debug-toolbar** - Debug queries

```bash
pip install django-extensions ipython django-debug-toolbar
```

---

## 📞 Cần trợ giúp?

- Check `README.md` để xem tổng quan
- Check `QUICKSTART.md` để setup nhanh
- Django documentation: https://docs.djangoproject.com

---

**Happy coding! 🚀**
