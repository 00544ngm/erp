from fastapi import APIRouter

from app.api import purchase, sale, finance, inventory, common, system, audit, freight

router = APIRouter()
router.include_router(common.router, prefix="/api/common", tags=["基础数据"])
router.include_router(system.router, prefix="/api/system", tags=["系统管理"])
router.include_router(purchase.router, prefix="/api/purchase", tags=["采购管理"])
router.include_router(sale.router, prefix="/api/sale", tags=["销售管理"])
router.include_router(finance.router, prefix="/api/finance", tags=["财务管理"])
router.include_router(inventory.router, prefix="/api/inventory", tags=["库存管理"])
router.include_router(audit.router, prefix="/api/audit", tags=["审计日志"])
router.include_router(freight.router, prefix="/api/freight", tags=["费用结算"])
