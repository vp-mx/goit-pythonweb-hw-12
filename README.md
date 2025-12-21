# ContactHub API

REST API for managing personal and business contacts with JWT authentication, email verification, and cloud avatar storage.

**Homework Assignment:** goit-pythonweb-hw-10

## Features

### Contact Management
- **CRUD operations** for contacts (Create, Read, Update, Delete)
- **Search contacts** by first name, last name, or email
- **Birthday tracking** - get contacts with upcoming birthdays (next 7 days)
- **User isolation** - each user can only access their own contacts

### Authentication & Security
- **JWT-based authentication** with access tokens
- **Email verification** for new user accounts
- **Password hashing** using Argon2 (industry best practice)
- **Rate limiting** on sensitive endpoints (2 requests/minute on `/auth/me`)
- **CORS support** for cross-origin requests

### Additional Features
- **Avatar upload** with Cloudinary integration (auto-resize to 250x250)
- **PostgreSQL database** with SQLAlchemy 2.0 ORM
- **Pydantic v2** validation for request/response data
- **Auto-generated API documentation** (Swagger UI & ReDoc)
- **Sphinx documentation** with automatic GitHub Pages deployment
- **Docker Compose** setup for easy deployment

## 📚 Documentation

- **API Documentation (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **API Documentation (ReDoc)**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Developer Documentation (Sphinx)**: Auto-deployed to GitHub Pages

The Sphinx documentation is automatically built and deployed to GitHub Pages on every push to `main` branch.

## Requirements

- Python 3.11+
- PostgreSQL 16+
- Redis 7+ (for rate limiting)
- Docker & Docker Compose (recommended)
- [uv](https://github.com/astral-sh/uv) package manager

## Quick Start with Docker Compose (Recommended)

### 1. Clone the repository

```bash
git clone <repository-url>
cd goit-pythonweb-hw-10
```

### 2. Configure environment variables

Create `.env` file from example:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database
POSTGRES_USER=contacthub
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=contacthub
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
DATABASE_ECHO=false

# JWT (generate with: python -c "import secrets; print(secrets.token_urlsafe(32))")
SECRET_KEY=your-secret-key-min-32-characters-long
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Email verification (Gmail example)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_FROM=your-email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com
VERIFICATION_TOKEN_EXPIRE_HOURS=24

# Cloudinary (get free account at cloudinary.com)
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Application
BASE_URL=http://localhost:8000
```

### 3. Generate SECRET_KEY

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the output to `SECRET_KEY` in `.env`

### 4. Start all services

```bash
docker-compose up -d
```

This will start:
- PostgreSQL database
- Redis server
- FastAPI application

### 5. Check services status

```bash
docker-compose ps
docker-compose logs -f app
```

### 6. Access the API

- **API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 7. Seed database with test data (optional)

```bash
docker-compose exec app uv run python seed.py
```

This creates test users:
- `john.doe@example.com` / `password123` (verified)
- `jane.smith@example.com` / `password123` (verified)
- `test@example.com` / `testpassword` (unverified)

### 8. Stop services

```bash
docker-compose down

# To also remove database volumes:
docker-compose down -v
```

## Manual Installation (Without Docker)

### 1. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Set up PostgreSQL

Create database:

```bash
createdb contacthub_db
```

### 4. Configure environment

Create and edit `.env` file (see Docker section above)

### 5. Run migrations

```bash
uv run alembic upgrade head
```

### 7. Seed database (optional)

```bash
uv run python seed.py
```

### 8. Run the application

Development mode (with auto-reload):

```bash
uv run fastapi dev src/main.py
```

Production mode:

```bash
uv run fastapi run src/main.py
```

## API Documentation

### Authentication Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/auth/register` | Register new user | No |
| POST | `/auth/login` | Login and get JWT token | No |
| GET | `/auth/verify-email?token=` | Verify email address | No |
| GET | `/auth/me` | Get current user profile | Yes |
| PATCH | `/auth/avatar` | Upload user avatar | Yes |

### Contact Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/contacts/` | Create new contact | Yes (verified) |
| GET | `/contacts/` | Get all contacts (paginated) | Yes (verified) |
| GET | `/contacts/{id}` | Get contact by ID | Yes (verified) |
| PUT | `/contacts/{id}` | Update contact | Yes (verified) |
| DELETE | `/contacts/{id}` | Delete contact | Yes (verified) |
| GET | `/contacts/search/?query=` | Search contacts | Yes (verified) |
| GET | `/contacts/birthdays/` | Get upcoming birthdays | Yes (verified) |

### Status Codes

- `200 OK` - Successful GET/PUT/PATCH request
- `201 Created` - Successful POST request (user/contact created)
- `204 No Content` - Successful DELETE request
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Missing or invalid authentication
- `403 Forbidden` - Email not verified
- `404 Not Found` - Resource not found
- `409 Conflict` - Duplicate email (user or contact)
- `429 Too Many Requests` - Rate limit exceeded
- `500 Internal Server Error` - Server error

## Usage Examples

### 1. Register a new user

```bash
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password123"
  }'
```

Response (201):
```json
{
  "id": 1,
  "email": "user@example.com",
  "is_verified": false,
  "avatar_url": null,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 2. Login and get access token

```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=secure_password123"
```

Response (200):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 3. Create a contact (authenticated)

```bash
curl -X POST "http://localhost:8000/contacts/" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@example.com",
    "phone": "+1-555-0123",
    "birthday": "1990-01-15",
    "additional_data": "Friend from college"
  }'
```

### 4. Search contacts

```bash
curl -X GET "http://localhost:8000/contacts/search/?query=john" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 5. Get upcoming birthdays

```bash
curl -X GET "http://localhost:8000/contacts/birthdays/" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 6. Upload avatar

```bash
curl -X PATCH "http://localhost:8000/auth/avatar" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@/path/to/avatar.jpg"
```

## Using Swagger UI (Recommended for Testing)

1. Open http://localhost:8000/docs
2. Click **"Authorize"** button (top right)
3. Enter credentials:
   - **username**: your email (e.g., `john.doe@example.com`)
   - **password**: your password (e.g., `password123`)
   - Leave `client_id` and `client_secret` empty
4. Click **"Authorize"**
5. Click **"Close"**
6. Now all requests will include authentication token automatically

## Database Migrations

### Create a new migration

```bash
uv run alembic revision --autogenerate -m "description of changes"
```

### Apply migrations

```bash
uv run alembic upgrade head
```

### Rollback migration

```bash
uv run alembic downgrade -1
```

## Email Configuration

### Gmail Setup

1. Enable 2-Factor Authentication in your Google Account
2. Generate an App Password:
   - Go to https://myaccount.google.com/apppasswords
   - Select "Mail" and "Other (Custom name)"
   - Copy the generated password
3. Update `.env`:
   ```env
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=generated-app-password
   MAIL_FROM=your-email@gmail.com
   ```

### Other Email Providers

Update SMTP settings in `.env`:
```env
MAIL_SERVER=smtp.your-provider.com
MAIL_PORT=587
MAIL_USERNAME=your-username
MAIL_PASSWORD=your-password
```

## Cloudinary Setup

1. Create free account at https://cloudinary.com
2. Get credentials from Dashboard
3. Update `.env`:
   ```env
   CLOUDINARY_CLOUD_NAME=your-cloud-name
   CLOUDINARY_API_KEY=your-api-key
   CLOUDINARY_API_SECRET=your-api-secret
   ```

### Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# View app logs only
docker-compose logs -f app

# Restart after code changes
docker-compose up -d --build

# Execute command in container
docker-compose exec app bash
docker-compose exec app uv run python seed.py

# Stop services
docker-compose down

# Stop and remove volumes (database will be deleted!)
docker-compose down -v
```

### Production

Build and tag for production:

```bash
docker build -t contacthub-api:latest .
docker tag contacthub-api:latest your-registry/contacthub-api:latest
docker push your-registry/contacthub-api:latest
```


# Testing. Docker
```bash
docker-compose exec app uv run python seed.py
```

Test credentials:
- Email: `john.doe@example.com`
- Password: `password123`