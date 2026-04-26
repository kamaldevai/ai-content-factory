# AI Content Automation Factory

<div align="center">

![Next.js](https://img.shields.io/badge/Next.js-14-black?style=for-the-badge&logo=nextdotjs)
![React](https://img.shields.io/badge/React-18-blue?style=for-the-badge&logo=react)
![TypeScript](https://img.shields.io/badge/TypeScript-5-blue?style=for-the-badge&logo=typescript)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-38-brightgreen?style=for-the-badge&logo=tailwindcss)
![Python](https://img.shields.io/badge/Python-3.11-yellow?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-00-blue?style=for-the-badge&logo=fastapi)
![Celery](https://img.shields.io/badge/Celery-6-green?style=for-the-badge)

# 🎬 AI Content Automation Platform

An enterprise-grade SaaS platform for automating AI-generated video content production and multi-platform publishing.

[Features](#-features) • [Architecture](#-architecture) • [Setup](#-setup) • [API](#-api-documentation) • [Development](#-development)

</div>

---

## 🎯 Overview

AI Content Automation Factory is a comprehensive platform that enables:

- ⚡ Automated content creation using AI (scripts, voices, images, videos)
- 🔄 N8n-like visual workflow builder
- 📤 Multi-platform publishing (YouTube, TikTok, Instagram)
- 📊 Real-time monitoring and analytics
- ⏰ Scheduled content generation

## 🚀 Features

### Core Features

| Feature | Description |
|---------|-------------|
| **🔐 Authentication** | Secure JWT-based auth with API key encryption |
| **🔗 API Integrations** | OpenAI, YouTube, Reddit, Instagram, Meta |
| **🧠 Workflow Builder** | Visual node-based workflow editor |
| **🎬 Content Pipeline** | Script → Voice → Image → Video |
| **📤 Multi-Publisher** | YouTube Shorts, TikTok, Instagram Reels |
| **📊 Dashboard** | Real-time stats and monitoring |
| **⏰ Scheduler** | Cron-based automation |
| **🧾 Logging** | Full execution logs and debugging |

### Content Generation

- 🤖 AI Script Generation (GPT-4)
- 🔊 Voice Synthesis (OpenAI TTS)
- 🖼️ Image Generation (DALL-E)
- 🎥 Video Composition (FFmpeg)
- 📝 Subtitle Generation
- 🎵 Background Music Support

### Platform Support

- 📺 YouTube Shorts
- 🎵 TikTok 
- 📸 Instagram Reels
- 📘 Facebook Reels

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Next.js)                       │
│   Dashboard | Workflow Editor | Content Manager | Settings │
└────────────────────────┬──────────────────────────────────┘
                         │ REST API / GraphQL
┌────────────────────────┴──────────────────────────────────┐
│                    BACKEND (FastAPI)                       │
│   Auth | Workflows | Content | Integrations | Publish   │
└────────────────────────┬──────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
   ┌────▼────┐    ┌─────▼─────┐  ┌─────▼──────┐
   │PostgreSQL│    │  Celery    │  │   Redis    │
   │   DB    │    │ (Workers) │  │   Queue    │
   └─────────┘    └───────────┘  └───────────┘
                         │
              ┌──────────┴──────────┐
              │    Video Workers     │
              │  (FFmpeg/Processing)│
              └─────────────────────┘
```

### Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, React, TailwindCSS, TypeScript |
| Backend | FastAPI, Python 3.11, Pydantic |
| Database | PostgreSQL, SQLAlchemy |
| Task Queue | Celery + Redis |
| Video | FFmpeg |
| Auth | JWT, OAuth2 |
| Deploy | Docker, Docker Compose |

---

## 📦 Installation

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 7+
- FFmpeg

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/kamaldevai/ai-content-factory.git
cd ai-content-factory

# 2. Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# 3. Environment variables
cp .env.example .env
# Edit .env with your configuration

# 4. Database migrations
alembic upgrade head

# 5. Start backend
uvicorn app.main:app --reload

# 6. Frontend setup (new terminal)
cd ../frontend
npm install
npm run dev

# 7. Open browser
# http://localhost:3000
```

### Docker Deployment

```bash
# Using Docker Compose
docker-compose up -d

# Services will be available:
# - Frontend: http://localhost:3000
# - Backend: http://localhost:8000
# - API Docs: http://localhost:8000/docs
# - PostgreSQL: localhost:5432
# - Redis: localhost:6379
```

---

## 📋 API Documentation

### Authentication

```
POST /api/auth/register     - Register new user
POST /api/auth/login      - Login and get token
GET  /api/auth/me        - Get current user
```

### Workflows

```
GET    /api/workflows            - List workflows
POST   /api/workflows            - Create workflow
GET    /api/workflows/{id}      - Get workflow
PUT    /api/workflows/{id}      - Update workflow
DELETE /api/workflows/{id}      - Delete workflow
POST   /api/workflows/{id}/run  - Execute workflow
```

### Content

```
GET    /api/content             - List all content
POST   /api/content            - Create content
GET    /api/content/{id}       - Get content
DELETE /api/content/{id}       - Delete content
GET    /api/content/{id}/download - Download video file
```

### Integrations

```
GET    /api/integrations        - List API keys
POST   /api/integrations       - Add API key
PUT    /api/integrations/{id}  - Update API key
DELETE /api/integrations/{id}  - Delete API key
POST   /api/integrations/{id}/validate - Validate key
```

### Publishing

```
POST   /api/publish/youtube   - Publish to YouTube
POST   /api/publish/tiktok    - Publish to TikTok
POST   /api/publish/instagram - Publish to Instagram
```

---

## 🔧 Configuration

### Environment Variables

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/aicontentfactory

# Redis
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# JWT
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256

# OpenAI
OPENAI_API_KEY=sk-...

# YouTube
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...

# Reddit
REDDIT_CLIENT_ID=...
REDDIT_CLIENT_SECRET=...

# FFmpeg
FFMPEG_PATH=ffmpeg
FFPROBE_PATH=ffprobe
```

---

## 🧠 Workflow Nodes

### Available Nodes

| Node | Description | Output |
|------|-------------|--------|
| `script_generator` | Generate AI script | Script text |
| `tts` | Text-to-Speech | Audio file |
| `image_generator` | Generate AI image | Image file |
| `video_builder` | Build video from assets | Video file |
| `subtitle_adder` | Add subtitles | Video file |
| `youtube_publisher` | Upload to YouTube | Video ID |
| `tiktok_publisher` | Upload to TikTok | Video ID |
| `instagram_publisher` | Upload to Instagram | Reel ID |

### Example Workflow

```json
{
  "nodes": [
    {
      "id": "1",
      "type": "script_generator",
      "label": "Generate Script",
      "config": {
        "prompt": "Write a 30-second script about {topic}",
        "topic": "artificial intelligence"
      }
    },
    {
      "id": "2", 
      "type": "tts",
      "label": "Convert to Speech",
      "config": {
        "voice": "alloy"
      }
    },
    {
      "id": "3",
      "type": "video_builder",
      "label": "Create Video",
      "config": {
        "format": "9:16"
      }
    }
  ],
  "edges": [
    {"source": "1", "target": "2"},
    {"source": "2", "target": "3"}
  ]
}
```

---

## 📊 Dashboard Features

- ✅ Real-time execution status
- ✅ Video preview
- ✅ Storage usage
- ✅ API health monitoring
- ✅ Error logs and debugging
- ✅ Execution history

---

## 🔄 Workflow Triggers

| Trigger | Description |
|---------|-------------|
| `manual` | Run on demand |
| `scheduled` | Cron-based scheduling |
| `event` | Event-based trigger |

### Cron Examples

```
*/5 * * * *    # Every 5 minutes
0 9 * * *      # Daily at 9 AM
0 */6 * * *    # Every 6 hours
0 0 * * 0      # Weekly on Sunday
```

---

## 🐛 Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| FFmpeg not found | Install FFmpeg and add to PATH |
| Database connection failed | Check DATABASE_URL |
| Redis connection failed | Ensure Redis is running |
| API key validation failed | Re-add API key in settings |

### Logs

```bash
# View logs
tail -f logs/app.log

# Use the dashboard
# http://localhost:3000/dashboard/logs
```

---

## 📁 Project Structure

```
ai-content-factory/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Config, security
│   │   ├── models/       # Database models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   └── workers/      # Celery tasks
│   ├── requirements.txt
│   └── main.py
├── frontend/
│   ├── app/
│   │   ├── dashboard/    # Dashboard pages
│   │   ├── workflows/    # Workflow editor
│   │   ├── content/      # Content management
│   │   └── settings/     # Settings pages
│   ├── components/        # Reusable components
│   ├── lib/             # Utilities
│   └── types/            # TypeScript types
├── docker/
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
├── scripts/
│   └── setup.sh
├── .env.example
└── README.md
```

---

## 📜 License

MIT License - See [LICENSE](LICENSE)

---

## 👨‍💻 Development

### Running Tests

```bash
# Backend tests
pytest backend/tests/

# Specific test
pytest backend/tests/test_workflows.py -v
```

### Code Quality

```bash
# Format code
black backend/
isort backend/

# Type checking
mypy backend/

# Lint
pylint backend/
```

---

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/)
- [Next.js](https://nextjs.org/)
- [Celery](https://docs.celeryproject.org/)
- [FFmpeg](https://ffmpeg.org/)

---

<div align="center">

**⭐ Star this repository if you find it useful!**

</div>