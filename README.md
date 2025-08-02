# CodeCraft AI - Senior Software Engineer Agent

🚀 **Production-ready AI platform that generates high-quality, tested, and optimized code like a world-class Senior Software Engineer.**

## Features

### 🎨 Modern Web Interface
- **React + TypeScript + Tailwind CSS** frontend
- Dark/light theme toggle
- Syntax highlighting with Monaco Editor
- Real-time code generation and editing
- Export & copy functionality
- User authentication (JWT + OAuth)

### 🔧 Powerful Backend
- **FastAPI** REST API with automatic OpenAPI docs
- Token-based authentication & authorization
- Rate limiting & abuse protection
- Comprehensive logging & error tracking
- Modular, scalable architecture

### 🧠 AI Agent Capabilities
- **Senior Engineer-level code generation**
- Multi-language support (React, Node.js, Python, etc.)
- Intelligent prompt engineering & chaining
- Self-evaluation & optimization
- Architecture planning & best practices
- Test generation & error handling

### 💎 Advanced Features
- **Multi-file project generation**
- Code refactoring & optimization modes
- Follow-up questions & iterative editing
- Template library for common patterns
- Performance & security best practices

### 💰 Business Features
- **Stripe payment integration** (Freemium + Pro)
- Usage analytics with PostHog
- Admin dashboard for user management
- Rate limiting based on subscription tiers
- Comprehensive monitoring & error tracking

## Tech Stack

### Frontend
- **React 18** with TypeScript
- **Tailwind CSS** for styling
- **Monaco Editor** for code editing
- **React Query** for state management
- **React Router** for navigation
- **Zustand** for global state

### Backend
- **FastAPI** with Python 3.11+
- **PostgreSQL** database
- **Redis** for caching & rate limiting
- **JWT** authentication
- **OpenAI API** integration
- **Stripe** for payments

### DevOps & Deployment
- **Docker** containerization
- **GitHub Actions** CI/CD
- **Vercel** for frontend deployment
- **Render/Fly.io** for backend deployment
- **Sentry** for error tracking
- **PostHog** for analytics

## Quick Start

### Prerequisites
- Node.js 18+
- Python 3.11+
- Docker & Docker Compose
- PostgreSQL
- Redis

### Local Development

1. **Clone & Setup**
```bash
git clone <repository-url>
cd codecraft-ai
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
cp .env.example .env
# Configure your environment variables
uvicorn app.main:app --reload
```

3. **Frontend Setup**
```bash
cd frontend
npm install
cp .env.example .env.local
# Configure your environment variables
npm run dev
```

4. **Docker Setup (Alternative)**
```bash
docker-compose up -d
```

### Production Deployment

1. **Frontend (Vercel)**
```bash
npm run build
vercel --prod
```

2. **Backend (Render/Fly.io)**
```bash
docker build -t codecraft-backend .
# Deploy to your chosen platform
```

## Environment Variables

### Backend (.env)
```
DATABASE_URL=postgresql://user:pass@localhost/codecraft
REDIS_URL=redis://localhost:6379
SECRET_KEY=your-jwt-secret
OPENAI_API_KEY=your-openai-key
STRIPE_SECRET_KEY=your-stripe-secret
SENTRY_DSN=your-sentry-dsn
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=your-stripe-public-key
NEXT_PUBLIC_POSTHOG_KEY=your-posthog-key
```

## API Documentation

- **Local**: http://localhost:8000/docs
- **Production**: https://api.codecraft-ai.com/docs

## Architecture

```
codecraft-ai/
├── frontend/          # React TypeScript app
├── backend/           # FastAPI Python app
├── shared/            # Shared types & utilities
├── infrastructure/    # Docker, CI/CD configs
└── docs/             # Documentation
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - see LICENSE file for details.

## Support

- 📧 Email: support@codecraft-ai.com
- 📚 Docs: https://docs.codecraft-ai.com
- 💬 Discord: https://discord.gg/codecraft-ai

---

**Built with ❤️ by developers, for developers**