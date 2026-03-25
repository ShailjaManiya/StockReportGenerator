.PHONY: dev clean-all start install help docker-build docker-stop docker-rm deploy-docker docker-logs docker-shell docker-clean check-env

# Variables
VENV_DIR := venv
PYTHON := python3
PIP := $(VENV_DIR)/bin/pip
PYTHON_VENV := $(VENV_DIR)/bin/python
UVICORN := $(VENV_DIR)/bin/uvicorn

# Docker variables
DOCKER_IMAGE_NAME := marketfeeder-api
DOCKER_CONTAINER_NAME := marketfeeder-api
DOCKER_PORT := 8000
DOCKER_TAG := latest

help:
	@echo "Available commands:"
	@echo ""
	@echo "Development:"
	@echo "  make dev        - Create virtual environment and install dependencies"
	@echo "  make clean-all  - Remove virtual environment and clean cache files"
	@echo "  make start      - Start the FastAPI server (requires activated venv)"
	@echo "  make install    - Install dependencies in existing venv"
	@echo ""
	@echo "Docker:"
	@echo "  make deploy-docker  - Build and deploy Docker container (stops old, builds new, runs)"
	@echo "  make docker-build   - Build Docker image"
	@echo "  make docker-stop    - Stop Docker container"
	@echo "  make docker-rm      - Remove Docker container"
	@echo "  make docker-logs    - Show Docker container logs"
	@echo "  make docker-shell   - Open shell in Docker container"
	@echo "  make docker-clean   - Remove Docker image and container"
	@echo "  make check-env      - Validate environment variables in .env file"

dev:
	@echo "Creating virtual environment..."
	@$(PYTHON) -m venv $(VENV_DIR)
	@echo "Installing dependencies..."
	@$(PIP) install --upgrade pip
	@$(PIP) install -r requirements.txt
	@echo "Creating .env file from env.example..."
	@if [ ! -f .env ]; then \
		cp env.example .env; \
		echo "Created .env file. Please update it with your configuration."; \
	else \
		echo ".env file already exists."; \
	fi
	@echo ""
	@echo "Virtual environment created successfully!"
	@echo "To activate it, run: source $(VENV_DIR)/bin/activate"
	@echo "Then you can run: make start"

install:
	@if [ ! -d $(VENV_DIR) ]; then \
		echo "Virtual environment not found. Run 'make dev' first."; \
		exit 1; \
	fi
	@echo "Installing/updating dependencies..."
	@$(PIP) install --upgrade pip
	@$(PIP) install -r requirements.txt
	@echo "Dependencies installed successfully!"

clean-all:
	@echo "Cleaning up..."
	@rm -rf $(VENV_DIR)
	@find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type f -name "*.pyd" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -r {} + 2>/dev/null || true
	@echo "Cleanup complete!"

start:
	@if [ ! -d $(VENV_DIR) ]; then \
		echo "Virtual environment not found. Run 'make dev' first."; \
		exit 1; \
	fi
	@if [ ! -f .env ]; then \
		echo ".env file not found. Creating from env.example..."; \
		cp env.example .env; \
		echo "Please update .env with your configuration."; \
	fi
	@echo "Starting FastAPI server..."
	@if [ -n "$$VIRTUAL_ENV" ]; then \
		cd src && python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload; \
	else \
		cd src && $(PYTHON_VENV) -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload; \
	fi

# Docker commands
docker-build:
	@echo "Building Docker image: $(DOCKER_IMAGE_NAME):$(DOCKER_TAG)"
	@docker build -t $(DOCKER_IMAGE_NAME):$(DOCKER_TAG) .
	@echo "Docker image built successfully!"

docker-stop:
	@echo "Stopping Docker container: $(DOCKER_CONTAINER_NAME)"
	@docker stop $(DOCKER_CONTAINER_NAME) 2>/dev/null || echo "Container not running"
	@echo "Container stopped."

docker-rm:
	@echo "Removing Docker container: $(DOCKER_CONTAINER_NAME)"
	@docker rm $(DOCKER_CONTAINER_NAME) 2>/dev/null || echo "Container does not exist"
	@echo "Container removed."

check-env:
	@echo "Checking environment variables..."
	@if [ ! -f .env ]; then \
		echo "ERROR: .env file not found!"; \
		echo "Please create .env file from env.example and configure it."; \
		echo "Run: cp env.example .env"; \
		exit 1; \
	fi
	@echo "✓ .env file exists"
	@if grep -q "^SECRET_KEY=.*your-secret-key-change-in-production" .env 2>/dev/null || grep -q "^SECRET_KEY=your-secret-key-change-in-production" .env 2>/dev/null; then \
		echo "⚠ WARNING: SECRET_KEY appears to be using default value. Please change it for production!"; \
		echo "   Generate a secure key: openssl rand -hex 32"; \
	fi
	@if ! grep -q "^MONGODB_URL=.*" .env 2>/dev/null; then \
		echo "⚠ WARNING: MONGODB_URL not found in .env"; \
	fi
	@if grep -q "^MONGODB_URL=mongodb://localhost" .env 2>/dev/null; then \
		echo "⚠ WARNING: MONGODB_URL uses 'localhost'. For Docker, use 'host.docker.internal' or host IP if MongoDB is on host machine."; \
	fi
	@if grep -q "^OPENAI_API_KEY=.*your-openai-api-key" .env 2>/dev/null || grep -q "^OPENAI_API_KEY=$" .env 2>/dev/null; then \
		echo "⚠ WARNING: OPENAI_API_KEY not configured. Stock analysis features will not work."; \
	fi
	@echo "Environment check complete!"

deploy-docker: docker-stop docker-rm docker-build check-env
	@echo ""
	@echo "Deploying Docker container..."
	@echo "Starting container: $(DOCKER_CONTAINER_NAME)"
	@docker run -d \
		--name $(DOCKER_CONTAINER_NAME) \
		--restart unless-stopped \
		-p $(DOCKER_PORT):8000 \
		--env-file .env \
		-v $$(pwd)/src/uploads:/app/src/uploads \
		-v $$(pwd)/src/chroma_db:/app/src/chroma_db \
		$(DOCKER_IMAGE_NAME):$(DOCKER_TAG)
	@echo ""
	@echo "=========================================="
	@echo "Docker container deployed successfully!"
	@echo "=========================================="
	@echo "Container name: $(DOCKER_CONTAINER_NAME)"
	@echo "Image: $(DOCKER_IMAGE_NAME):$(DOCKER_TAG)"
	@echo "Port: http://localhost:$(DOCKER_PORT)"
	@echo "Health check: http://localhost:$(DOCKER_PORT)/health"
	@echo ""
	@echo "Environment:"
	@echo "  ✓ Environment variables loaded from .env"
	@echo "  ✓ Volumes mounted for persistent data"
	@echo ""
	@echo "Useful commands:"
	@echo "  make docker-logs   - View container logs"
	@echo "  make docker-shell   - Open shell in container"
	@echo "  make docker-stop    - Stop the container"
	@echo "  make check-env      - Validate environment variables"
	@echo ""
	@echo "Note: If you see connection errors, check MONGODB_URL in .env"
	@echo "      For Docker, use 'host.docker.internal' instead of 'localhost'"
	@echo ""

docker-logs:
	@echo "Showing logs for container: $(DOCKER_CONTAINER_NAME)"
	@docker logs -f $(DOCKER_CONTAINER_NAME)

docker-shell:
	@echo "Opening shell in container: $(DOCKER_CONTAINER_NAME)"
	@docker exec -it $(DOCKER_CONTAINER_NAME) /bin/bash

docker-clean: docker-stop docker-rm
	@echo "Removing Docker image: $(DOCKER_IMAGE_NAME):$(DOCKER_TAG)"
	@docker rmi $(DOCKER_IMAGE_NAME):$(DOCKER_TAG) 2>/dev/null || echo "Image does not exist"
	@echo "Docker cleanup complete!"

