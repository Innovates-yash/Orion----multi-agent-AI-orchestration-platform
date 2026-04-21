# 🔐 Environment Variables - Complete Guide

Quick reference for all AgentFlow environment variables.

## 🚨 Priority Levels

- 🔴 **CRITICAL** - Must have or app won't work
- 🟡 **IMPORTANT** - Needed for core features
- 🟢 **OPTIONAL** - Nice to have, enhances functionality
- ⚪ **DEFAULT** - Can use default values

---

## 🔴 CRITICAL Variables (Must Configure)

### 1. SECRET_KEY
```env
SECRET_KEY=your-secret-key-min-32-chars-change-this-in-production
```
- **Purpose**: Signs JWT tokens for authentication
- **How to generate**: `openssl rand -hex 32`
- **Requirements**: Minimum 32 characters
- **Security**: NEVER commit to git, change in production
- **Impact if missing**: Authentication will fail

### 2. OPENAI_API_KEY
```env
OPENAI_API_KEY=sk-proj-abc123...
```
- **Purpose**: Access OpenAI GPT models
- **How to get**: https://platform.openai.com/api-keys
- **Cost**: Pay-per-use (check pricing)
- **Impact if missing**: All agents will fail

### 3. DATABASE_URL
```env
# Local development:
DATABASE_URL=postgresql+asyncpg://agentflow:password@localhost:5432/agentflow

# Docker Compose:
DATABASE_URL=postgresql+asyncpg://agentflow:password@postgres:5432/agentflow
```
- **Purpose**: PostgreSQL connection for data storage
- **Format**: `postgresql+asyncpg://user:pass@host:port/database`
- **Impact if missing**: App won't start

### 4. REDIS_URL
```env
# Local development:
REDIS_URL=redis://localhost:6379/0

# Docker Compose:
REDIS_URL=redis://redis:6379/0
```
- **Purpose**: Redis for caching and short-term memory
- **Format**: `redis://host:port/database`
- **Impact if missing**: Memory features won't work

---

## 🟡 IMPORTANT Variables (Highly Recommended)

### 5. TAVILY_API_KEY
```env
TAVILY_API_KEY=tvly-abc123...
```
- **Purpose**: Web search for ResearchAgent
- **How to get**: https://tavily.com/
- **Free tier**: 1,000 searches/month
- **Impact if missing**: ResearchAgent severely limited

### 6. KAFKA_BOOTSTRAP_SERVERS
```env
# Local development:
KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# Docker Compose:
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
```
- **Purpose**: Event streaming for real-time updates
- **Impact if missing**: No WebSocket updates

### 7. ALLOWED_ORIGINS
```env
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```
- **Purpose**: CORS configuration for frontend
- **Format**: Comma-separated list of URLs
- **Impact if missing**: Frontend can't connect to API

---

## 🟢 OPTIONAL Variables (Enhances Features)

### 8. E2B_API_KEY
```env
E2B_API_KEY=e2b_abc123...
```
- **Purpose**: Secure code execution sandbox
- **How to get**: https://e2b.dev/
- **Impact if missing**: Code runs locally (less secure)

### 9. LANGCHAIN_TRACING_V2
```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__abc123...
LANGCHAIN_PROJECT=agentflow
```
- **Purpose**: Debug and trace LLM calls
- **How to get**: https://smith.langchain.com/
- **Impact if missing**: No trace visibility

### 10. ANTHROPIC_API_KEY
```env
ANTHROPIC_API_KEY=sk-ant-abc123...
```
- **Purpose**: Use Claude models instead of GPT
- **How to get**: https://console.anthropic.com/
- **Impact if missing**: Can only use OpenAI models

### 11. OTEL_ENABLED
```env
OTEL_ENABLED=true
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```
- **Purpose**: Distributed tracing with OpenTelemetry
- **Impact if missing**: No distributed traces

---

## ⚪ DEFAULT Variables (Usually Don't Need to Change)

### Application Settings
```env
APP_NAME=AgentFlow
APP_ENV=development
ALGORITHM=HS256
DEBUG=true
LOG_LEVEL=INFO
```

### Token Expiration
```env
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
```

### LLM Configuration
```env
DEFAULT_LLM_MODEL=gpt-4o
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_TEMPERATURE=0.7
```

### Kafka Topics
```env
KAFKA_TOPIC_AGENT_EVENTS=agent.events
KAFKA_TOPIC_AGENT_RUNS=agent.runs
```

### MinIO (Optional File Storage)
```env
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=agentflow
```

### Frontend URLs
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

## 📋 Quick Setup Checklist

### Minimum Setup (Basic Functionality)
```bash
✅ 1. Copy .env.example to .env
✅ 2. Generate SECRET_KEY: openssl rand -hex 32
✅ 3. Add OPENAI_API_KEY
✅ 4. Keep default DATABASE_URL (for Docker)
✅ 5. Keep default REDIS_URL (for Docker)
✅ 6. Start: docker compose up -d
```

### Recommended Setup (Full Features)
```bash
✅ 1-5. Complete Minimum Setup above
✅ 6. Add TAVILY_API_KEY (for web search)
✅ 7. Add E2B_API_KEY (for secure code execution)
✅ 8. Keep default KAFKA_BOOTSTRAP_SERVERS
✅ 9. Verify ALLOWED_ORIGINS includes frontend URL
```

### Advanced Setup (Production + Debugging)
```bash
✅ 1-9. Complete Recommended Setup above
✅ 10. Enable LANGCHAIN_TRACING_V2=true
✅ 11. Add LANGCHAIN_API_KEY
✅ 12. (Optional) Add ANTHROPIC_API_KEY
✅ 13. Set OTEL_ENABLED=true
✅ 14. Change APP_ENV=production
✅ 15. Set DEBUG=false
```

---

## 🎯 Configuration by Use Case

### Local Development
```env
SECRET_KEY=<generated-key>
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql+asyncpg://agentflow:password@localhost:5432/agentflow
REDIS_URL=redis://localhost:6379/0
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
ALLOWED_ORIGINS=http://localhost:3000
DEBUG=true
```

### Docker Compose
```env
SECRET_KEY=<generated-key>
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql+asyncpg://agentflow:password@postgres:5432/agentflow
REDIS_URL=redis://redis:6379/0
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
ALLOWED_ORIGINS=http://localhost:3000
DEBUG=true
```

### Production
```env
SECRET_KEY=<strong-generated-key>
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db.example.com:5432/agentflow
REDIS_URL=redis://prod-redis.example.com:6379/0
KAFKA_BOOTSTRAP_SERVERS=prod-kafka.example.com:9092
ALLOWED_ORIGINS=https://app.yourdomain.com
APP_ENV=production
DEBUG=false
LOG_LEVEL=WARNING
```

---

## 🔍 How to Get API Keys

### OpenAI (Required)
1. Go to https://platform.openai.com/api-keys
2. Sign up or log in
3. Click "Create new secret key"
4. Copy the key (starts with `sk-proj-` or `sk-`)
5. Add to `.env`: `OPENAI_API_KEY=sk-...`

**Cost**: Pay-per-use
- GPT-4o: $5/1M input tokens, $15/1M output tokens
- GPT-4o-mini: $0.15/1M input tokens, $0.60/1M output tokens

### Tavily (Recommended)
1. Go to https://tavily.com/
2. Sign up for free account
3. Get API key from dashboard
4. Add to `.env`: `TAVILY_API_KEY=tvly-...`

**Cost**: Free tier includes 1,000 searches/month

### E2B (Optional)
1. Go to https://e2b.dev/
2. Sign up for account
3. Get API key from dashboard
4. Add to `.env`: `E2B_API_KEY=e2b_...`

**Cost**: Free tier available

### LangSmith (Optional)
1. Go to https://smith.langchain.com/
2. Sign up for account
3. Create API key in settings
4. Add to `.env`: `LANGCHAIN_API_KEY=ls__...`

**Cost**: Free tier available

### Anthropic (Optional)
1. Go to https://console.anthropic.com/
2. Sign up for account
3. Create API key
4. Add to `.env`: `ANTHROPIC_API_KEY=sk-ant-...`

**Cost**: Pay-per-use
- Claude 3.5 Sonnet: $3/1M input tokens, $15/1M output tokens

---

## ⚠️ Common Mistakes

### 1. SECRET_KEY Too Short
```env
❌ SECRET_KEY=abc123
✅ SECRET_KEY=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6
```

### 2. Wrong Database Host
```env
❌ DATABASE_URL=postgresql+asyncpg://agentflow:password@localhost:5432/agentflow  # In Docker
✅ DATABASE_URL=postgresql+asyncpg://agentflow:password@postgres:5432/agentflow   # In Docker
```

### 3. Missing Protocol
```env
❌ OPENAI_API_KEY=abc123...  # Missing sk- prefix
✅ OPENAI_API_KEY=sk-proj-abc123...
```

### 4. Spaces in Values
```env
❌ SECRET_KEY= abc123 def456  # Has spaces
✅ SECRET_KEY=abc123def456
```

### 5. Wrong CORS Origin
```env
❌ ALLOWED_ORIGINS=localhost:3000  # Missing protocol
✅ ALLOWED_ORIGINS=http://localhost:3000
```

---

## 🧪 Testing Your Configuration

### Test 1: Check Environment Variables Loaded
```bash
docker compose exec api env | grep OPENAI_API_KEY
```

### Test 2: Test Database Connection
```bash
docker compose exec api poetry run python -c "from app.db.session import engine; print('DB OK')"
```

### Test 3: Test Redis Connection
```bash
docker compose exec api poetry run python -c "from app.db.redis import RedisClient; import asyncio; asyncio.run(RedisClient.connect()); print('Redis OK')"
```

### Test 4: Test OpenAI API
```bash
curl http://localhost:8000/health
```

### Test 5: Test Frontend Connection
```bash
curl http://localhost:3000
```

---

## 📞 Troubleshooting

### "SECRET_KEY too short"
- Generate new key: `openssl rand -hex 32`
- Must be at least 32 characters

### "OpenAI API key invalid"
- Check for typos
- Verify key starts with `sk-`
- Check you have credits: https://platform.openai.com/usage

### "Database connection failed"
- Verify DATABASE_URL matches your setup
- For Docker: use `postgres` as host
- For local: use `localhost` as host

### "Redis connection failed"
- Verify REDIS_URL matches your setup
- For Docker: use `redis` as host
- For local: use `localhost` as host

### "CORS error in browser"
- Add frontend URL to ALLOWED_ORIGINS
- Include protocol: `http://localhost:3000`
- Restart API after changing

---

## 🎓 Best Practices

1. **Never commit .env to git**
   - Add to `.gitignore`
   - Use `.env.example` for templates

2. **Use different keys per environment**
   - Development: `.env.development`
   - Staging: `.env.staging`
   - Production: `.env.production`

3. **Rotate secrets regularly**
   - Change SECRET_KEY periodically
   - Rotate API keys every 90 days

4. **Use environment-specific values**
   - Different databases per environment
   - Different API keys per environment

5. **Document custom variables**
   - Add comments in `.env`
   - Update `.env.example`

---

**Need more help?** Check `SETUP_GUIDE.md` for detailed setup instructions!
