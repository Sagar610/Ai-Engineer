#!/bin/bash

# CodeCraft AI Deployment Script
# Usage: ./deploy.sh [development|production|staging]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default environment
ENVIRONMENT=${1:-development}

echo -e "${BLUE}🚀 CodeCraft AI Deployment Script${NC}"
echo -e "${BLUE}Environment: ${ENVIRONMENT}${NC}"
echo ""

# Function to check dependencies
check_dependencies() {
    echo -e "${YELLOW}🔍 Checking dependencies...${NC}"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}❌ Docker is not installed${NC}"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}❌ Docker Compose is not installed${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✅ Dependencies check passed${NC}"
}

# Function to setup environment files
setup_environment() {
    echo -e "${YELLOW}📝 Setting up environment files...${NC}"
    
    # Backend environment
    if [ ! -f "backend/.env" ]; then
        echo -e "${YELLOW}Creating backend/.env from template...${NC}"
        cp backend/.env.example backend/.env
        echo -e "${YELLOW}Please update backend/.env with your actual values${NC}"
    fi
    
    # Frontend environment
    if [ ! -f "frontend/.env.local" ]; then
        echo -e "${YELLOW}Creating frontend/.env.local from template...${NC}"
        cp frontend/.env.example frontend/.env.local
        echo -e "${YELLOW}Please update frontend/.env.local with your actual values${NC}"
    fi
    
    echo -e "${GREEN}✅ Environment setup complete${NC}"
}

# Function to deploy development environment
deploy_development() {
    echo -e "${YELLOW}🛠️ Deploying development environment...${NC}"
    
    # Stop existing containers
    docker-compose down -v 2>/dev/null || true
    
    # Build and start services
    docker-compose up --build -d
    
    # Wait for services to be ready
    echo -e "${YELLOW}⏳ Waiting for services to start...${NC}"
    sleep 30
    
    # Check service health
    check_services
    
    echo -e "${GREEN}✅ Development environment deployed successfully!${NC}"
    echo ""
    echo -e "${BLUE}📋 Service URLs:${NC}"
    echo -e "  Frontend: http://localhost:3000"
    echo -e "  Backend:  http://localhost:8000"
    echo -e "  API Docs: http://localhost:8000/docs"
    echo ""
}

# Function to deploy production environment
deploy_production() {
    echo -e "${YELLOW}🏭 Deploying production environment...${NC}"
    
    # Validate production environment
    if [ ! -f "secrets/postgres_password.txt" ]; then
        echo -e "${RED}❌ Production secrets not found${NC}"
        echo -e "${YELLOW}Please create secrets/postgres_password.txt${NC}"
        exit 1
    fi
    
    # Stop existing containers
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml down
    
    # Build and start production services
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
    
    # Wait for services
    echo -e "${YELLOW}⏳ Waiting for production services to start...${NC}"
    sleep 60
    
    # Check service health
    check_services
    
    echo -e "${GREEN}✅ Production environment deployed successfully!${NC}"
    echo ""
    echo -e "${BLUE}📋 Production URLs:${NC}"
    echo -e "  Frontend: http://localhost (via Nginx)"
    echo -e "  Backend:  http://localhost/api"
    echo ""
}

# Function to check service health
check_services() {
    echo -e "${YELLOW}🏥 Checking service health...${NC}"
    
    # Check backend health
    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null; then
            echo -e "${GREEN}✅ Backend is healthy${NC}"
            break
        fi
        
        if [ $i -eq 30 ]; then
            echo -e "${RED}❌ Backend health check failed${NC}"
            docker-compose logs backend
            exit 1
        fi
        
        sleep 2
    done
    
    # Check frontend health (development only)
    if [ "$ENVIRONMENT" == "development" ]; then
        for i in {1..30}; do
            if curl -s http://localhost:3000 > /dev/null; then
                echo -e "${GREEN}✅ Frontend is healthy${NC}"
                break
            fi
            
            if [ $i -eq 30 ]; then
                echo -e "${RED}❌ Frontend health check failed${NC}"
                docker-compose logs frontend
                exit 1
            fi
            
            sleep 2
        done
    fi
}

# Function to run database migrations
run_migrations() {
    echo -e "${YELLOW}🗃️ Running database migrations...${NC}"
    
    docker-compose exec backend python -c "
from app.core.database import init_db
import asyncio
asyncio.run(init_db())
print('Database initialized successfully')
"
    
    echo -e "${GREEN}✅ Database migrations completed${NC}"
}

# Function to show logs
show_logs() {
    echo -e "${YELLOW}📄 Showing service logs...${NC}"
    docker-compose logs -f
}

# Function to stop services
stop_services() {
    echo -e "${YELLOW}🛑 Stopping services...${NC}"
    docker-compose down
    echo -e "${GREEN}✅ Services stopped${NC}"
}

# Function to cleanup
cleanup() {
    echo -e "${YELLOW}🧹 Cleaning up...${NC}"
    docker-compose down -v
    docker system prune -f
    echo -e "${GREEN}✅ Cleanup completed${NC}"
}

# Main script logic
case $ENVIRONMENT in
    "development")
        check_dependencies
        setup_environment
        deploy_development
        run_migrations
        ;;
    "production")
        check_dependencies
        setup_environment
        deploy_production
        run_migrations
        ;;
    "staging")
        check_dependencies
        setup_environment
        deploy_development  # Use development setup for staging
        run_migrations
        ;;
    "logs")
        show_logs
        ;;
    "stop")
        stop_services
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        echo -e "${RED}❌ Invalid environment: $ENVIRONMENT${NC}"
        echo -e "${YELLOW}Usage: $0 [development|production|staging|logs|stop|cleanup]${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}🎉 Deployment completed successfully!${NC}"