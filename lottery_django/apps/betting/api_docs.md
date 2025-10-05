# 投注API接口文档

## 概述

投注API提供了完整的投注功能，包括投注下单、查询、历史记录、取消、统计等功能。所有API都遵循RESTful设计原则，使用JSON格式进行数据交换。

## 认证

大部分API需要用户认证，请在请求头中包含JWT Token：

```
Authorization: Bearer <your_jwt_token>
```

## 通用响应格式

所有API都使用统一的响应格式：

```json
{
    "code": 200,
    "msg": "操作成功",
    "data": {
        // 具体数据
    }
}
```

### 状态码说明

- `200`: 操作成功
- `201`: 创建成功
- `400`: 请求参数错误
- `401`: 未认证
- `403`: 无权限
- `404`: 资源不存在
- `500`: 服务器内部错误

## API接口列表

### 1. 投注下单

**接口地址**: `POST /api/betting/create/`

**功能描述**: 创建新的投注

**请求参数**:
```json
{
    "bet_type_id": "bet_type_uuid",
    "bet_amount": 100.00,
    "selections": [
        {
            "match_id": "match_001",
            "sport_type": "football",
            "market_id": "market_001",
            "bookmaker_id": "bookmaker_001",
            "selection_type": "match_winner",
            "selection_value": "home_win",
            "odds": 2.50
        }
    ]
}
```

**响应示例**:
```json
{
    "code": 201,
    "msg": "投注创建成功",
    "data": {
        "bet_id": "bet_uuid",
        "user": 1,
        "bet_type": "bet_type_uuid",
        "bet_amount": "100.00",
        "odds": "2.50",
        "potential_win": "250.00",
        "commission": "0.00",
        "net_profit": "150.00",
        "status": "pending",
        "create_time": "2025-01-17T10:00:00Z"
    }
}
```

### 2. 获取投注详情

**接口地址**: `GET /api/betting/detail/{bet_id}/`

**功能描述**: 获取指定投注的详细信息

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注详情成功",
    "data": {
        "bet_id": "bet_uuid",
        "user": 1,
        "bet_type": "bet_type_uuid",
        "bet_amount": "100.00",
        "odds": "2.50",
        "potential_win": "250.00",
        "commission": "0.00",
        "net_profit": "150.00",
        "status": "pending",
        "selections": [
            {
                "selection_id": "selection_uuid",
                "match_id": "match_001",
                "sport_type": "football",
                "market_id": "market_001",
                "bookmaker_id": "bookmaker_001",
                "selection_type": "match_winner",
                "selection_value": "home_win",
                "odds": "2.50",
                "status": "pending"
            }
        ],
        "create_time": "2025-01-17T10:00:00Z"
    }
}
```

### 3. 获取用户投注列表

**接口地址**: `GET /api/betting/list/`

**功能描述**: 获取当前用户的投注列表

**查询参数**:
- `status`: 投注状态 (可选)
- `bet_type_id`: 投注类型ID (可选)
- `start_date`: 开始时间 (可选)
- `end_date`: 结束时间 (可选)
- `page`: 页码 (默认1)
- `page_size`: 每页数量 (默认20)

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注列表成功",
    "data": {
        "bets": [
            {
                "bet_id": "bet_uuid",
                "bet_amount": "100.00",
                "odds": "2.50",
                "status": "pending",
                "create_time": "2025-01-17T10:00:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total_pages": 5,
            "total_count": 100,
            "has_next": true,
            "has_previous": false
        }
    }
}
```

### 4. 获取投注历史

**接口地址**: `GET /api/betting/history/`

**功能描述**: 获取用户的投注历史记录

**查询参数**:
- `start_date`: 开始时间 (可选)
- `end_date`: 结束时间 (可选)
- `page`: 页码 (默认1)
- `page_size`: 每页数量 (默认20)

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注历史成功",
    "data": {
        "history": [
            {
                "history_id": "history_uuid",
                "bet": "bet_uuid",
                "action": "create",
                "old_status": "",
                "new_status": "pending",
                "amount": "100.00",
                "balance": "900.00",
                "remark": "投注下单",
                "create_time": "2025-01-17T10:00:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total_pages": 3,
            "total_count": 50,
            "has_next": true,
            "has_previous": false
        }
    }
}
```

### 5. 取消投注

**接口地址**: `POST /api/betting/cancel/`

**功能描述**: 取消指定的投注

**请求参数**:
```json
{
    "bet_id": "bet_uuid",
    "reason": "用户取消投注"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "投注取消成功",
    "data": {
        "bet_id": "bet_uuid",
        "status": "cancelled",
        "refund_amount": 100.00
    }
}
```

### 6. 获取投注统计

**接口地址**: `GET /api/betting/statistics/`

**功能描述**: 获取用户的投注统计数据

**查询参数**:
- `statistics_type`: 统计类型 (daily/weekly/monthly/yearly)
- `start_date`: 开始时间 (可选)
- `end_date`: 结束时间 (可选)

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注统计成功",
    "data": [
        {
            "statistics_id": "stats_uuid",
            "statistics_type": "daily",
            "period_start": "2025-01-17T00:00:00Z",
            "period_end": "2025-01-17T23:59:59Z",
            "total_bets": 10,
            "total_amount": "1000.00",
            "total_wins": 6,
            "total_win_amount": "1500.00",
            "total_losses": 4,
            "total_loss_amount": "400.00",
            "win_rate": "60.00",
            "profit_loss": "100.00"
        }
    ]
}
```

### 7. 获取投注摘要

**接口地址**: `GET /api/betting/summary/`

**功能描述**: 获取用户的投注摘要信息

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注摘要成功",
    "data": {
        "total_bets": 100,
        "total_amount": 10000.00,
        "total_wins": 60,
        "total_win_amount": 15000.00,
        "total_losses": 40,
        "total_loss_amount": 4000.00,
        "win_rate": 60.00,
        "profit_loss": 1000.00,
        "pending_bets": 5,
        "pending_amount": 500.00
    }
}
```

### 8. 获取投注类型列表

**接口地址**: `GET /api/betting/types/`

**功能描述**: 获取可用的投注类型列表

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注类型成功",
    "data": [
        {
            "bet_type_id": "bet_type_uuid",
            "name": "单注",
            "bet_type": "single",
            "description": "单个选择的投注",
            "min_selections": 1,
            "max_selections": 1,
            "min_odds": 1.01,
            "max_odds": 1000.00,
            "commission_rate": 0.00,
            "is_active": true
        }
    ]
}
```

### 9. 获取投注规则列表

**接口地址**: `GET /api/betting/rules/`

**功能描述**: 获取投注规则列表

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注规则成功",
    "data": [
        {
            "rule_id": "rule_uuid",
            "name": "最小投注金额",
            "rule_type": "amount_limit",
            "description": "设置最小投注金额限制",
            "conditions": {
                "min_amount": 1.00
            },
            "actions": {
                "action": "reject",
                "message": "投注金额不能少于1元"
            },
            "priority": 100,
            "status": "active"
        }
    ]
}
```

### 10. 获取用户投注限制

**接口地址**: `GET /api/betting/user-limits/`

**功能描述**: 获取当前用户的投注限制

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注限制成功",
    "data": [
        {
            "limit_id": "limit_uuid",
            "limit_type": "daily_amount",
            "limit_value": 10000.00,
            "current_value": 5000.00,
            "period_start": "2025-01-17T00:00:00Z",
            "period_end": "2025-01-17T23:59:59Z",
            "status": "active"
        }
    ]
}
```

## 赔率计算API

### 1. 计算投注赔率

**接口地址**: `POST /api/betting/odds/calculate/`

**功能描述**: 计算投注的总赔率

**请求参数**:
```json
{
    "selections": [
        {
            "odds": 2.50
        },
        {
            "odds": 1.80
        }
    ],
    "bet_type": "multiple"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "赔率计算成功",
    "data": {
        "total_odds": 4.50,
        "selections_count": 2,
        "bet_type": "multiple"
    }
}
```

### 2. 计算潜在奖金

**接口地址**: `POST /api/betting/odds/potential-win/`

**功能描述**: 计算投注的潜在奖金

**请求参数**:
```json
{
    "bet_amount": 100.00,
    "selections": [
        {
            "odds": 2.50
        },
        {
            "odds": 1.80
        }
    ],
    "bet_type": "multiple"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "潜在奖金计算成功",
    "data": {
        "bet_amount": 100.00,
        "potential_win": 450.00,
        "selections_count": 2,
        "bet_type": "multiple"
    }
}
```

### 3. 计算佣金

**接口地址**: `POST /api/betting/odds/commission/`

**功能描述**: 计算投注的佣金

**请求参数**:
```json
{
    "bet_amount": 100.00,
    "bet_type_id": "bet_type_uuid"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "佣金计算成功",
    "data": {
        "bet_amount": 100.00,
        "commission": 0.00,
        "bet_type_id": "bet_type_uuid"
    }
}
```

### 4. 计算投注摘要

**接口地址**: `POST /api/betting/odds/summary/`

**功能描述**: 计算投注的完整摘要信息

**请求参数**:
```json
{
    "bet_amount": 100.00,
    "selections": [
        {
            "odds": 2.50
        },
        {
            "odds": 1.80
        }
    ],
    "bet_type_id": "bet_type_uuid"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "投注摘要计算成功",
    "data": {
        "bet_amount": 100.00,
        "total_odds": 4.50,
        "potential_win": 450.00,
        "commission": 0.00,
        "net_profit": 350.00,
        "bet_type": "单注",
        "selections_count": 2
    }
}
```

## 市场赔率API

### 1. 获取市场赔率

**接口地址**: `GET /api/betting/odds/market/`

**功能描述**: 获取指定市场的赔率信息

**查询参数**:
- `market_id`: 市场ID
- `bookmaker_id`: 博彩公司ID
- `match_id`: 比赛ID
- `sport_type`: 运动类型

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取市场赔率成功",
    "data": {
        "market_id": "market_001",
        "bookmaker_id": "bookmaker_001",
        "match_id": "match_001",
        "sport_type": "football",
        "odds": {
            "home_win": 2.50,
            "draw": 3.20,
            "away_win": 2.80
        }
    }
}
```

### 2. 获取赔率历史

**接口地址**: `GET /api/betting/odds/history/`

**功能描述**: 获取赔率的历史变化记录

**查询参数**:
- `market_id`: 市场ID
- `bookmaker_id`: 博彩公司ID
- `match_id`: 比赛ID
- `limit`: 记录数量限制 (默认100)

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取赔率历史成功",
    "data": [
        {
            "history_id": "history_uuid",
            "market_name": "比赛胜者",
            "bookmaker_name": "测试博彩公司",
            "match_id": "match_001",
            "sport_type": "football",
            "old_odds": {
                "home_win": 2.50,
                "draw": 3.20,
                "away_win": 2.80
            },
            "new_odds": {
                "home_win": 2.40,
                "draw": 3.30,
                "away_win": 2.90
            },
            "change_reason": "市场调整",
            "change_time": "2025-01-17T10:30:00Z"
        }
    ]
}
```

### 3. 获取赔率趋势

**接口地址**: `GET /api/betting/odds/trend/`

**功能描述**: 获取赔率的趋势分析

**查询参数**:
- `market_id`: 市场ID
- `bookmaker_id`: 博彩公司ID
- `match_id`: 比赛ID

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取赔率趋势成功",
    "data": {
        "market_id": "market_001",
        "bookmaker_id": "bookmaker_001",
        "match_id": "match_001",
        "trend": "rising"
    }
}
```

### 4. 获取实时赔率

**接口地址**: `GET /api/betting/odds/live/`

**功能描述**: 获取实时赔率信息

**查询参数**:
- `market_id`: 市场ID
- `bookmaker_id`: 博彩公司ID
- `match_id`: 比赛ID
- `sport_type`: 运动类型

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取实时赔率成功",
    "data": {
        "market_id": "market_001",
        "bookmaker_id": "bookmaker_001",
        "match_id": "match_001",
        "sport_type": "football",
        "odds": {
            "home_win": 2.50,
            "draw": 3.20,
            "away_win": 2.80
        },
        "live": true,
        "timestamp": "2025-01-17T10:00:00Z"
    }
}
```

## 投注验证API

### 1. 验证投注

**接口地址**: `POST /api/betting/validate/bet/`

**功能描述**: 验证投注的合法性

**请求参数**:
```json
{
    "bet_type_id": "bet_type_uuid",
    "bet_amount": 100.00,
    "selections": [
        {
            "match_id": "match_001",
            "odds": 2.50
        }
    ]
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "投注验证成功",
    "data": {
        "valid": true,
        "errors": []
    }
}
```

### 2. 验证投注选择

**接口地址**: `POST /api/betting/validate/selection/`

**功能描述**: 验证单个投注选择的合法性

**请求参数**:
```json
{
    "match_id": "match_001",
    "market_id": "market_001",
    "selection_type": "match_winner",
    "selection_value": "home_win",
    "odds": 2.50
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "投注选择验证成功",
    "data": {
        "valid": true,
        "errors": []
    }
}
```

### 3. 验证投注类型

**接口地址**: `GET /api/betting/validate/bet-type/{bet_type_id}/`

**功能描述**: 验证投注类型的可用性

**响应示例**:
```json
{
    "code": 200,
    "msg": "投注类型验证成功",
    "data": {
        "valid": true,
        "bet_type": {
            "bet_type_id": "bet_type_uuid",
            "name": "单注",
            "is_active": true
        }
    }
}
```

### 4. 验证比赛状态

**接口地址**: `POST /api/betting/validate/match-status/`

**功能描述**: 验证比赛是否可以进行投注

**请求参数**:
```json
{
    "match_id": "match_001",
    "sport_type": "football"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "比赛状态验证成功",
    "data": {
        "valid": true,
        "match_status": "scheduled",
        "betting_status": "open"
    }
}
```

### 5. 验证赔率

**接口地址**: `POST /api/betting/validate/odds/`

**功能描述**: 验证赔率的合法性

**请求参数**:
```json
{
    "odds": 2.50,
    "bet_type_id": "bet_type_uuid"
}
```

**响应示例**:
```json
{
    "code": 200,
    "msg": "赔率验证成功",
    "data": {
        "valid": true,
        "odds": 2.50
    }
}
```

## 投注限制和余额API

### 1. 获取投注限制

**接口地址**: `GET /api/betting/limits/`

**功能描述**: 获取投注限制信息

**响应示例**:
```json
{
    "code": 200,
    "msg": "获取投注限制成功",
    "data": [
        {
            "limit_type": "daily_amount",
            "limit_value": 10000.00,
            "current_value": 5000.00,
            "remaining": 5000.00
        }
    ]
}
```

### 2. 检查用户余额

**接口地址**: `GET /api/betting/balance/`

**功能描述**: 检查用户当前余额

**响应示例**:
```json
{
    "code": 200,
    "msg": "余额检查成功",
    "data": {
        "balance": 1000.00,
        "sufficient": true
    }
}
```

## 错误处理

### 常见错误码

- `40001`: 投注金额不足
- `40002`: 投注类型不存在
- `40003`: 投注选择无效
- `40004`: 比赛已结束
- `40005`: 赔率已过期
- `40006`: 投注限制超出
- `40007`: 用户余额不足
- `40008`: 投注状态不允许取消

### 错误响应示例

```json
{
    "code": 400,
    "msg": "投注验证失败",
    "data": {
        "errors": [
            "投注金额不能少于1元",
            "投注选择数量不符合要求"
        ]
    }
}
```

## 注意事项

1. 所有金额字段都使用Decimal类型，确保精度
2. 时间字段使用ISO 8601格式
3. 投注状态包括：pending(待处理)、confirmed(已确认)、won(中奖)、lost(未中奖)、cancelled(已取消)
4. 投注创建后会自动扣除用户余额
5. 取消投注会退还用户余额
6. 所有API都支持分页查询
7. 建议使用HTTPS协议确保数据安全
