# Attention Skill

> 给设计师的视觉注意力分析工具 · 本地 ViT 模型 · Chrome 扩展 + 网页上传双入口

一个自研的 AI 工具，把"我觉得这里抢眼"变成"数据说这里抢眼"。基于 Facebook DINO ViT 模型本地推理，所有计算在你电脑上完成，截图不离开本地。

---

## 为什么做这个

做 UI 设计的过程里，"用户第一眼会看到哪里"是一个无法靠自我说服的判断。商业工具（Attention Insight、Neurons）能给出漂亮的热力图，但都是付费 SaaS、依赖网络、分析结果不可控。

我想要一个可以装进自己工作流的工具——**本地推理、随时可用、能解释结果如何得出**。

---

## 功能

- **一键截图分析**：Chrome 扩展点击图标，自动截取当前网页 → 10–20 秒生成热力图
- **任意截图上传**：浏览器打开 `localhost:5005` 拖图分析竞品 / 设计稿
- **4 项客观指标**：
  - Top 3 注意力热点（九宫格分布 + 占比）
  - 注意力熵（视觉聚焦度）
  - 中央密度比（重心是否在视觉黄金区）
  - 边缘忽视度（角落信息是否被忽略）

---

## 技术架构

```
[Chrome 扩展 / 网页 UI]
       ↓ HTTP POST
[Flask 后端 · localhost:5005]
       ↓
[Facebook DINO ViT-B/16 推理]
       ↓
[Attention Rollout 算法]
       ↓
[热力图 + 4 指标 + 三联可视化]
```

**核心技术栈**：

- 视觉模型：Facebook DINO ViT-B/16（自监督训练，对 UI 元素结构敏感）
- 算法：Attention Rollout（多层注意力累乘）
- 后端：Flask + Flask-CORS
- 前端：Chrome Extension MV3 + 纯 HTML/CSS/JS
- 图像处理：PIL + OpenCV + SciPy

---

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/YOUR_USERNAME/attention-skill.git
cd attention-skill
```

### 2. 装依赖

**macOS / Linux**:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**Windows (PowerShell)**:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

首次安装会下载约 1GB 包（torch + transformers）。国内用户务必加上 `-i https://pypi.tuna.tsinghua.edu.cn/simple` 走清华源，否则会非常慢。

### 3. 启动后端

**macOS / Linux**:

```bash
python server.py
```

**Windows**:

直接双击项目根目录的 `start-windows.bat`，或者在 PowerShell 跑：

```powershell
python server.py
```

第一次运行会自动从 HuggingFace 下载 DINO 模型（约 330MB），耐心等几分钟。

启动成功后看到：

```
[server] 服务启动 → http://localhost:5005
 * Running on http://127.0.0.1:5005
```

### 4. 三种使用方式

**方式一：网页上传**

浏览器打开 `http://localhost:5005`，拖图上传即可。

**方式二：Chrome 扩展**

1. 打开 `chrome://extensions/`
2. 开启右上角 "开发者模式"
3. 点 "加载已解压的扩展程序"，选 `extension/` 文件夹
4. 工具栏会出现扩展图标，固定到工具栏

之后浏览任意网页时点击扩展图标 → "分析当前页面"即可。

**方式三：命令行**

```bash
python core.py 图片路径.png
```

---

## 日常启动速查

### macOS / Linux

```bash
cd ~/Documents/yaqigou-attention-skill
source venv/bin/activate
python server.py
```

### Windows

```powershell
cd $HOME\Documents\yaqigou-attention-skill
.\venv\Scripts\activate
python server.py
```

或者直接双击 `start-windows.bat`。

输出 `_attention.png` 文件 + 终端打印 4 个指标。

---

## 设计决策

写这个工具时遇到的几个关键判断：

### 1. 为什么不用 DeepGazeI 这种眼动模型

最初尝试过 DeepGaze 系列（专门为人眼注视点训练的模型）。问题是它训练数据是自然图像（人脸、动物、风景），**对 UI 元素几乎没有响应**——按钮、文字、卡片都不被识别为视觉重点。

### 2. 为什么换成 DINO

DINO 是 Facebook 的自监督视觉模型。它训练目标不是分类，而是"学到结构表达"——天然对图像边缘、显著物体敏感。在 UI 截图上的效果远好于 ImageNet 训练的 ViT。

### 3. 为什么算 4 个指标而不是只给热力图

热力图只能"看个大概"。真正驱动设计决策的是数字——"中央密度 0.5" 比 "热力图看起来重心偏离" 更有说服力。这也方便后续把指标喂给 LLM 生成可读评审报告。

---

## 项目结构

```
attention-skill/
├── core.py              核心：ViT 推理 + 4 指标 + 热力图渲染
├── server.py            Flask 后端
├── templates/
│   └── index.html       网页上传 UI
├── extension/           Chrome 扩展
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.css
│   ├── popup.js
│   └── icons/
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 后续计划

- **OCR 加权**：用 EasyOCR 检测文字区域，给文字密集区加权——让按钮、文字这类语义关键元素更容易被识别为热点
- **Claude API 集成**：让模型基于 4 个指标自动生成"设计评审建议"段落，从工具升级为助手
- **Figma 插件版**：绕过截图步骤直接读 Figma 文件，让分析嵌入设计稿本身

---

## License

MIT
