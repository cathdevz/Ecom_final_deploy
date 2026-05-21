# Docker Setup Guide for Superadmin Application

## Overview
This guide explains how to containerize and run the Superadmin Flask application using Docker.

## Files Created

1. **Dockerfile** - Container image definition
2. **docker-compose.yml** - Multi-container orchestration
3. **.dockerignore** - Exclude unnecessary files from container
4. **.env.example** - Environment variables template

## Prerequisites

- **Docker** - [Download and Install](https://www.docker.com/products/docker-desktop)
- **Docker Compose** - Usually comes with Docker Desktop

### Check Installation
```bash
docker --version
docker-compose --version
```

---

## Quick Start

### Method 1: Docker Compose (Recommended for Development)

```bash
# Build and run the container
docker-compose up --build

# Run in background
docker-compose up -d --build

# View logs
docker-compose logs -f superadmin

# Stop the container
docker-compose down
```

### Method 2: Manual Docker Commands

```bash
# Build the image
docker build -t superadmin-app:latest .

# Run the container
docker run -d \
  --name superadmin \
  -p 5000:5000 \
  -v $(pwd):/app \
  superadmin-app:latest

# View logs
docker logs -f superadmin

# Stop the container
docker stop superadmin
docker rm superadmin
```

---

## Common Commands

### Building
```bash
# Build image
docker build -t superadmin-app:latest .

# Build with no cache (fresh build)
docker build --no-cache -t superadmin-app:latest .
```

### Running
```bash
# Start service
docker-compose up

# Start in background
docker-compose up -d

# Create and run (build if needed)
docker-compose up --build -d

# Run one-off command in container
docker-compose run superadmin python -c "print('Hello')"
```

### Debugging
```bash
# View logs
docker-compose logs superadmin
docker-compose logs -f superadmin  # Follow logs
docker-compose logs --tail 50      # Last 50 lines

# Interactive shell
docker-compose exec superadmin bash
docker-compose exec superadmin python

# Check resource usage
docker stats
```

### Cleanup
```bash
# Stop containers
docker-compose down

# Remove all containers and networks
docker-compose down -v

# Remove unused images
docker image prune

# Remove all unused Docker resources
docker system prune -a
```

---

## Environment Variables

Copy `.env.example` to `.env` and update:

```bash
cp .env.example .env
```

Edit `.env` with your settings:
- `FLASK_ENV` - Set to `production` or `development`
- `SECRET_KEY` - Flask secret key for session management
- Database and email credentials if needed

---

## Accessing the Application

### Local Development
```
http://localhost:5000
```

### From Another Machine on Network
```
http://<your-machine-ip>:5000
```

---

## Production Deployment

### Using Gunicorn (Production Server)

1. Update `requirements.txt`:
```bash
pip install gunicorn==21.2.0
pip freeze > requirements.txt
```

2. Update `docker-compose.yml` to uncomment gunicorn command:
```yaml
command: gunicorn --bind 0.0.0.0:5000 --workers 4 --timeout 120 app:app
```

3. Rebuild and run:
```bash
docker-compose up -d --build
```

### Using Nginx Reverse Proxy

Create `nginx.conf`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://superadmin:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Update `docker-compose.yml` to add nginx service.

---

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs superadmin

# Rebuild everything
docker-compose down -v
docker-compose up --build
```

### Port 5000 already in use
```bash
# Use different port in docker-compose.yml
ports:
  - "8000:5000"
```

### Module not found errors
```bash
# Reinstall dependencies
docker-compose down -v
docker-compose up --build
```

### Permission denied (Windows/Mac)
```bash
# Ensure Docker daemon is running
# Restart Docker Desktop if needed
```

---

## Health Check

The Dockerfile includes a health check that runs every 30 seconds. Monitor container health:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}"
```

---

## Volume Mounting

Current setup mounts the entire project directory (`./:/app`) for live development updates. To disable this in production, remove or modify the volumes section.

---

## Security Notes

⚠️ **Never commit sensitive data:**
- Hardcoded credentials in `app.py` and `super_admin.py` should use environment variables
- Move to `.env` file (already in `.gitignore`)

Example:
```python
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
```

---

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Reference](https://docs.docker.com/compose/compose-file/)
- [Flora Deployment Best Practices](https://docs.docker.com/develop/dev-best-practices/)

---

## Support

For issues or questions, check:
1. Docker logs: `docker-compose logs -f`
2. Container health: `docker ps`
3. Flask debug output in logs

