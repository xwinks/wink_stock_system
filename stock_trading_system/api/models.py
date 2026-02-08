"""
数据模型模块

定义交易记录和持仓记录的Pydantic模型。
"""

from pydantic import BaseModel, Field, model_validator
from typing import Optional
from datetime import datetime
from uuid import uuid4
import enum


class MarketType(str, enum.Enum):
    """市场类型枚举"""
    A_STOCK = "a_stock"
    HK_STOCK = "hk_stock"
    US_STOCK = "us_stock"


class TransactionType(str, enum.Enum):
    """交易类型枚举"""
    BUY = "buy"
    SELL = "sell"


class TransactionModel(BaseModel):
    """
    交易记录模型

    表示单笔买入或卖出交易记录。
    """
    id: str = Field(default_factory=lambda: str(uuid4()), description="交易记录ID（UUID）")
    date: datetime = Field(description="交易日期时间")
    symbol: str = Field(min_length=1, description="股票代码")
    market: MarketType = Field(description="市场类型")
    type: TransactionType = Field(description="交易类型（买入/卖出）")
    price: float = Field(gt=0, description="成交价格")
    quantity: int = Field(gt=0, description="成交数量")
    amount: Optional[float] = Field(default=None, description="成交金额（价格×数量）")
    notes: str = Field(default="", description="交易备注")
    created_at: datetime = Field(default_factory=datetime.now, description="记录创建时间")

    @model_validator(mode='after')
    def calculate_amount(self) -> 'TransactionModel':
        """
        自动计算成交金额

        如果未提供amount，则自动计算为 price * quantity
        """
        if self.amount is None:
            self.amount = round(self.price * self.quantity, 2)
        return self

    class Config:
        """Pydantic配置"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "date": "2024-01-15T10:30:00",
                "symbol": "000001",
                "market": "a_stock",
                "type": "buy",
                "price": 10.5,
                "quantity": 1000,
                "amount": 10500.0,
                "notes": "买入平安银行",
                "created_at": "2024-01-15T10:30:00"
            }
        }


class PositionModel(BaseModel):
    """
    持仓记录模型

    表示当前的持仓信息。
    """
    id: str = Field(default_factory=lambda: str(uuid4()), description="持仓记录ID（UUID）")
    symbol: str = Field(min_length=1, description="股票代码")
    market: MarketType = Field(description="市场类型")
    quantity: int = Field(ge=0, description="持仓数量")
    avg_cost: float = Field(ge=0, description="平均成本价")
    current_price: float = Field(ge=0, description="当前价格")
    notes: str = Field(default="", description="持仓备注")
    updated_at: datetime = Field(default_factory=datetime.now, description="记录更新时间")

    class Config:
        """Pydantic配置"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "symbol": "000001",
                "market": "a_stock",
                "quantity": 1000,
                "avg_cost": 10.5,
                "current_price": 11.2,
                "notes": "长期持有",
                "updated_at": "2024-01-15T15:00:00"
            }
        }


class NoteContentModel(BaseModel):
    """
    笔记内容模型（已弃用，仅用于向后兼容）

    用于保存笔记的请求体。
    """
    content: str = Field(description="Markdown格式的笔记内容")

    class Config:
        json_schema_extra = {
            "example": {
                "content": "# 股票分析笔记\n\n## 技术分析\n- MACD金叉\n- 成交量放大\n\n## 基本面分析\n- 业绩稳定增长\n- 行业前景良好"
            }
        }


class NoteEntryModel(BaseModel):
    """
    单条笔记条目模型

    表示一条日期-based的笔记条目，包含标题、内容、标签等信息。
    """
    id: str = Field(default_factory=lambda: str(uuid4()), description="笔记ID（UUID）")
    date: str = Field(description="笔记日期（YYYY-MM-DD格式）")
    title: str = Field(default="", description="笔记标题（可选）")
    content: str = Field(default="", description="Markdown格式的笔记内容")
    tags: list[str] = Field(default_factory=list, description="笔记标签列表")
    created_at: datetime = Field(default_factory=datetime.now, description="笔记创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="笔记更新时间")

    class Config:
        """Pydantic配置"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "date": "2026-01-25",
                "title": "技术分析报告",
                "content": "# 平安银行分析\n\n## 技术指标\n- MACD金叉\n- 成交量放大",
                "tags": ["技术分析", "策略"],
                "created_at": "2026-01-25T10:30:00",
                "updated_at": "2026-01-25T10:30:00"
            }
        }


class CreateNoteModel(BaseModel):
    """
    创建笔记请求模型
    """
    title: str = Field(default="", description="笔记标题（可选）")
    content: str = Field(description="Markdown格式的笔记内容")
    tags: list[str] = Field(default_factory=list, description="笔记标签列表")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "技术分析报告",
                "content": "# 平安银行分析\n\n## 技术指标\n- MACD金叉",
                "tags": ["技术分析", "策略"]
            }
        }


class UpdateNoteModel(BaseModel):
    """
    更新笔记请求模型
    """
    title: str = Field(default="", description="笔记标题（可选）")
    content: str = Field(description="Markdown格式的笔记内容")
    tags: list[str] = Field(default_factory=list, description="笔记标签列表")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "更新后的标题",
                "content": "# 更新后的内容",
                "tags": ["更新", "分析"]
            }
        }
