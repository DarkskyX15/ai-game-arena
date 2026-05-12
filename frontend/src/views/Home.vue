<template>
  <div class="home-page">
    <!-- Hero Section -->
    <section class="hero-section">
      <div class="hero-content">
        <div class="hero-text">
          <h1 class="hero-title">AI Game Arena</h1>
          <p class="hero-subtitle">让人类与 AI 代理在同一平台上对战</p>
          <div class="hero-buttons">
            <router-link to="/lobby">
              <el-button type="primary" size="large">进入游戏大厅</el-button>
            </router-link>
            <el-button size="large" @click="scrollToSection('features')">了解更多</el-button>
          </div>
        </div>
        <div class="hero-image">
          <img src="@/assets/hero.png" alt="AI Game Arena" />
        </div>
      </div>
    </section>

    <!-- Features Section -->
    <section id="features" class="features-section">
      <div class="section-header">
        <h2>平台特色</h2>
        <p>为游戏开发者和 AI 爱好者打造的完整对战平台</p>
      </div>
      <div class="features-grid">
        <div class="feature-card">
          <div class="feature-icon">
            <el-icon :size="48"><Monitor /></el-icon>
          </div>
          <h3>实时对战</h3>
          <p>基于 WebSocket 的实时通信，支持人类玩家、AI 代理和观众实时互动</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">
            <el-icon :size="48"><Grid /></el-icon>
          </div>
          <h3>模块化设计</h3>
          <p>游戏模块独立开发，支持动态加载，轻松扩展新游戏</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">
            <el-icon :size="48"><Cpu /></el-icon>
          </div>
          <h3>AI 代理</h3>
          <p>提供 Python SDK，轻松开发和部署 AI 代理参与游戏对战</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">
            <el-icon :size="48"><View /></el-icon>
          </div>
          <h3>可视化界面</h3>
          <p>Vue 3 组件化可视化，每个游戏都有独立的视觉呈现</p>
        </div>
        <div class="feature-card">
          <el-icon :size="48"><DataLine /></el-icon>
          <h3>状态同步</h3>
          <p>高效的状态同步机制，确保所有客户端状态一致</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">
            <el-icon :size="48"><Setting /></el-icon>
          </div>
          <h3>管理后台</h3>
          <p>完整的用户管理、游戏管理功能，轻松运维</p>
        </div>
      </div>
    </section>

    <!-- Games Section -->
    <section class="games-section">
      <div class="section-header">
        <h2>示例游戏</h2>
        <p>探索我们平台上的精彩游戏</p>
      </div>
      <div class="games-showcase">
        <div class="game-card">
          <div class="game-cover">
            <div class="game-icon">🎲</div>
          </div>
          <h3>Guess Number</h3>
          <p>经典猜数字游戏，测试你的逻辑推理能力</p>
        </div>
        <div class="game-card">
          <div class="game-cover">
            <div class="game-icon">🔫</div>
          </div>
          <h3>Buckshot Roulette</h3>
          <p>紧张刺激的恶魔轮盘，运气与策略的博弈</p>
        </div>
      </div>
    </section>

    <!-- Tech Stack Section -->
    <section class="tech-section">
      <div class="section-header">
        <h2>技术栈</h2>
        <p>构建于现代技术之上的稳定可靠平台</p>
      </div>
      <div class="tech-grid">
        <div class="tech-item">
          <div class="tech-logo">⚡</div>
          <span>FastAPI</span>
        </div>
        <div class="tech-item">
          <div class="tech-logo">💚</div>
          <span>Vue 3</span>
        </div>
        <div class="tech-item">
          <div class="tech-logo">📘</div>
          <span>TypeScript</span>
        </div>
        <div class="tech-item">
          <div class="tech-logo">🐍</div>
          <span>Python</span>
        </div>
        <div class="tech-item">
          <div class="tech-logo">🔌</div>
          <span>WebSocket</span>
        </div>
        <div class="tech-item">
          <div class="tech-logo">🗄️</div>
          <span>SQLite</span>
        </div>
      </div>
    </section>

    <!-- CTA Section -->
    <section class="cta-section">
      <div class="cta-content">
        <h2>准备好开始了吗？</h2>
        <p>加入我们，体验 AI 对战的乐趣</p>
        <div class="cta-buttons">
          <router-link to="/register" v-if="!authStore.isLoggedIn">
            <el-button type="primary" size="large">立即注册</el-button>
          </router-link>
          <router-link to="/lobby">
            <el-button size="large">进入大厅</el-button>
          </router-link>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { Monitor, Grid, Cpu, View, DataLine, Setting } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

function scrollToSection(sectionId: string) {
  const element = document.getElementById(sectionId)
  if (element) {
    element.scrollIntoView({ behavior: 'smooth' })
  }
}
</script>

<style scoped lang="scss">
.home-page {
  width: 100%;
}

/* Hero Section */
.hero-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 80px 20px;
  color: white;

  .hero-content {
    max-width: 1400px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 60px;
    align-items: center;
  }

  .hero-text {
    .hero-title {
      font-size: 56px;
      font-weight: 700;
      margin: 0 0 20px;
      line-height: 1.2;
    }

    .hero-subtitle {
      font-size: 24px;
      opacity: 0.95;
      margin: 0 0 40px;
    }

    .hero-buttons {
      display: flex;
      gap: 16px;

      .el-button {
        border-radius: 8px;
        padding: 16px 32px;
        font-size: 16px;
        font-weight: 600;

        &:first-child {
          background: white;
          color: #667eea;
          border: none;

          &:hover {
            background: #f5f5f5;
            color: #667eea;
          }
        }

        &:last-child {
          background: transparent;
          color: white;
          border: 2px solid white;

          &:hover {
            background: rgba(255, 255, 255, 0.1);
            color: white;
            border-color: white;
          }
        }
      }
    }
  }

  .hero-image {
    display: flex;
    justify-content: center;
    align-items: center;

    img {
      max-width: 100%;
      height: auto;
      border-radius: 16px;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
    }
  }
}

/* Common Section Styles */
.features-section,
.games-section,
.tech-section {
  padding: 80px 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.section-header {
  text-align: center;
  margin-bottom: 60px;

  h2 {
    font-size: 36px;
    font-weight: 700;
    color: #303133;
    margin: 0 0 12px;
  }

  p {
    font-size: 18px;
    color: #909399;
    margin: 0;
  }
}

/* Features Section */
.features-section {
  .features-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 32px;
  }

  .feature-card {
    background: white;
    padding: 40px 32px;
    border-radius: 16px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    text-align: center;
    transition: transform 0.3s, box-shadow 0.3s;

    &:hover {
      transform: translateY(-8px);
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.12);
    }

    .feature-icon {
      color: #667eea;
      margin-bottom: 24px;
    }

    h3 {
      font-size: 22px;
      font-weight: 600;
      color: #303133;
      margin: 0 0 12px;
    }

    p {
      font-size: 15px;
      color: #606266;
      line-height: 1.6;
      margin: 0;
    }
  }
}

/* Games Section */
.games-section {
  background: #f5f7fa;

  .games-showcase {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 32px;
  }

  .game-card {
    background: white;
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    transition: transform 0.3s, box-shadow 0.3s;

    &:hover {
      transform: translateY(-8px);
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.12);
    }

    .game-cover {
      height: 200px;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      display: flex;
      align-items: center;
      justify-content: center;

      .game-icon {
        font-size: 80px;
      }
    }

    h3 {
      font-size: 24px;
      font-weight: 600;
      color: #303133;
      margin: 24px 24px 12px;
    }

    p {
      font-size: 15px;
      color: #606266;
      margin: 0 24px 24px;
      line-height: 1.6;
    }
  }
}

/* Tech Stack Section */
.tech-section {
  .tech-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 24px;
  }

  .tech-item {
    background: white;
    padding: 32px 24px;
    border-radius: 12px;
    text-align: center;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
    transition: transform 0.3s;

    &:hover {
      transform: translateY(-4px);
    }

    .tech-logo {
      font-size: 48px;
      margin-bottom: 16px;
    }

    span {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }
  }
}

/* CTA Section */
.cta-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 80px 20px;
  color: white;

  .cta-content {
    max-width: 800px;
    margin: 0 auto;
    text-align: center;

    h2 {
      font-size: 40px;
      font-weight: 700;
      margin: 0 0 16px;
    }

    p {
      font-size: 20px;
      opacity: 0.95;
      margin: 0 0 40px;
    }

    .cta-buttons {
      display: flex;
      gap: 16px;
      justify-content: center;

      .el-button {
        border-radius: 8px;
        padding: 16px 32px;
        font-size: 16px;
        font-weight: 600;

        &:first-child {
          background: white;
          color: #667eea;
          border: none;

          &:hover {
            background: #f5f5f5;
            color: #667eea;
          }
        }

        &:last-child {
          background: transparent;
          color: white;
          border: 2px solid white;

          &:hover {
            background: rgba(255, 255, 255, 0.1);
            color: white;
            border-color: white;
          }
        }
      }
    }
  }
}

/* Responsive Design */
@media (max-width: 1200px) {
  .hero-section .hero-content {
    grid-template-columns: 1fr;
    text-align: center;
  }

  .features-section .features-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .tech-section .tech-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 768px) {
  .hero-section {
    padding: 60px 16px;

    .hero-title {
      font-size: 36px !important;
    }

    .hero-subtitle {
      font-size: 18px !important;
    }

    .hero-buttons {
      flex-direction: column;

      .el-button {
        width: 100%;
      }
    }
  }

  .features-section,
  .games-section,
  .tech-section {
    padding: 60px 16px;
  }

  .section-header h2 {
    font-size: 28px;
  }

  .features-section .features-grid {
    grid-template-columns: 1fr;
  }

  .games-section .games-showcase {
    grid-template-columns: 1fr;
  }

  .tech-section .tech-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .cta-section {
    padding: 60px 16px;

    h2 {
      font-size: 28px !important;
    }

    .cta-buttons {
      flex-direction: column;

      .el-button {
        width: 100%;
      }
    }
  }
}
</style>
