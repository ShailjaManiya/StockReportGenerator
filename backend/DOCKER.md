# Docker Deployment Guide

## Quick Start

Deploy the MarketFeeder API using Docker with a single command:

```bash
make deploy-docker
```

This command will:
1. Stop any existing container
2. Remove the old container
3. Build the Docker image
4. Run the container with proper port mapping
5. Expose the API on `http://localhost:8000`

## Prerequisites

- Docker installed and running
- `.env` file configured (will be created from `env.example` if missing)

## Available Docker Commands

### Deploy
```bash
make deploy-docker    # Build and deploy (stops old, builds new, runs)
```

### Build
```bash
make docker-build     # Build Docker image only
```

### Container Management
```bash
make docker-stop      # Stop running container
make docker-rm        # Remove container
make docker-clean     # Remove container and image
```

### Debugging
```bash
make docker-logs      # View container logs (follow mode)
make docker-shell     # Open interactive shell in container
```

## Manual Docker Commands

If you prefer to use Docker directly:

### Build Image
```bash
docker build -t marketfeeder-api:latest .
```

### Run Container
```bash
docker run -d \
  --name marketfeeder-api \
  --restart unless-stopped \
  -p 8000:8000 \
  --env-file .env \
  -v $(pwd)/src/uploads:/app/src/uploads \
  -v $(pwd)/src/chroma_db:/app/src/chroma_db \
  marketfeeder-api:latest
```

### View Logs
```bash
docker logs -f marketfeeder-api
```

### Stop Container
```bash
docker stop marketfeeder-api
docker rm marketfeeder-api
```

## Production Features

The Dockerfile includes:

- **Multi-stage build**: Smaller final image size
- **Non-root user**: Enhanced security
- **Health checks**: Automatic container health monitoring
- **Production settings**: Optimized uvicorn workers
- **Volume mounts**: Persistent storage for uploads and ChromaDB
- **Environment variables**: Configurable via `.env` file

## Environment Variables

### Setup

1. **Create `.env` file**:
   ```bash
   cp env.example .env
   # or for Docker-specific settings:
   cp env.docker.example .env
   ```

2. **Validate environment variables**:
   ```bash
   make check-env
   ```

3. **Update critical variables**:
   - `SECRET_KEY`: Generate a strong key: `openssl rand -hex 32`
   - `MONGODB_URL`: See MongoDB configuration below
   - `OPENAI_API_KEY`: Required for stock analysis
   - Other API keys as needed

### MongoDB Configuration for Docker

**Important**: When running in Docker, `localhost` won't work for MongoDB connections.

**Option 1: MongoDB in Docker Compose** (Recommended)
```bash
# Use docker-compose.yml - MongoDB URL is automatically set
docker-compose up -d
```

**Option 2: MongoDB on Host Machine**
```bash
# In .env file, use:
MONGODB_URL=mongodb://host.docker.internal:27017
```

**Option 3: MongoDB on Network**
```bash
# In .env file, use your host's IP:
MONGODB_URL=mongodb://192.168.1.100:27017
```

**Option 4: MongoDB in Separate Container**
```bash
# In .env file, use container name or service name:
MONGODB_URL=mongodb://mongodb:27017
```

### Key Variables

- `MONGODB_URL`: MongoDB connection string (see above)
- `SECRET_KEY`: JWT secret key (generate with `openssl rand -hex 32`)
- `OPENAI_API_KEY`: OpenAI API key (required for insights)
- `RATE_LIMIT_ENABLED`: Enable/disable rate limiting
- `SERPER_API_KEY`: For news fetching (optional)
- `ALPHA_VANTAGE_API_KEY`: For price data (optional)

### Environment Validation

Before deploying, validate your environment:
```bash
make check-env
```

This will:
- Check if `.env` file exists
- Warn about default SECRET_KEY
- Warn about localhost MongoDB URL
- Verify required variables

## Port Configuration

Default port: `8000`

To change the port, modify the `DOCKER_PORT` variable in the Makefile or use:
```bash
docker run -p YOUR_PORT:8000 ...
```

## Health Check

The container includes a health check endpoint:
- Health endpoint: `http://localhost:8000/health`
- Worker check: `http://localhost:8000/worker-check`

## Troubleshooting

### Container won't start
1. Check logs: `make docker-logs`
2. Validate environment: `make check-env`
3. Verify `.env` file exists and is properly configured
4. Ensure port 8000 is not already in use

### Permission issues
The container runs as non-root user (UID 1000). If you have permission issues with volumes, ensure the host directories are accessible:
```bash
sudo chown -R 1000:1000 src/uploads src/chroma_db
```

### MongoDB connection issues
**Error**: `Connection refused` or `Cannot connect to MongoDB`

**Solutions**:
1. If MongoDB is on host: Use `host.docker.internal` instead of `localhost`
   ```bash
   MONGODB_URL=mongodb://host.docker.internal:27017
   ```
2. If MongoDB is in Docker: Use service/container name
   ```bash
   MONGODB_URL=mongodb://mongodb:27017
   ```
3. Check MongoDB is running: `docker ps` or `systemctl status mongod`
4. Check network connectivity from container:
   ```bash
   make docker-shell
   # Inside container:
   ping host.docker.internal  # or your MongoDB host
   ```

### Environment variables not loading
1. Ensure `.env` file exists in `backend/` directory
2. Check file permissions: `ls -la .env`
3. Verify variables are set: `make docker-shell` then `env | grep MONGODB`
4. Restart container after changing `.env`: `make deploy-docker`

### Missing API keys
Some features require API keys:
- **Stock Analysis**: Requires `OPENAI_API_KEY`
- **News**: Optional `SERPER_API_KEY`
- **Price Data**: Optional `ALPHA_VANTAGE_API_KEY`

Check logs for specific missing key errors.

## Production Deployment

For production, consider:
- Using Docker Compose for multi-container setup
- Setting up reverse proxy (nginx/traefik)
- Using environment-specific `.env` files
- Implementing proper secrets management
- Setting up monitoring and logging
- Using container orchestration (Kubernetes, Docker Swarm)

