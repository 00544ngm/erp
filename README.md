# 强恕钢材

钢材行业进销存管理系统

## 技术栈

- 前端: Vue 3 + Element Plus + TypeScript
- 后端: Python FastAPI + SQLAlchemy
- 数据库: PostgreSQL

## 项目结构

```
backend/    - FastAPI 后端
frontend/   - Vue 3 前端
erpnext/    - ERPNext 参考源码
```

## 启动

### 后端
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端
```bash
cd frontend
pnpm dev
```
