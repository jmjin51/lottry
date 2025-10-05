# 竞彩篮球爬虫使用指南

## 📋 概述

竞彩篮球爬虫框架为将来数据可用时做准备，包含完整的爬取、解析、存储和导出功能。

## 🏗️ 架构组件

### 1. 核心爬虫类
- `JclqFramework` - 主爬虫框架类
- `JclqScraper` - 基础爬虫类
- `JclqEnhancedScraper` - 增强版爬虫类

### 2. 异步任务
- `jclq_enhanced_tasks.py` - Celery异步任务
- 支持爬取、导出、批量处理等任务

### 3. 数据模型
- `JclqMatch` - 竞彩篮球比赛数据模型
- 支持胜负赔率、大小分赔率等字段

## 🚀 使用方法

### 基础使用

```python
from apps.scraper.jclq_framework import JclqFramework

# 创建爬虫实例
scraper = JclqFramework()

# 检查数据可用性
availability = scraper.check_data_availability()
if availability['available']:
    # 爬取数据
    result = scraper.scrape_jclq_data()
    
    # 导出数据
    output_file = scraper.export_jclq_data()
```

### 异步任务使用

```python
from apps.scraper.jclq_enhanced_tasks import (
    scrape_jclq_enhanced_task,
    export_jclq_enhanced_task,
    scrape_and_export_jclq_enhanced_task
)

# 执行爬取任务
task = scrape_jclq_enhanced_task.delay()

# 执行导出任务
export_task = export_jclq_enhanced_task.delay()

# 执行综合任务
comprehensive_task = scrape_and_export_jclq_enhanced_task.delay()
```

## 📊 数据字段说明

### JclqMatch 模型字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| match_number | CharField | 比赛编号 |
| league_name | CharField | 联赛名称 |
| home_team | CharField | 主队名称 |
| away_team | CharField | 客队名称 |
| match_time | DateTimeField | 比赛时间 |
| match_date | DateField | 比赛日期 |
| handicap | CharField | 让分数 |
| total_score | CharField | 预设总分 |
| win_odds | DecimalField | 胜赔率 |
| lose_odds | DecimalField | 负赔率 |
| big_odds | DecimalField | 大分赔率 |
| small_odds | DecimalField | 小分赔率 |

## 🔧 配置说明

### 请求头配置
```python
self.session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    # ... 其他配置
})
```

### 数据库配置
- 使用Django ORM进行数据操作
- 支持事务处理
- 自动处理重复数据

## 📁 文件结构

```
apps/scraper/
├── jclq_framework.py          # 主框架类
├── jclq_scraper.py            # 基础爬虫类
├── jclq_enhanced_scraper.py   # 增强版爬虫类
├── jclq_enhanced_tasks.py     # 异步任务
└── models.py                  # 数据模型

test_jclq_enhanced_integration.py  # 集成测试
```

## 🧪 测试说明

### 运行测试
```bash
# 基础功能测试
python test_jclq_enhanced_scraper.py

# 集成测试
python test_jclq_enhanced_integration.py

# 框架测试
python apps/scraper/jclq_framework.py
```

### 测试覆盖
- ✅ 数据可用性检查
- ✅ 页面解析功能
- ✅ 赔率解析功能
- ✅ 数据存储功能
- ✅ 数据导出功能
- ✅ 异步任务功能

## 📈 性能优化

### 1. 请求优化
- 使用Session复用连接
- 设置合理的超时时间
- 添加重试机制

### 2. 解析优化
- 智能识别赔率单元格
- 支持多种数据格式
- 错误处理和日志记录

### 3. 存储优化
- 使用事务处理
- 避免重复数据
- 批量操作

## 🔍 故障排除

### 常见问题

1. **数据不可用**
   - 检查网络连接
   - 验证URL有效性
   - 查看官方数据发布时间

2. **解析失败**
   - 检查页面结构变化
   - 更新解析规则
   - 查看错误日志

3. **存储失败**
   - 检查数据库连接
   - 验证数据格式
   - 查看事务状态

### 调试方法

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 检查数据可用性
availability = scraper.check_data_availability()
print(f"数据可用性: {availability}")

# 查看解析结果
matches_data = scraper._parse_jclq_page(soup)
print(f"解析结果: {matches_data}")
```

## 📝 更新日志

### v1.0.0 (2025-09-24)
- ✅ 创建基础爬虫框架
- ✅ 实现数据解析功能
- ✅ 添加异步任务支持
- ✅ 完成测试覆盖

### 未来计划
- 🔄 支持更多数据源
- 🔄 增强解析算法
- 🔄 添加数据验证
- 🔄 优化性能表现

## 📞 技术支持

如有问题，请查看：
1. 错误日志文件
2. 数据库状态
3. 网络连接状态
4. 官方数据更新

---

**注意**: 此框架为将来数据可用时做准备，当前可能没有实际比赛数据。请根据实际情况调整使用策略。
