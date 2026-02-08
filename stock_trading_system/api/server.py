"""
FastAPI Server - Stock Trading System API

股票交易系统FastAPI服务器
提供RESTful API接口，支持数据获取、回测、策略管理等功能
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import uvicorn


app = FastAPI(
    title="Stock Trading System API",
    description="股票交易系统API - 提供数据获取、策略回测、性能分析等功能",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS配置 - 允许跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 获取当前文件所在目录（api目录）
BASE_DIR = Path(__file__).resolve().parent

# 挂载静态文件目录
static_dir = BASE_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def root():
    """主页 - 导航页面"""
    template_path = BASE_DIR / "templates" / "index.html"
    if template_path.exists():
        return FileResponse(str(template_path))
    return {"error": "Index template not found"}


@app.get("/api/info")
async def api_info():
    """API信息端点"""
    return {
        "message": "Stock Trading System API",
        "version": "1.0.0",
        "docs": "/docs",
        "dashboard": "/dashboard",
        "notes_manager": "/notes-manager",
        "status": "running"
    }


@app.get("/dashboard")
async def dashboard():
    """Dashboard页面"""
    template_path = BASE_DIR / "templates" / "dashboard.html"
    if template_path.exists():
        return FileResponse(str(template_path))
    return {"error": "Dashboard template not found"}


@app.get("/stock-viewer")
async def stock_viewer():
    """股价查看器页面"""
    template_path = BASE_DIR / "templates" / "stock_viewer.html"
    if template_path.exists():
        return FileResponse(str(template_path))
    return {"error": "Stock viewer template not found"}


@app.get("/backtest")
async def backtest_viewer():
    """策略回测页面"""
    template_path = BASE_DIR / "templates" / "backtest_viewer.html"
    if template_path.exists():
        return FileResponse(str(template_path))
    return {"error": "Backtest viewer template not found"}


@app.get("/notes-manager")
async def notes_manager():
    """笔记管理页面"""
    template_path = BASE_DIR / "templates" / "notes_manager.html"
    if template_path.exists():
        return FileResponse(str(template_path))
    return {"error": "Notes manager template not found"}


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "ok",
        "service": "stock-trading-system-api",
        "version": "1.0.0"
    }


# 注册路由模块
from stock_trading_system.api import data_api, backtest_api, notes_api, trading_api

app.include_router(data_api.router, prefix="/api/data", tags=["data"])
app.include_router(backtest_api.router, tags=["backtest"])
app.include_router(notes_api.router, prefix="/api/notes", tags=["notes"])
app.include_router(trading_api.router, prefix="/api/trading", tags=["trading"])


def main():
    """启动服务器"""
    uvicorn.run(
        "stock_trading_system.api.server:app",
        host="127.0.0.1",
        port=8000,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )


if __name__ == "__main__":
    main()
