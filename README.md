# 超级小莲 (SuperLotus)

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![NoneBot2](https://img.shields.io/badge/Framework-NoneBot2-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

超级小莲是一个基于 NoneBot2 和 OneBot V11 的 Warframe QQ 机器人，覆盖 `warframe.market` 价格查询、紫卡查询、实时游戏状态、裂缝订阅、科研任务和市场分析等功能。

当前项目已经从单纯的命令机器人演进为分层应用：

- `handlers` 负责命令入口
- `services` 负责用户响应编排
- `managers` 负责业务数据组织
- `repositories` 负责本地数据装载
- `core` 负责 API、缓存、渲染与格式化基础设施

## 功能概览

### 价格与市场
- `/wm [物品名]` 查询 `warframe.market` 价格
- `/紫卡 [武器名]` 查询紫卡最低价
- `/紫卡 [武器名] 0洗` 查询 0 洗紫卡
- `/市场分析` 生成 PRIME 市场分析报告

### 实时状态
- `/全部` 查看综合状态
- `/平原` 查看希图斯、福尔图娜、魔胎之境时间
- `/裂缝`、`/裂缝 钢铁`、`/裂缝 普通`
- `/突击`、`/警报`、`/电波`
- `/赏金`、`/回廊`、`/日历`、`/商人`

### 科研与通知
- `/科研`、`/深层科研`、`/时光科研`
- `/订阅裂缝 [参数]`
- `/我的订阅`
- `/取消订阅 [类型或全部]`

### 互动
- `@机器人 [内容]` 闲聊或查价

## 查询能力说明

### WFM 查询链
`/wm` 和 `/紫卡` 现在走独立的 `warframe.market` 解析链，而不是复用游戏官方翻译链。

这条链的特性是：

- 以 `warframe.market` 的真实商品 slug 为权威主键
- 支持独立的 WFM item index 和 alias index
- 支持战甲口语别名 + 部件缩写 + Prime 默认策略

示例：

- `/wm 电男头` -> `volt_prime_neuroptics_blueprint`
- `/wm 猴总图` -> `wukong_prime_blueprint`
- `/wm 奶妈系统` -> `trinity_prime_systems_blueprint`
- `/wm wukong p 头` -> `wukong_prime_neuroptics_blueprint`

### 官方/游戏翻译链
游戏状态、节点、任务类型、平原状态等仍然走官方/游戏翻译体系，与 WFM 查询链分离。

## 翻译系统

项目当前有两套分离的翻译体系。

### 1. 游戏翻译体系
用于：

- 节点
- 世界状态
- 警报
- 裂缝
- 任务类型
- 派系和游戏内术语

相关文件：

- `data/translations/generated/translation_index.json`
- `data/translations/generated/alias_index.json`

### 2. WFM 翻译体系
用于：

- 价格查询
- 紫卡查询
- WFM 商品 slug
- WFM 中文显示名补充

相关文件：

- `data/translations/source/wfm_items.json`
- `data/translations/generated/wfm_item_index.json`
- `data/translations/generated/wfm_alias_index.json`

### 翻译工具链

- `tools/update_translation_sources.py`
  - 更新官方中文导出源
  - 支持下载 WFM `/v2/items`

- `tools/build_translation_index.py`
  - 生成游戏翻译索引
  - 生成 WFM 独立索引

- `tools/diagnose_translations.py`
  - 诊断缺词、别名冲突、悬空 alias

## 快速开始

### 环境要求
- Python 3.11+
- 支持 OneBot V11 的 QQ 协议端

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量
复制 `.env.example` 为 `.env`，然后按需配置：

- `BOT_QQ_NUMBER`
- `WFM_API_BASE_URL`
- `WFM_PLATFORM`
- `CACHE_PATH`
- `MARKET_REPORT_ENABLED`
- `MARKET_REPORT_IMAGE_OUTPUT_DIR`
- `AI_API_KEY` 或 `QWEN_API_KEY`（如果启用）

### 启动

```bash
python bot_main.py
```

## 开发与测试

### 运行测试

```bash
pytest -q
```

### 更新翻译源

更新官方导出：

```bash
python tools/update_translation_sources.py --remote
```

更新 WFM item catalog：

```bash
python tools/update_translation_sources.py --wfm-items
```

重建索引：

```bash
python tools/build_translation_index.py
```

运行诊断：

```bash
python tools/diagnose_translations.py
```

## 项目结构

```text
superlotus/
├── app/                    # 应用启动、生命周期、路径与预览接口
├── clients/                # 外部客户端封装
├── core/                   # API、缓存、渲染、常量、格式化等基础设施
├── data/
│   ├── game_data/          # 本地业务数据
│   └── translations/
│       ├── source/         # 官方导出与 WFM 原始源数据
│       ├── generated/      # 构建后的运行时索引
│       └── overrides/      # 手工覆盖和 alias 修正
├── domain/                 # 领域模型与格式化逻辑
├── handlers/               # NoneBot 指令入口
├── managers/               # 业务数据组织与监控器
├── repositories/           # 本地仓储与映射加载
├── services/               # 用户响应编排
├── tests/                  # 单元测试与行为测试
├── tools/                  # 翻译更新、构建、诊断工具
└── utils/                  # 通用工具与共享 alias 配置
```

## 当前架构要点

### 应用入口
- `bot_main.py` 负责创建 `SuperLotusApplication`
- `app/application.py` 负责框架初始化、生命周期注册、后台任务启动和关闭

### 配置系统
- `config.py` 使用 typed settings 管理：
  - `wfm_api_settings`
  - `bot_runtime`
  - `cache_runtime`
  - `market_report_runtime`

### 缓存系统
- `core/cache_manager.py` 支持：
  - 进程内锁保护
  - 原子写入
  - 过期缓存清理
  - 损坏文件自动移除

### WFM 解析系统
- `managers/wfm_translation_manager.py` 处理：
  - WFM item alias 解析
  - 紫卡武器映射解析
  - 战甲口语别名 + 部件缩写

### 共享别名配置
- `utils/market_aliases.py` 现在是共享别名源
- `utils/fuzzy_matcher.py` 与 `WfmTranslationManager` 共用这份配置

## 说明与限制

- `/wm` 查询结果最终取决于 `warframe.market` 当前在线卖家与订单状态
- WFM item catalog 只提供英文名，中文显示名来自本地索引补充
- 武器口语别名能力目前已经接入共享配置，但旧项目里武器别名数据量仍然偏少，后续可以继续扩充

## 许可证

本项目基于 [MIT](LICENSE) 协议开源。
