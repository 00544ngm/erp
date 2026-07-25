# 强恕实业 ERP 系统

钢铁行业进销存管理系统，基于 Vue 3 + FastAPI + PostgreSQL。

## 技术栈

| 层 | 技术 |
|---|------|
| 前端 | Vue 3 (Composition API) + TypeScript + Element Plus + Pinia + Vue Router |
| 后端 | Python FastAPI + SQLAlchemy + Alembic + Pydantic v2 |
| 数据库 | PostgreSQL 15 |
| 工具 | Docker Compose、Excel 导入/导出 |

## 快速启动

### Docker Compose（推荐）

```bash
docker compose up -d
```

- 前端：http://localhost:8080
- 后端 API：http://localhost:8000
- 默认账号：`admin` / `admin123`

### 本地开发

**后端**

```bash
cd backend
pip install -r requirements.txt
# 确保 PostgreSQL 已运行，创建 steel_erp 数据库
uvicorn app.main:app --reload
```

**前端**

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器默认代理 `/api` 到 `http://localhost:8000`。

## 功能模块

| 模块 | 功能 |
|------|------|
| **采购管理** | 采购单 CRUD、Excel 导入、确认/入库、状态流转 |
| **销售管理** | 销售单 CRUD、Excel 导入、确认/发货、库存校验 |
| **财务管理** | 应收/应付账款、收款/付款、财务总览看板 |
| **库存管理** | 物料档案、仓库管理、库存事务查询 |
| **系统设置** | 客户/供应商管理、数据字典、用户/角色/权限管理 |
| **审计日志** | 操作记录追溯（创建/编辑/删除/确认/入库/发货/收款/付款） |

## 目录结构

```
erp/
├── frontend/
│   └── src/
│       ├── views/           # 页面组件
│       │   ├── purchase/    # 采购管理
│       │   ├── sale/        # 销售管理
│       │   ├── finance/     # 财务管理
│       │   ├── inventory/   # 库存管理
│       │   ├── system/      # 系统设置
│       │   └── dashboard/   # 首页
│       ├── stores/          # Pinia 状态管理
│       ├── router/          # 路由配置
│       ├── api/             # API 封装
│       ├── types/           # TypeScript 类型定义
│       └── utils/           # 工具函数
├── backend/
│   └── app/
│       ├── api/             # API 路由
│       ├── models/          # SQLAlchemy 模型
│       ├── schemas/         # Pydantic 校验 schema
│       ├── services/        # 业务服务
│       └── auth.py          # JWT 认证
└── docker-compose.yml       # 容器编排
```

## 状态流转

**采购单：** `草稿 → 已确认 → 已入库`（入库时自动生成应付款和入库记录），草稿可取消。

**销售单：** `草稿 → 已确认 → 已发货`（发货前校验库存，自动生成应收款和出库记录），草稿可取消。

## 环境变量

后端支持 `.env` 文件配置：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DB_HOST` | 127.0.0.1 | 数据库地址 |
| `DB_PORT` | 5432 | 数据库端口 |
| `DB_USER` | postgres | 数据库用户 |
| `DB_PASSWORD` | postgres | 数据库密码 |
| `DB_NAME` | steel_erp | 数据库名 |
| `SECRET_KEY` | （必填） | JWT 签名密钥 |
| `CORS_ORIGINS` | http://localhost:5173 | 允许的跨域来源 |
