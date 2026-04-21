# 🚀 AgentFlow Setup Guide

Complete guide to set up and configure AgentFlow from scratch.

## Prerequisites

Before you begin, ensure you have:

- ✅ **Docker** (version 20.10+) and **Docker Compose** (version 2.0+)
- ✅ **Git** for cloning the repository
- ✅ **OpenAI API Key** (required) - [Get one here](https://platform.openai.com/api-keys)
- ⚠️ **Tavily API Key** (optional but recommended) - [Get one here](https://tavily.com/)
- ⚠️ **E2B API Key** (optional) - [Get one here](https://e2b.dev/)
- ⚠️ **LangSmith API Key** (optional for debugging) - [Get one here](https://smith.langchain.com/)

## Step-by-Step Setup

### Step 1: Clone the Repository

```bash
git clone <your-repository-url>
cd agentflow
```

### Step 2: Create Environment File

```bash
# Copy the example environment file
cp .env.example .env
```

### Step 3: Generate Secret Key

Generate a secure secret key for JWT tokens:

```bash
# On Linux/Mac:
openssl rand -hex 32

# On Windows (PowerShell):
[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 }))
```

Copy the output and use it in the next step.

### Step 4: Configure Environment Variables

Open `.env` in your text editor and update the following:

#### 🔴 REQUIRED - Must Change

```env
# 1. SECRET_KEY - Use the key you generated in Step 3
SECRET_KEY=paste-your-generated-key-here

# 2. OPENAI_API_KEY - Get from https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-proj-your-actual-openai-key-here
```

#### 🟡 RECOMMENDED - Should Add

```env
# 3. TAVILY_API_KEY - For web search (ResearchAgent needs this)
# Get from: https://tavily.com/
TAVILY_API_KEY=tvly-your-actual-tavily-key-here
```

#### 🟢 OPTIONAL - Nice to Have

```env
# 4. E2B_API_KEY - For secure code execution
# Get from: https://e2b.dev/
E2B_API_KEY=e2b_your-actual-e2b-key-here

# 5. LANGSMITH - For debugging LLM calls
# Get from: https://smith.langchain.com/
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__your-actual-langsmith-key-here
LANGCHAIN_PROJECT=agentflow

# 6. ANTHROPIC - If you want to use Claude models
# Get from: https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-your-actual-anthropic-key-here
```

#### 🔵 DOCKER CONFIGURATION

If using Docker Compose (recommended), uncomment these lines in `.env`:

```env
# Comment out localhost URLs:
# DATABASE_URL=postgresql+asyncpg://agentflow:password@localhost:5432/agentflow
# SYNC_DATABASE_URL=postgresql://agentflow:password@localhost:5432/agentflow
# REDIS_URL=redis://localhost:6379/0
# KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# Uncomment Docker URLs:
DATABASE_URL=postgresql+asyncpg://agentflow:password@postgres:5432/agentflow
SYNC_DATABASE_URL=postgresql://agentflow:password@postgres:5432/agentflow
REDIS_URL=redis://redis:6379/0
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
```

### Step 5: Start the Services

```bash
# Start all services in detached mode
docker compose up -d

# View logs (optional)
docker compose logs -f
```

This will start:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Kafka + Zookeeper (ports 9092, 2181)
- Backend API (port 8000)
- Frontend Dashboard (port 3000)
- Prometheus (port 9090)
- Grafana (port 3001)

### Step 6: Run Database Migrations

```bash
# Run migrations to create database tables
docker compose exec api poetry run alembic upgrade head
```

You should see output like:
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001_initial_tables
INFO  [alembic.runtime.migration] Running upgrade 001 -> 002_agent_runs_tasks
INFO  [alembic.runtime.migration] Running upgrade 002 -> 003_memory_entries
INFO  [alembic.runtime.migration] Running upgrade 003 -> 004_audit_log
```

### Step 7: Verify Installation

Check that all services are running:

```bash
docker compose ps
```

You should see all services with status "Up".

### Step 8: Access the Application

Open your browser and navigate to:

- **Frontend Dashboard**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **Grafana Dashboards**: http://localhost:3001 (login: admin/admin)
- **Prometheus Metrics**: http://localhost:9090

### Step 9: Create Your First Account

1. Go to http://localhost:3000
2. Click "Sign up"
3. Fill in your details:
   - Full Name: Your Name
   - Email: your@email.com
   - Password: (min 8 characters)
4. Click "Create account"
5. You'll be redirected to login
6. Log in with your credentials

### Step 10: Create Your First Run

1. After logging in, click "New Run"
2. Enter a goal, for example:
   ```
   Research the latest trends in artificial intelligence and create a summary report
   ```
3. Click "Create Run"
4. Watch the agents work in real-time!

## 🎯 Configuration Details

### Required Environment Variables

| Variable | Description | How to Get | Example |
|----------|-------------|------------|---------|
| `SECRET_KEY` | JWT signing key | `openssl rand -hex 32` | `a1b2c3d4e5f6...` |
| `OPENAI_API_KEY` | OpenAI API access | [platform.openai.com](https://platform.openai.com/api-keys) | `sk-proj-abc123...` |

### Optional but Recommended

| Variable | Description | How to Get | Impact if Missing |
|----------|-------------|------------|-------------------|
| `TAVILY_API_KEY` | Web search | [tavily.com](https://tavily.com/) | ResearchAgent limited |
| `E2B_API_KEY` | Code sandbox | [e2b.dev](https://e2b.dev/) | Less secure code execution |
| `LANGCHAIN_TRACING_V2` | LLM debugging | [smith.langchain.com](https://smith.langchain.com/) | No trace visibility |

### Optional Enhancements

| Variable | Description | How to Get |
|----------|-------------|------------|
| `ANTHROPIC_API_KEY` | Claude models | [console.anthropic.com](https://console.anthropic.com/) |
| `OTEL_ENABLED` | Distributed tracing | Set to `true` |

## 🔧 Troubleshooting

### Issue: Services won't start

**Solution:**
```bash
# Check Docker is running
docker --version
docker compose --version

# Check for port conflicts
netstat -an | grep -E "3000|8000|5432|6379|9092"

# Stop and remove all containers
docker compose down -v

# Start fresh
docker compose up -d
```

### Issue: Database connection error

**Solution:**
```bash
# Check PostgreSQL is running
docker compose ps postgres

# Check logs
docker compose logs postgres

# Verify connection string in .env matches docker-compose.yml
```

### Issue: "SECRET_KEY too short" error

**Solution:**
```bash
# Generate a new key (must be at least 32 characters)
openssl rand -hex 32

# Update .env with the new key
```

### Issue: OpenAI API errors

**Solution:**
1. Verify your API key is correct in `.env`
2. Check you have credits: https://platform.openai.com/usage
3. Verify the key has proper permissions
4. Check for typos (no spaces, complete key)

### Issue: Frontend can't connect to API

**Solution:**
```bash
# Check API is running
curl http://localhost:8000/health

# Verify CORS settings in .env
ALLOWED_ORIGINS=http://localhost:3000

# Check frontend environment variables
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

### Issue: Migrations fail

**Solution:**
```bash
# Reset database
docker compose down -v
docker compose up -d postgres redis

# Wait for PostgreSQL to be ready
sleep 10

# Run migrations again
docker compose exec api poetry run alembic upgrade head
```

### Issue: WebSocket not connecting

**Solution:**
1. Check backend logs: `docker compose logs api`
2. Verify WebSocket URL in frontend: `ws://localhost:8000`
3. Check browser console for errors
4. Ensure authentication token is valid

## 📊 Verify Everything Works

### 1. Check Health Endpoint

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected"
}
```

### 2. Check API Documentation

Open http://localhost:8000/docs - you should see the Swagger UI.

### 3. Check Frontend

Open http://localhost:3000 - you should see the login page.

### 4. Check Grafana

Open http://localhost:3001 - login with admin/admin.

### 5. Create a Test Run

```bash
# Get access token (replace with your credentials)
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=your@email.com&password=yourpassword" \
  | jq -r '.access_token')

# Create a run
curl -X POST http://localhost:8000/api/v1/runs \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"goal": "Research AI trends"}'
```

## 🎓 Next Steps

### Learn the Platform

1. **Read the Documentation**
   - `README.md` - Project overview
   - `PROJECT_COMPLETE.md` - Full feature list
   - `PHASE1-7_*.md` - Detailed phase documentation

2. **Explore the API**
   - Visit http://localhost:8000/docs
   - Try different endpoints
   - Check response schemas

3. **Monitor Your Runs**
   - View Grafana dashboards
   - Check Prometheus metrics
   - Review audit logs

### Customize Your Setup

1. **Change Models**
   ```env
   DEFAULT_LLM_MODEL=gpt-4o-mini  # Cheaper option
   DEFAULT_LLM_MODEL=gpt-4        # More powerful
   ```

2. **Adjust Token Expiration**
   ```env
   ACCESS_TOKEN_EXPIRE_MINUTES=60  # 1 hour
   REFRESH_TOKEN_EXPIRE_DAYS=30    # 30 days
   ```

3. **Enable Debug Mode**
   ```env
   DEBUG=true
   LOG_LEVEL=DEBUG
   ```

### Production Deployment

For production deployment:

1. **Security**
   - Generate a strong SECRET_KEY
   - Use environment-specific secrets
   - Enable HTTPS
   - Set up firewall rules

2. **Database**
   - Use managed PostgreSQL (AWS RDS, etc.)
   - Enable backups
   - Set up replication

3. **Scaling**
   - Use Kubernetes for orchestration
   - Set up load balancing
   - Configure auto-scaling

4. **Monitoring**
   - Set up alerts in Grafana
   - Configure log aggregation
   - Enable error tracking

## 📞 Getting Help

### Common Resources

- **API Documentation**: http://localhost:8000/docs
- **GitHub Issues**: Report bugs and request features
- **Phase Documentation**: Check `PHASE*_*.md` files

### Debug Checklist

When something goes wrong:

1. ✅ Check Docker containers are running: `docker compose ps`
2. ✅ Check logs: `docker compose logs [service-name]`
3. ✅ Verify environment variables in `.env`
4. ✅ Check API health: `curl http://localhost:8000/health`
5. ✅ Verify database migrations: `docker compose exec api poetry run alembic current`
6. ✅ Check API keys are valid
7. ✅ Review browser console for frontend errors

## 🎉 Success!

If you've completed all steps, you now have:

- ✅ AgentFlow running locally
- ✅ Database with migrations applied
- ✅ Frontend dashboard accessible
- ✅ API documentation available
- ✅ Monitoring dashboards configured
- ✅ Your first user account created

**You're ready to build amazing AI-powered workflows!** 🚀

---

**Need help?** Check the troubleshooting section or review the phase-specific documentation.
