# 系统管理功能实现指南

## 概述

本系统管理模块实现了图片中显示的系统管理功能，包括：

1. **收款渠道配置** - 管理支付渠道和费率设置
2. **系统玩法配置** - 管理游戏玩法和规则配置
3. **投诉反馈** - 处理用户投诉和反馈
4. **域名配置** - 管理系统域名和SSL配置
5. **布局管理** - 管理前端页面布局

## 功能模块

### 1. 收款渠道配置 (PaymentChannel)

**功能描述：**
- 管理各种支付渠道（支付宝、微信、银行卡、USDT等）
- 配置渠道费率和金额限制
- 设置渠道状态和排序

**主要字段：**
- `channel_name`: 渠道名称
- `channel_type`: 渠道类型（alipay, wechat, bank, usdt, other）
- `channel_code`: 渠道代码
- `fee_rate`: 费率
- `min_amount/max_amount`: 金额限制
- `status`: 状态（active, inactive, maintenance）
- `is_default`: 是否默认渠道

**API接口：**
- `GET /api/system/payment-channels/` - 获取渠道列表
- `POST /api/system/payment-channels/` - 创建渠道
- `GET /api/system/payment-channels/active_channels/` - 获取启用渠道
- `POST /api/system/payment-channels/{id}/toggle_status/` - 切换状态
- `POST /api/system/payment-channels/{id}/set_default/` - 设置默认

### 2. 系统玩法配置 (SystemGameplay)

**功能描述：**
- 管理各种游戏玩法（彩票、体育、真人、老虎机等）
- 配置玩法的投注限制和赔率范围
- 设置热门和推荐玩法

**主要字段：**
- `gameplay_name`: 玩法名称
- `gameplay_type`: 玩法类型（lottery, sports, casino, slot, fishing, other）
- `gameplay_code`: 玩法代码
- `config_data`: 配置数据（JSON）
- `rules_data`: 规则数据（JSON）
- `odds_data`: 赔率数据（JSON）
- `min_bet_amount/max_bet_amount`: 投注金额限制
- `min_odds/max_odds`: 赔率范围
- `is_hot`: 是否热门
- `is_recommended`: 是否推荐

**API接口：**
- `GET /api/system/gameplays/` - 获取玩法列表
- `POST /api/system/gameplays/` - 创建玩法
- `GET /api/system/gameplays/active_gameplays/` - 获取启用玩法
- `GET /api/system/gameplays/hot_gameplays/` - 获取热门玩法
- `POST /api/system/gameplays/{id}/toggle_hot/` - 切换热门状态

### 3. 投诉反馈 (ComplaintFeedback)

**功能描述：**
- 处理用户投诉、反馈、建议和Bug报告
- 分配处理人和跟踪处理状态
- 支持附件和联系方式

**主要字段：**
- `feedback_type`: 反馈类型（complaint, feedback, suggestion, bug_report, other）
- `priority`: 优先级（low, medium, high, urgent）
- `title`: 标题
- `content`: 内容
- `attachments`: 附件（JSON数组）
- `status`: 状态（pending, processing, resolved, closed）
- `assigned_to_id`: 处理人ID
- `reply_content`: 回复内容
- `contact_method`: 联系方式
- `contact_info`: 联系信息

**API接口：**
- `GET /api/system/complaints/` - 获取反馈列表
- `POST /api/system/complaints/` - 创建反馈
- `POST /api/system/complaints/{id}/assign/` - 分配处理人
- `POST /api/system/complaints/{id}/reply/` - 回复反馈
- `GET /api/system/complaints/my_feedbacks/` - 获取我的反馈

### 4. 域名配置 (DomainConfig)

**功能描述：**
- 管理系统各种域名配置
- 配置SSL证书和HTTPS设置
- 设置域名类型和状态

**主要字段：**
- `domain_name`: 域名
- `domain_type`: 域名类型（main, api, admin, static, cdn, other）
- `config_data`: 配置数据（JSON）
- `ssl_enabled`: 是否启用SSL
- `ssl_cert`: SSL证书
- `ssl_key`: SSL私钥
- `status`: 状态（active, inactive, maintenance）
- `is_default`: 是否默认域名

**API接口：**
- `GET /api/system/domains/` - 获取域名列表
- `POST /api/system/domains/` - 创建域名配置
- `GET /api/system/domains/active_domains/` - 获取启用域名
- `POST /api/system/domains/{id}/toggle_ssl/` - 切换SSL状态

### 5. 布局管理 (LayoutManagement)

**功能描述：**
- 管理前端页面布局配置
- 支持PC端和移动端布局
- 配置CSS样式和JavaScript代码

**主要字段：**
- `layout_name`: 布局名称
- `layout_type`: 布局类型（homepage, lottery, sports, casino, user, admin, other）
- `layout_code`: 布局代码
- `layout_data`: 布局数据（JSON）
- `css_data`: CSS样式
- `js_data`: JavaScript代码
- `status`: 状态（active, inactive, draft）
- `is_default`: 是否默认布局
- `is_mobile`: 是否移动端

**API接口：**
- `GET /api/system/layouts/` - 获取布局列表
- `POST /api/system/layouts/` - 创建布局
- `GET /api/system/layouts/active_layouts/` - 获取启用布局
- `POST /api/system/layouts/{id}/preview/` - 预览布局

## Django Admin 配置

所有模型都已配置Django Admin界面，支持：

- **列表显示**：显示关键字段信息
- **筛选功能**：按状态、类型等筛选
- **搜索功能**：支持名称、代码等搜索
- **字段分组**：使用fieldsets组织字段
- **只读字段**：保护系统生成字段
- **查询优化**：使用select_related优化查询

### Admin访问路径

访问Django Admin后台：`http://localhost:8000/admin/`

系统管理模块在Admin中的位置：
- 收款渠道配置 → System management → Payment channels
- 系统玩法配置 → System management → System gameplays  
- 投诉反馈 → System management → Complaint feedbacks
- 域名配置 → System management → Domain configs
- 布局管理 → System management → Layout managements

## 服务类 (Services)

每个模块都提供了对应的服务类，包含业务逻辑：

- `PaymentChannelService`: 收款渠道业务逻辑
- `SystemGameplayService`: 系统玩法业务逻辑
- `ComplaintFeedbackService`: 投诉反馈业务逻辑
- `DomainConfigService`: 域名配置业务逻辑
- `LayoutManagementService`: 布局管理业务逻辑
- `SystemConfigService`: 系统配置综合服务

## 数据库表结构

系统管理模块创建了以下数据库表：

- `system_payment_channel`: 收款渠道配置表
- `system_gameplay`: 系统玩法配置表
- `system_complaint_feedback`: 投诉反馈表
- `system_domain_config`: 域名配置表
- `system_layout_management`: 布局管理表

## 使用示例

### 1. 创建收款渠道

```python
from system_management.models import PaymentChannel

channel = PaymentChannel.objects.create(
    channel_name="支付宝",
    channel_type="alipay",
    channel_code="alipay_001",
    fee_rate=0.006,
    min_amount=1.00,
    max_amount=10000.00,
    status="active",
    description="支付宝支付渠道"
)
```

### 2. 获取启用渠道

```python
from system_management.services import PaymentChannelService

active_channels = PaymentChannelService.get_active_channels()
default_channel = PaymentChannelService.get_default_channel("alipay")
```

### 3. 创建投诉反馈

```python
from system_management.models import ComplaintFeedback

feedback = ComplaintFeedback.objects.create(
    user_id=1,
    feedback_type="complaint",
    priority="high",
    title="支付问题",
    content="支付时出现错误",
    contact_method="email",
    contact_info="user@example.com"
)
```

## 测试

运行测试脚本验证功能：

```bash
python test_system_management.py
```

## 注意事项

1. **外键关系**：由于用户模型迁移问题，当前使用IntegerField存储用户ID
2. **权限控制**：API接口需要用户认证
3. **数据验证**：服务类提供了数据验证方法
4. **日志记录**：重要操作会记录日志
5. **性能优化**：使用数据库索引和查询优化

## 扩展功能

可以根据需要扩展以下功能：

1. **权限管理**：添加更细粒度的权限控制
2. **审计日志**：记录所有操作的审计日志
3. **配置缓存**：缓存常用配置提高性能
4. **批量操作**：支持批量导入导出配置
5. **版本控制**：配置变更的版本管理
