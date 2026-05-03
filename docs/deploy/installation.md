# 系统安装

> AIGA 平台从零到运行的完整安装步骤。

---

## 系统要求

| 组件 | 最低版本 | 推荐 |
|------|---------|------|
| 操作系统 | Linux (Ubuntu 20.04+ / Debian 11+ / CentOS 8+) | Ubuntu 22.04 |
| Python | 3.10+ | 3.12 |
| Node.js | 18+ | 20 LTS |
| 内存 | 512 MB | 2 GB |
| 磁盘 | 1 GB | 5 GB |

---

## 第一步：安装系统依赖

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nodejs npm nginx

# CentOS / RHEL
sudo yum install -y python3 python3-pip nodejs npm nginx
```

---

## 第二步：创建部署目录

```bash
sudo mkdir -p /opt/aiga
sudo chown $USER:$USER /opt/aiga
cd /opt/aiga
```

---

## 第三步：获取代码

```bash
git clone <repo-url> .
# 或从发布包解压
# tar -xzf aiga-v2.0.tar.gz -C /opt/aiga
```

---

## 第四步：安装后端

```bash
cd /opt/aiga/backend

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 安装 aiga-bricks（本地包）
cd ../python-package/aiga-bricks
pip install -e .
```

---

## 第五步：安装前端

```bash
cd /opt/aiga/frontend
npm install
npm run build        # 输出到 dist/
```

---

## 第六步：配置后端

```bash
cd /opt/aiga/backend
cp .env.example .env
```

编辑 `.env`，详细配置参考 [configuration.md](configuration.md)。

**最小必填配置：**

```env
JWT_SECRET_KEY=<生成一个强随机字符串>
DEBUG=False
```

---

## 第七步：初始化数据库和创建管理员

```bash
cd /opt/aiga/backend
source .venv/bin/activate

# 创建管理员（按提示输入用户名、邮箱、密码）
aiga new-admin
```

---

## 第八步：安装示例游戏

```bash
cd /opt/aiga/build-module/guess-number
aiga install .
```

---

## 第九步：启动服务

```bash
# 开发模式（快速验证）
cd /opt/aiga/backend
source .venv/bin/activate
python main.py
# → http://localhost:8000

# 生产模式 → 参考 backend-deploy.md
```

---

## 验证安装

```bash
# 检查后端健康状态
curl http://localhost:8000/api/v1/health
# 应返回: {"status":"healthy","timestamp":"...","version":"1.0.0"}

# 检查游戏类型列表
curl http://localhost:8000/api/v1/types
# 应返回已安装的游戏类型列表

# 检查就绪状态
curl http://localhost:8000/api/v1/health/ready
# 应返回: {"ready":true,"checks":{...}}
```
