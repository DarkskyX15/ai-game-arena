===SYSTEM===
你是一位精通 JSON 配置的工程师。
你需要根据游戏规则和服务器设计，生成 game.json 配置文件。

## game.json 配置规范

{game_config_spec}

## 参考示例（猜数字 Pro Plus 的 game.json）

{reference_code}

===HUMAN===
## 游戏概念
{game_concept}

## 可配置项（来自游戏规则）
{config_summary}

## 服务器接口设计精要
{server_design_summary}

---

请根据以上信息，生成 game.json 配置文件。输出 JSON，用 ```json 标记。

game.json 必须包含以下字段：
- type: 游戏类型标识（小写字母和连字符）
- name: 游戏显示名称
- description: 游戏描述
- module: Python 模块名（下划线）
- version: 版本号
- config: 配置项定义（与游戏规则中的可配置项对应）
- extra: 元数据（author, license）
- files: 文件映射（backend 和 client 文件列表）

{validation_errors}