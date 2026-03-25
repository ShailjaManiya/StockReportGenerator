# MarketFeeder Backend API

Production-ready FastAPI backend with authentication, MongoDB integration, and Docker support.

## Features

- ✅ FastAPI with async/await support
- ✅ User registration and login with salt + SHA-256 password hashing
- ✅ JWT token-based authentication
- ✅ MongoDB integration with Motor (async driver)
- ✅ Production-ready Dockerfile
- ✅ Environment-based configuration
- ✅ Makefile for easy development workflow

## Project Structure

```
backend/
├── src/
│   ├── app.py              # Application entry point
│   ├── serve.py            # Server configurations
│   ├── config.py           # Environment configuration
│   ├── server.py           # Server initialization (MongoDB, etc.)
│   ├── routes/
│   │   ├── __init__.py
│   │   └── auth.py         # Authentication routes
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py         # User models
│   └── utils/
│       ├── __init__.py
│       └── auth.py         # Authentication utilities
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── env.example
```

## Quick Start

### Using Makefile (Recommended)

1. **Setup development environment:**
   ```bash
   make dev
   ```

2. **Activate virtual environment:**
   ```bash
   source venv/bin/activate
   ```

3. **Start the server:**
   ```bash
   make start
   ```

4. **Clean up:**
   ```bash
   make clean-all
   ```

### Manual Setup

1. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

4. **Start MongoDB** (if not using Docker):
   ```bash
   # Make sure MongoDB is running on localhost:27017
   ```

5. **Run the server:**
   ```bash
   cd src
   uvicorn app:app --host 0.0.0.0 --port 8000 --reload
   ```

## Docker Deployment

### Using Docker Compose (includes MongoDB)

```bash
docker-compose up -d
```

### Using Docker only

1. **Build the image:**
   ```bash
   docker build -t marketfeeder-api .
   ```

2. **Run the container:**
   ```bash
   docker run -d \
     -p 8000:8000 \
     --env-file .env \
     --name marketfeeder-api \
     marketfeeder-api
   ```

## API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register a new user
- `POST /api/v1/auth/login` - Login and get access token
- `GET /api/v1/auth/me` - Get current user (requires authentication)

### Health Check

- `GET /` - Root endpoint
- `GET /health` - Health check endpoint

## Environment Variables

See `env.example` for all available environment variables:

- `MONGODB_URL` - MongoDB connection string
- `MONGODB_DB_NAME` - Database name
- `SECRET_KEY` - JWT secret key (change in production!)
- `ACCESS_TOKEN_EXPIRE_MINUTES` - Token expiration time
- `DEBUG` - Enable debug mode

## Security Features

- **Password Hashing**: SHA-256 with random salt (32 bytes)
- **JWT Tokens**: Secure token-based authentication
- **CORS**: Configurable CORS middleware
- **Input Validation**: Pydantic models for request validation

## Development

The server runs with auto-reload in development mode. Access the API at:
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Production Considerations

1. Change `SECRET_KEY` in production
2. Set `DEBUG=False`
3. Configure proper CORS origins
4. Use environment variables for sensitive data
5. Set up proper MongoDB authentication
6. Use HTTPS in production
7. Configure proper logging
8. Set up monitoring and health checks

