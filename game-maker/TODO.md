# Game-Maker 待办事项

## 已完成

- [x] 核心设计与规划（4 份设计文档 + README + 使用指南）
- [x] 核心代码实现（config, state, pipeline, nodes, agents, schemas, validators, utils, cli）
- [x] Checkpointer 修复（MemorySaver / SqliteSaver(conn) 实例化）
- [x] Prompt 模板外部化（7 个设计文档 + 4 个代码生成模板文件）
- [x] 11 个 Agent 全部改用 `load_prompt_template()` 加载模板
- [x] 代码生成 Agent 动态 System Prompt 注入（tech spec / reference code）
- [x] 端到端测试通过（模板加载 / Agent 注册 / Pipeline 编译 / 动态占位符）
- [x] **YAML 配置系统** — 支持多提供商（独立 base_url/api_key）、per-agent 模型配置、${ENV_VAR} 插值
- [x] CLI 重构 — 移除 `--model`/`--base-url`/`--temperature`，新增 `--config` 参数
- [x] `get_llm()` per-agent 模型解析 — 每个 Agent 可使用不同提供商/模型/温度

## 已完成（第二轮）

- [x] **async 节点修复** — `cross_reference_node` 和 `dev_server_test_node` 从 async 改为 sync
- [x] **f-string 模板修复** — codegen Agent 系统提示改用 Jinja2 格式 + `.replace()` 注入，避免 Python 源码中 `{}` 报错
- [x] **Cross-Reference Check 展示** — CLI 中 `_print_xref_panel()` + `_print_progress()` 支持 codegen 阶段进度
- [x] **Codegen 产出展示** — 审阅面板显示生成的文件列表
- [x] **FormatCheckAgent** — LLM 格式检查+文件提取 Agent，替代正则解析
- [x] **Format Issues 交互** — 格式检查失败时提示用户 [Retry/Skip/Quit]
- [x] **parse_multi_file_output() 增强** — 6 种正则模式匹配更多 LLM 输出格式
- [x] **GameState 扩展** — 新增 `warnings`, `format_issues`, `format_raw_output`, `format_expected_files`, `format_agent_name`
- [x] **配置文件更新** — 所有 Agent 使用 deepseek-v4-flash，新增 cross_reference 和 format_check

## 待完成

- [ ] **单元测试** — `tests/` 目录为空，需要为 schemas、validators、utils、agents 编写测试
- [ ] **代码骨架模板生成器** — `game_maker/templates/` 目录下的脚手架生成逻辑尚未实现
- [ ] **Visualizer 脚手架** — `templates/visualizer_template/` 中的 Vue 3 项目模板未创建
- [ ] **DevServer 测试实现** — `dev_server_test_node` 为空桩函数，需实现实际的启动-测试-关闭流程
- [ ] **CLI 交互式编辑增强** — 当前调用 `notepad/nano`，需更友好的编辑器集成（如 rich 编辑器或 Web UI）
- [ ] **端到端集成测试** — 使用真实 LLM API 运行完整 Pipeline 并验证输出质量