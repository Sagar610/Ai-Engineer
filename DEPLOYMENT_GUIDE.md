# CodeCraft AI - Deployment & Usage Guide

## 🚀 Overview

CodeCraft AI is a production-ready, AI-powered code generation platform that functions as a Senior Software Engineer. The platform generates high-quality, tested, and optimized code using advanced prompt engineering and AI chaining techniques.

## 🏗️ Architecture

### Tech Stack
- **Backend**: FastAPI (Python 3.11+) with async support
- **Frontend**: Next.js 14 with TypeScript and Tailwind CSS
- **Database**: PostgreSQL 15 with async SQLAlchemy
- **Cache**: Redis 7 for rate limiting and session management
- **AI**: OpenAI GPT-4 Turbo with advanced prompt engineering
- **Payment**: Stripe integration for subscriptions
- **Deployment**: Docker containers with multi-stage builds
- **CI/CD**: GitHub Actions with automated testing and deployment

### Key Features Implemented

#### ✅ **Backend API (FastAPI)**
- **Authentication System**: JWT tokens with refresh capability
- **User Management**: Registration, login, profile management
- **Code Generation**: Advanced AI agent with prompt chaining
- **Rate Limiting**: Redis-based sliding window rate limiting
- **Database Models**: User, Generation, Subscription, Usage tracking
- **Security**: Password hashing, input validation, CORS protection
- **Logging**: Structured logging with request tracking
- **Health Checks**: Comprehensive service health monitoring

#### ✅ **AI Agent System**
- **Senior Engineer Prompts**: Industry best practices and patterns
- **Multi-step Generation**: Architecture planning → Code generation → Self-evaluation
- **Code Types**: Frontend, Backend, Full-stack, Database, Config, Tests
- **Quality Assurance**: Automatic code review and optimization suggestions
- **File Structure**: Multi-file project generation support
- **Error Handling**: Comprehensive error recovery and reporting

#### ✅ **Frontend Application**
- **Modern UI**: Clean, responsive design with dark/light themes
- **TypeScript**: Full type safety and IntelliSense support
- **Tailwind CSS**: Custom design system with animations
- **Code Editor**: Monaco Editor integration with syntax highlighting
- **State Management**: React Query for server state, Zustand for client state
- **Authentication**: Secure JWT token management
- **Real-time Updates**: Live generation status updates

#### ✅ **DevOps & Deployment**
- **Docker Setup**: Multi-stage builds for development and production
- **Docker Compose**: Complete local development environment
- **CI/CD Pipeline**: Automated testing, building, and deployment
- **Health Monitoring**: Service health checks and automated recovery
- **Security Scanning**: Vulnerability assessment in CI pipeline
- **Environment Management**: Secure configuration management

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### 1. Clone Repository
```bash
git clone <repository-url>
cd codecraft-ai
```

### 2. Environment Setup
```bash
# Make deployment script executable
chmod +x deploy.sh

# Deploy development environment
./deploy.sh development
```

This will:
- Set up environment files from templates
- Start PostgreSQL and Redis containers
- Build and start backend and frontend services
- Run database migrations
- Perform health checks

### 3. Access Services
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## 🔧 Configuration

### Required Environment Variables

#### Backend (.env)
```bash
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/codecraft_ai
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-super-secret-jwt-key
ALGORITHM=HS256

# OpenAI
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4-turbo-preview

# Stripe (for payments)
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret

# Optional services
SENDGRID_API_KEY=your-sendgrid-key  # For emails
SENTRY_DSN=your-sentry-dsn  # For error tracking
```

#### Frontend (.env.local)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key
NEXT_PUBLIC_POSTHOG_KEY=your-posthog-key  # For analytics
```

## 🧪 Development

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Database Management
```bash
# Run migrations
docker-compose exec backend python -c "
from app.core.database import init_db
import asyncio
asyncio.run(init_db())
"

# Access PostgreSQL
docker-compose exec postgres psql -U postgres -d codecraft_ai
```

### Testing
```bash
# Backend tests
cd backend
pytest --cov=app

# Frontend tests
cd frontend
npm run test
npm run e2e
```

## 🏭 Production Deployment

### 1. Production Setup
```bash
# Create production secrets
mkdir -p secrets
echo "your-secure-postgres-password" > secrets/postgres_password.txt

# Deploy production environment
./deploy.sh production
```

### 2. Environment Variables
Update production environment variables in:
- `backend/.env` (with production values)
- `frontend/.env.local` (with production URLs)

### 3. SSL/HTTPS Setup
Configure SSL certificates in `infrastructure/docker/nginx/` directory.

### 4. Monitoring
- **Health Checks**: http://localhost/health
- **Logs**: `./deploy.sh logs`
- **Metrics**: Integrated with Sentry and PostHog

## 📊 API Usage

### Authentication
```bash
# Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "SecurePass123!"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "SecurePass123!"}'
```

### Code Generation
```bash
# Generate code
curl -X POST http://localhost:8000/api/v1/generations/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "React Todo App",
    "description": "Create a modern todo application with CRUD operations",
    "generation_type": "frontend",
    "tech_stack": ["React", "TypeScript", "Tailwind CSS"],
    "requirements": {
      "features": ["add", "edit", "delete", "mark complete"],
      "styling": "modern and responsive"
    }
  }'
```

## 🛠️ Maintenance

### Deployment Commands
```bash
./deploy.sh development    # Start development environment
./deploy.sh production     # Start production environment
./deploy.sh logs          # View service logs
./deploy.sh stop          # Stop all services
./deploy.sh cleanup       # Clean up containers and volumes
```

### Database Backup
```bash
# Backup database
docker-compose exec postgres pg_dump -U postgres codecraft_ai > backup.sql

# Restore database
docker-compose exec -T postgres psql -U postgres codecraft_ai < backup.sql
```

### Scaling
```bash
# Scale backend service
docker-compose up --scale backend=3 -d
```

## 🔒 Security Features

- **JWT Authentication**: Secure token-based authentication
- **Password Hashing**: bcrypt with salting
- **Rate Limiting**: Redis-based protection against abuse
- **Input Validation**: Pydantic models with strict validation
- **CORS Protection**: Configurable CORS policies
- **SQL Injection Prevention**: Parameterized queries with SQLAlchemy
- **XSS Protection**: Content Security Policy headers
- **Health Checks**: Automated service monitoring

## 📈 Performance Optimizations

- **Async Operations**: Full async/await support
- **Connection Pooling**: PostgreSQL connection pooling
- **Redis Caching**: Session and rate limit caching
- **Docker Multi-stage**: Optimized container builds
- **Frontend Optimization**: Next.js with automatic bundling
- **CDN Ready**: Static asset optimization
- **Database Indexing**: Optimized database queries

## 🎯 Next Steps

The platform is ready for production use. Additional features that can be implemented:

1. **OAuth Integration**: Google, GitHub, Microsoft authentication
2. **Payment System**: Stripe subscription management
3. **Analytics Dashboard**: User usage and generation metrics
4. **Admin Panel**: User management and system monitoring
5. **WebSocket Support**: Real-time collaboration features
6. **API Keys**: External API access for third-party integrations
7. **Template Library**: Pre-built code templates
8. **Team Features**: Multi-user workspace support

## 📞 Support

For technical support or questions:
- **Documentation**: Check the `/docs` endpoint for API documentation
- **Logs**: Use `./deploy.sh logs` to view detailed service logs
- **Health Status**: Monitor `/health` endpoints for service status
- **GitHub Issues**: Report bugs and feature requests

---

**CodeCraft AI** - Building the future of AI-powered development tools 🚀