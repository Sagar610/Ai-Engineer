"""
AI Agent Service - The core Senior Software Engineer AI.
Implements intelligent code generation with prompt engineering and chaining.
"""

import json
import time
from typing import Dict, List, Optional, Any, Tuple
from openai import AsyncOpenAI
import asyncio
import logging
from dataclasses import dataclass

from app.core.config import settings
from app.models.generation import GenerationType

logger = logging.getLogger(__name__)


@dataclass
class GenerationRequest:
    """Structured request for code generation."""
    title: str
    description: str
    generation_type: GenerationType
    tech_stack: List[str]
    requirements: Dict[str, Any]
    context: Optional[str] = None
    complexity: str = "medium"  # simple, medium, complex
    include_tests: bool = True
    include_docs: bool = True


@dataclass 
class GenerationResult:
    """Result of code generation."""
    generated_code: str
    file_structure: Dict[str, Any]
    explanation: str
    suggestions: List[str]
    confidence_score: float
    complexity_score: int
    tokens_used: int
    processing_time: float


class PromptTemplates:
    """Collection of prompt templates for different generation types."""
    
    SYSTEM_PROMPT = """You are a world-class Senior Software Engineer AI with 15+ years of experience. 
You write production-ready, scalable, and maintainable code following industry best practices.

Your expertise includes:
- Clean Architecture & Design Patterns
- Test-Driven Development (TDD)
- Security Best Practices
- Performance Optimization
- Code Documentation
- Error Handling & Edge Cases
- Accessibility (a11y) Standards
- SEO & Web Performance

Always:
1. Plan the architecture before coding
2. Write self-documenting, readable code
3. Include comprehensive error handling
4. Add appropriate comments and documentation
5. Follow security best practices
6. Optimize for performance
7. Include tests when requested
8. Consider edge cases and validation
9. Use modern, industry-standard approaches
10. Provide clear explanations and suggestions

Code Style Guidelines:
- Use TypeScript for frontend (React)
- Use Python 3.11+ for backend (FastAPI)
- Follow PEP 8 for Python, ESLint/Prettier for JS/TS
- Use semantic variable and function names
- Implement proper type hints/annotations
- Add JSDoc/docstrings for all functions
"""

    FRONTEND_PROMPT = """Create a modern, responsive React component with TypeScript.
Focus on:
- Modern React patterns (hooks, functional components)
- TypeScript interfaces and proper typing
- Responsive design with Tailwind CSS
- Accessibility (ARIA labels, semantic HTML)
- Performance optimization (React.memo, useMemo, useCallback)
- Error boundaries and loading states
- Clean prop interfaces and component composition

Requirements: {requirements}
Tech Stack: {tech_stack}
Context: {context}

Provide:
1. Complete component code with TypeScript
2. Proper styling with Tailwind CSS
3. Error handling and loading states
4. Tests if requested
5. Usage examples
"""

    BACKEND_PROMPT = """Create a robust backend API with proper architecture.
Focus on:
- RESTful API design with FastAPI
- Proper error handling and validation
- Security (authentication, authorization, input validation)
- Database operations with SQLAlchemy
- Async/await patterns
- Comprehensive logging
- API documentation with OpenAPI
- Rate limiting and caching strategies
- Clean separation of concerns

Requirements: {requirements}
Tech Stack: {tech_stack}
Context: {context}

Provide:
1. Complete API endpoints with proper routing
2. Pydantic models for request/response validation
3. Database models and migrations
4. Authentication and authorization
5. Error handling middleware
6. Tests if requested
7. API documentation
"""

    FULLSTACK_PROMPT = """Create a complete full-stack application architecture.
Focus on:
- Frontend-backend integration
- State management (React Query/SWR)
- Authentication flow (JWT tokens)
- Real-time features (WebSockets if needed)
- Database design and relationships
- File structure and organization
- Deployment considerations
- Security implementation
- Performance optimization

Requirements: {requirements}
Tech Stack: {tech_stack}
Context: {context}

Provide:
1. Complete project structure
2. Frontend components and pages
3. Backend API endpoints
4. Database schema
5. Authentication system
6. Configuration files
7. Deployment scripts
8. Documentation
"""

    OPTIMIZATION_PROMPT = """Analyze and optimize the provided code for:
- Performance improvements
- Memory usage optimization
- Code readability and maintainability
- Security vulnerabilities
- Best practice adherence
- Error handling improvements
- Test coverage gaps

Original Code: {context}
Requirements: {requirements}

Provide:
1. Optimized code with improvements highlighted
2. Detailed explanation of changes made
3. Performance benchmarks where applicable
4. Security improvements
5. Refactoring suggestions
"""

    REFACTOR_PROMPT = """Refactor the provided code to improve:
- Code structure and organization
- Design patterns implementation
- Separation of concerns
- Reusability and modularity
- Type safety and error handling
- Documentation and comments
- Test coverage

Original Code: {context}
Requirements: {requirements}

Provide:
1. Refactored code with clear improvements
2. Explanation of architectural changes
3. Migration guide if needed
4. Updated tests
5. Documentation updates
"""


class AIAgent:
    """
    Senior Software Engineer AI Agent.
    Handles code generation with advanced prompt engineering and chaining.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
    
    async def generate_code(self, request: GenerationRequest) -> GenerationResult:
        """
        Main code generation method with intelligent prompt chaining.
        
        Args:
            request: Structured generation request
            
        Returns:
            Complete generation result with code, explanation, and metadata
        """
        start_time = time.time()
        
        try:
            # Step 1: Analyze and plan architecture
            architecture_plan = await self._analyze_architecture(request)
            
            # Step 2: Generate main code based on type
            generated_code = await self._generate_main_code(request, architecture_plan)
            
            # Step 3: Generate supporting files if needed
            file_structure = await self._generate_file_structure(request, generated_code)
            
            # Step 4: Self-evaluate and optimize
            evaluation = await self._self_evaluate(generated_code, request)
            
            # Step 5: Generate explanation and suggestions
            explanation = await self._generate_explanation(
                generated_code, request, architecture_plan, evaluation
            )
            suggestions = await self._generate_suggestions(request, evaluation)
            
            processing_time = time.time() - start_time
            
            return GenerationResult(
                generated_code=generated_code,
                file_structure=file_structure,
                explanation=explanation,
                suggestions=suggestions,
                confidence_score=evaluation.get("confidence", 0.85),
                complexity_score=evaluation.get("complexity", 5),
                tokens_used=evaluation.get("tokens_used", 0),
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Code generation failed: {e}")
            raise
    
    async def _analyze_architecture(self, request: GenerationRequest) -> Dict[str, Any]:
        """Analyze requirements and plan architecture."""
        prompt = f"""As a Senior Software Engineer, analyze these requirements and create an architectural plan:

Title: {request.title}
Description: {request.description}
Type: {request.generation_type}
Tech Stack: {', '.join(request.tech_stack)}
Requirements: {json.dumps(request.requirements, indent=2)}
Complexity: {request.complexity}

Provide a detailed architectural plan including:
1. Overall architecture approach
2. Key components and their responsibilities
3. Data flow and relationships
4. Security considerations
5. Performance considerations
6. Scalability factors
7. Testing strategy

Return as JSON with the structure:
{{
    "architecture_type": "...",
    "components": [...],
    "data_flow": "...",
    "security_approach": "...",
    "performance_strategy": "...",
    "testing_approach": "..."
}}"""

        response = await self._make_api_call(prompt, temperature=0.3)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"architecture_type": "standard", "components": []}
    
    async def _generate_main_code(
        self, 
        request: GenerationRequest, 
        architecture_plan: Dict[str, Any]
    ) -> str:
        """Generate the main code based on generation type."""
        
        # Select appropriate prompt template
        if request.generation_type == GenerationType.FRONTEND:
            template = PromptTemplates.FRONTEND_PROMPT
        elif request.generation_type == GenerationType.BACKEND:
            template = PromptTemplates.BACKEND_PROMPT
        elif request.generation_type == GenerationType.FULLSTACK:
            template = PromptTemplates.FULLSTACK_PROMPT
        elif request.generation_type == GenerationType.REFACTOR:
            template = PromptTemplates.REFACTOR_PROMPT
        elif request.generation_type == GenerationType.OPTIMIZE:
            template = PromptTemplates.OPTIMIZATION_PROMPT
        else:
            template = PromptTemplates.BACKEND_PROMPT  # Default
        
        prompt = template.format(
            requirements=json.dumps(request.requirements, indent=2),
            tech_stack=', '.join(request.tech_stack),
            context=request.context or "No additional context provided"
        )
        
        # Add architecture plan to prompt
        enhanced_prompt = f"""
{prompt}

Architectural Plan: {json.dumps(architecture_plan, indent=2)}

Follow the architectural plan and implement according to Senior Engineer standards.
Include comprehensive error handling, proper typing, and detailed comments.
"""
        
        return await self._make_api_call(
            enhanced_prompt, 
            system_prompt=PromptTemplates.SYSTEM_PROMPT,
            temperature=0.1
        )
    
    async def _generate_file_structure(
        self, 
        request: GenerationRequest, 
        main_code: str
    ) -> Dict[str, Any]:
        """Generate supporting files and project structure."""
        
        if request.generation_type in [GenerationType.FULLSTACK, GenerationType.BACKEND]:
            prompt = f"""Based on this main code, create a complete file structure for a production application:

{main_code[:2000]}...

Generate a JSON structure representing all necessary files including:
- Configuration files (package.json, requirements.txt, etc.)
- Environment files
- Docker configuration
- CI/CD configuration
- Tests
- Documentation
- Utility files

Format:
{{
    "files": {{
        "path/to/file.ext": {{
            "content": "file content...",
            "description": "purpose of this file"
        }}
    }},
    "directories": [...],
    "setup_instructions": [...]
}}"""
            
            response = await self._make_api_call(prompt, temperature=0.2)
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                return {"files": {}, "directories": []}
        
        return {"files": {}, "directories": []}
    
    async def _self_evaluate(
        self, 
        code: str, 
        request: GenerationRequest
    ) -> Dict[str, Any]:
        """Self-evaluate the generated code for quality and improvements."""
        
        prompt = f"""As a Senior Code Reviewer, evaluate this generated code:

Code:
{code[:3000]}...

Requirements:
{json.dumps(request.requirements, indent=2)}

Evaluate on:
1. Code quality (1-10)
2. Security (1-10)
3. Performance (1-10)
4. Maintainability (1-10)
5. Best practices adherence (1-10)
6. Error handling (1-10)
7. Documentation quality (1-10)

Return JSON:
{{
    "overall_score": 8.5,
    "confidence": 0.92,
    "complexity": 6,
    "quality_scores": {{
        "code_quality": 9,
        "security": 8,
        "performance": 8,
        "maintainability": 9,
        "best_practices": 8,
        "error_handling": 7,
        "documentation": 8
    }},
    "issues_found": [...],
    "improvements": [...],
    "tokens_used": 2500
}}"""
        
        response = await self._make_api_call(prompt, temperature=0.1)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "overall_score": 8.0,
                "confidence": 0.85,
                "complexity": 5,
                "quality_scores": {},
                "issues_found": [],
                "improvements": [],
                "tokens_used": 0
            }
    
    async def _generate_explanation(
        self, 
        code: str, 
        request: GenerationRequest,
        architecture_plan: Dict[str, Any],
        evaluation: Dict[str, Any]
    ) -> str:
        """Generate detailed explanation of the generated code."""
        
        prompt = f"""Provide a comprehensive explanation of this generated code:

Code: {code[:2000]}...
Request: {request.title}
Architecture: {json.dumps(architecture_plan, indent=2)}
Quality Evaluation: {json.dumps(evaluation.get('quality_scores', {}), indent=2)}

Explain:
1. Overall architecture and design decisions
2. Key features implemented
3. Security measures included
4. Performance optimizations
5. How to run/deploy the code
6. Potential improvements or extensions
7. Best practices demonstrated

Write in a clear, professional manner suitable for a technical audience."""
        
        return await self._make_api_call(prompt, temperature=0.3)
    
    async def _generate_suggestions(
        self, 
        request: GenerationRequest,
        evaluation: Dict[str, Any]
    ) -> List[str]:
        """Generate follow-up suggestions and improvements."""
        
        prompt = f"""Based on this code generation request and evaluation, provide 5-7 specific, actionable suggestions for:

Request: {request.title} ({request.generation_type})
Evaluation: {json.dumps(evaluation, indent=2)}

Suggestions should cover:
- Performance improvements
- Security enhancements
- Feature additions
- Code quality improvements
- Deployment optimizations
- Monitoring and logging
- User experience enhancements

Return as JSON array of strings:
["suggestion 1", "suggestion 2", ...]"""
        
        response = await self._make_api_call(prompt, temperature=0.4)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return [
                "Add comprehensive unit tests",
                "Implement error monitoring with Sentry",
                "Add API rate limiting",
                "Optimize database queries",
                "Add performance monitoring"
            ]
    
    async def _make_api_call(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        temperature: float = 0.1
    ) -> str:
        """Make API call to OpenAI with proper error handling."""
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=temperature,
                top_p=0.95,
                frequency_penalty=0.0,
                presence_penalty=0.0
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise


# Global AI agent instance
ai_agent = AIAgent()