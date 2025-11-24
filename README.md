# 🧬 智能基因功能解读器

一个专业的生物信息学分析工具，基于BLAST比对、功能域识别、通路富集分析和LLM技术，为基因序列提供全面的功能解读。

## ✨ 核心功能

### 1. 序列分析
- **FASTA格式解析**：支持标准FASTA格式（.fasta, .fa, .fas等）
- **序列类型自动识别**：准确区分DNA、RNA和蛋白质序列
- **序列统计**：
  - 核酸序列：GC含量计算（标准公式）、碱基组成分析
  - 蛋白质序列：氨基酸组成分析、理化性质分析（疏水性、亲水性、电荷、极性等）

### 2. BLAST比对
- **NCBI BLAST集成**：使用NCBI标准BLAST API进行序列比对
- **多程序支持**：自动选择blastp（蛋白质）或blastn（核酸）
- **结果解析**：提取E-value、相似度（Identity）、Bit Score等关键指标
- **匹配展示**：显示最佳匹配和所有显著匹配（E-value < 0.001）

### 3. 功能域识别
- **InterPro数据库查询**：通过UniProt ID查询真实功能域信息
- **可视化展示**：功能域位置分布图、详细信息列表
- **预测模式**：当无法获取UniProt ID时，提供基于序列特征的预测（明确标记）

### 4. 通路富集分析
- **KEGG通路分析**：基于基因ID查询KEGG通路信息
- **GO注释分析**：查询Gene Ontology（GO）注释（生物学过程、分子功能、细胞组分）
- **推测模式**：当无法获取基因ID时，提供基于序列特征的推测（明确标记）

### 5. 数据可视化
- **序列组成图表**：氨基酸/碱基组成饼图/柱状图
- **GC含量可视化**：核酸序列GC含量进度条
- **氨基酸性质分析**：疏水性、亲水性、电荷分布等统计卡片
- **功能域位置图**：序列条带图展示功能域分布

### 6. 智能报告生成
- **LLM驱动分析**：使用大语言模型生成专业的生物信息学分析报告
- **多提供商支持**：Hugging Face、DeepSeek、OpenAI兼容API
- **报告导出**：支持HTML和TXT格式导出

### 7. 数据存储
- **SQLite数据库**：本地存储分析历史
- **历史查询**：支持查看和检索历史分析记录

## 🛠️ 技术栈

### 后端
- **框架**：FastAPI（现代、快速的Python Web框架）
- **生物信息学库**：BioPython（标准生物信息学工具库）
- **数据库**：SQLite（轻量级本地数据库）
- **HTTP客户端**：requests、httpx

### 前端
- **技术**：纯HTML + JavaScript（无框架依赖）
- **可视化**：Chart.js（数据图表）
- **样式**：现代CSS（响应式设计）

### 外部服务
- **BLAST**：NCBI BLAST Web API
- **功能域**：InterPro数据库（EBI）
- **通路分析**：KEGG API、GO数据库（QuickGO）
- **LLM**：Hugging Face / DeepSeek / OpenAI兼容API

## 📋 系统要求

- **Python**：3.7 或更高版本
- **网络连接**：需要访问NCBI BLAST、InterPro、KEGG、GO和LLM API
- **浏览器**：Chrome、Firefox、Edge等现代浏览器
- **操作系统**：Windows、Linux、macOS

## 🚀 快速开始

### 步骤1：克隆项目

```bash
git clone <repository-url>
cd gene_insight
```

### 步骤2：安装Python依赖

进入后端目录：

```bash
cd backend
```

#### 安装BioPython（重要）

**Windows用户（推荐方法）**：

```bash
# 先升级pip和wheel
python -m pip install --upgrade pip wheel

# 方法1：使用预编译wheel包（最简单）
python -m pip install biopython

# 如果失败，尝试：
python -m pip install --only-binary :all: biopython

# 方法2：使用conda（如果已安装）
conda install -c conda-forge biopython
```

**Linux/Mac用户**：

```bash
pip install biopython
```

**验证安装**：

```bash
python -c "import Bio; print('Biopython版本:', Bio.__version__)"
```

#### 安装其他依赖

```bash
pip install -r requirements.txt
```

### 步骤3：配置环境变量

1. **复制环境变量文件**：

```bash
# Windows (PowerShell)
Copy-Item env.example .env

# Linux/Mac
cp env.example .env
```

2. **编辑 `.env` 文件，配置LLM提供商**：

#### 方式1：Hugging Face API（默认，免费）

```env
LLM_PROVIDER=huggingface
HF_API_TOKEN=your_huggingface_token_here
```

- 获取Token：https://huggingface.co/settings/tokens
- 免费额度：每月30,000次请求

#### 方式2：DeepSeek API（国内可访问）

     ```env
     LLM_PROVIDER=deepseek
     DEEPSEEK_API_KEY=your_deepseek_api_key_here
     ```

- 获取API密钥：https://platform.deepseek.com/api_keys
- 免费额度：1000万tokens（一次性）

#### 方式3：OpenAI兼容API（智谱AI、通义千问等）

     ```env
     LLM_PROVIDER=openai_compatible
     OPENAI_COMPATIBLE_API_KEY=your_api_key_here
     OPENAI_COMPATIBLE_API_URL=https://api.example.com/v1/chat/completions
     OPENAI_COMPATIBLE_MODEL=model_name
     ```

**推荐服务**：
- 智谱AI：https://open.bigmodel.cn/
- 通义千问：https://help.aliyun.com/zh/dashscope/

### 步骤4：启动后端服务

在 `backend` 目录下运行：

```bash
python app.py
```

或使用uvicorn（支持自动重载）：

```bash
uvicorn app:app --reload
```

后端服务默认运行在：`http://localhost:8000`

**验证服务**：访问 `http://localhost:8000/api/health` 检查服务状态

### 步骤5：启动前端

**方法1：直接打开HTML文件（最简单）**

用浏览器直接打开 `frontend/index.html`

**方法2：使用本地服务器（推荐）**

```bash
cd frontend
python -m http.server 3000
```

然后访问：`http://localhost:3000`

## 📖 使用指南

### 基本使用流程

1. **启动服务**
   - 确保后端服务已启动（步骤4）
   - 打开前端页面（步骤5）

2. **上传序列文件**
   - 准备FASTA格式文件（`.fasta`, `.fa`, `.fas`, `.fna`, `.faa`等）
   - 点击"选择文件"或拖拽文件到上传区域
   - 文件大小限制：10MB

3. **等待分析完成**
   - 系统会自动执行以下步骤：
     1. 解析序列
     2. 分析序列基本信息
     3. BLAST比对（30秒-2分钟）
     4. 功能域识别（仅蛋白质序列）
     5. 通路富集分析
     6. 生成智能报告
   - 页面会实时显示进度

4. **查看分析结果**
   - 序列基本信息：ID、类型、长度、组成统计
   - 数据可视化：组成图表、GC含量等
   - BLAST比对结果：最佳匹配、相似度、E-value
   - 功能域识别：功能域位置、描述
   - 通路分析：KEGG通路、GO注释
   - 智能报告：LLM生成的综合分析

5. **导出报告**
   - 点击"导出报告"按钮
   - 选择格式：HTML或TXT
   - 报告会自动下载

### 测试文件

项目根目录提供了多个测试文件：

**推荐测试文件**（BLAST匹配率高）：
- `test_blast_recommended.fasta` - ⭐ 首选（几乎100%匹配）
- `test_blast_guaranteed.fasta` - 高匹配概率
- `test_blast_very_common.fasta` - 常见序列

**其他测试文件**：
- `test_protein.fasta` - 蛋白质序列
- `test_dna.fasta` - DNA序列
- `test.fasta` - 简单测试

**使用测试文件验证**：
1. 使用 `test_blast_recommended.fasta` 验证BLAST功能
2. 如果该文件也无法匹配，检查网络连接和SSL证书

## ⚠️ 重要说明

### 真实结果 vs 预测/推测结果

项目会生成两种类型的结果：

#### ✅ 真实结果（来自专业数据库）
- **BLAST比对**：来自NCBI数据库的真实序列比对
- **功能域识别**：通过UniProt ID从InterPro数据库查询的真实功能域
- **通路分析**：通过基因ID从KEGG和GO数据库查询的真实通路信息

#### ⚠️ 预测/推测结果（明确标记）
- **功能域预测**：当无法获取UniProt ID时，基于序列长度和组成的预测
  - 标记：`is_predicted: True`
  - 说明：这是预测结果，非真实功能域识别
- **通路推测**：当无法获取基因ID时，基于序列类型和长度的推测
  - 标记：`is_predicted: True`
  - 说明：这是推测结果，非真实通路分析

**所有预测/推测结果都会明确标记，不会误导用户。**

## 🔬 生物信息学标准

项目严格遵循生物信息学标准和最佳实践：

- ✅ **序列类型检测**：使用多重判断标准，准确区分DNA/RNA/蛋白质
- ✅ **GC含量计算**：使用标准公式 `GC% = (G + C) / (A + T + G + C) × 100%`
- ✅ **氨基酸分类**：基于Kyte-Doolittle疏水性指数标准
- ✅ **BLAST比对**：使用NCBI标准API，E-value阈值0.001
- ✅ **相似度计算**：正确处理gap字符，使用标准Identity公式
- ✅ **数据库查询**：使用InterPro、KEGG、GO等权威数据库

## 📁 项目结构

```
gene_insight/
├── backend/                    # 后端代码
│   ├── app.py                  # FastAPI应用入口
│   ├── models/                  # 数据模型
│   │   ├── __init__.py
│   │   └── database.py         # SQLite数据库操作
│   ├── services/                # 业务逻辑服务
│   │   ├── __init__.py
│   │   ├── sequence_parser.py  # FASTA序列解析
│   │   ├── biopython_service.py # 序列分析（GC含量、氨基酸组成等）
│   │   ├── blast_service.py    # BLAST比对服务
│   │   ├── domain_service.py   # 功能域识别服务
│   │   ├── pathway_service.py # 通路富集分析服务
│   │   ├── llm_service.py     # LLM服务（多提供商支持）
│   │   ├── report_generator.py # 报告生成服务
│   │   └── export_service.py  # 报告导出服务
│   ├── utils/                  # 工具函数
│   │   ├── __init__.py
│   │   └── helpers.py          # 辅助函数
│   ├── requirements.txt        # Python依赖
│   ├── env.example             # 环境变量示例
│   └── .env                    # 环境变量配置（需自行创建）
├── frontend/                    # 前端代码
│   ├── index.html              # 前端页面
│   ├── app.js                  # JavaScript逻辑
│   └── style.css               # 样式文件
├── test_*.fasta                # 测试文件
└── README.md                   # 项目说明文档
```

## 🔧 API接口

### 健康检查
```
GET /api/health
```

### 序列分析
```
POST /api/analyze
Content-Type: multipart/form-data
Body: file (FASTA文件)
Response: SSE流式响应（Server-Sent Events）
```

### 分析历史
```
GET /api/history?limit=10
```

### 获取分析结果
```
GET /api/analysis/{record_id}
```

### 导出报告
```
POST /api/export
Content-Type: application/json
Body: {
    "result": {...},
    "format": "html" | "txt"
}
```

## ❓ 常见问题

### 安装问题

**Q: 安装biopython时出现 "Microsoft Visual C++ 14.0 or greater is required" 错误？**

A: 这是Windows常见问题，按以下顺序尝试：
1. 使用预编译wheel包：`pip install --only-binary :all: biopython`
2. 使用conda安装：`conda install -c conda-forge biopython`
3. 安装Microsoft C++ Build Tools

**Q: pip命令找不到？**

A: 尝试：
- Windows: `py -m pip install biopython`
- Linux/Mac: `python3 -m pip install biopython`

### BLAST比对问题

**Q: BLAST比对失败或超时？**

A: 
- 检查网络连接（需要访问NCBI服务器）
- NCBI BLAST有速率限制，请稍后重试
- 序列过长（>100,000）可能导致超时
- 尝试使用较短的序列测试

**Q: BLAST比对未找到匹配？**

A:
- 这是正常情况，可能序列太新或太短
- 使用 `test_blast_recommended.fasta` 验证BLAST功能是否正常
- 如果测试文件也无法匹配，检查网络和SSL证书

### LLM API问题

**Q: Hugging Face API调用失败？**

A:
- 检查 `.env` 文件中的 `HF_API_TOKEN` 是否正确
- 确认账户有可用额度（免费账户每月30,000次）
- 查看后端日志了解详细错误
- 考虑切换到DeepSeek API

**Q: DeepSeek API返回"余额不足"？**

A:
- 免费额度（1000万tokens）用完后需要充值
- 登录 https://platform.deepseek.com/ 检查余额
- 或切换到Hugging Face API

**Q: 生成的报告看起来不像AI生成的？**

A:
- 如果LLM API调用失败，系统会使用基础模板报告
- 检查后端日志中的 `LLM生成报告失败` 警告
- 确认API密钥有效且有可用额度
- 真正的AI报告会有详细、连贯的分析内容

### 功能域和通路分析问题

**Q: 功能域识别显示"预测结果"？**

A:
- 这是正常的，当BLAST结果中无法提取UniProt ID时，会使用预测方法
- 预测结果明确标记为 `is_predicted: True`
- 要获取真实功能域，需要BLAST比对成功并包含UniProt ID

**Q: 通路分析显示"推测结果"？**

A:
- 这是正常的，当无法从BLAST结果提取基因ID时，会使用推测方法
- 推测结果明确标记为 `is_predicted: True`
- 要获取真实通路，需要BLAST比对成功并包含可识别的基因ID

### 其他问题

**Q: 前端无法连接到后端？**

A:
- 确认后端服务已启动（检查终端输出）
- 确认前端代码中的API地址正确（默认：`http://localhost:8000`）
- 检查防火墙设置

**Q: 如何检查服务状态？**

A:
- 访问 `http://localhost:8000/api/health`
- 查看后端终端日志
- 检查浏览器控制台错误信息

## 📝 注意事项

### 网络要求
- 需要稳定的网络连接访问NCBI BLAST、InterPro、KEGG、GO和LLM API
- 某些服务可能需要科学上网（如Hugging Face）

### API限制
- **Hugging Face**：免费账户每月30,000次请求
- **DeepSeek**：1000万tokens免费额度（一次性）
- **NCBI BLAST**：有速率限制，请避免频繁请求

### 处理时间
- BLAST比对：30秒-2分钟（取决于序列长度和网络速度）
- 功能域识别：5-10秒
- 通路分析：5-10秒
- LLM报告生成：10-30秒

### 数据存储
- 分析结果存储在SQLite数据库中（`backend/gene_insight.db`）
- 可以查看历史分析记录
- 数据库文件可以备份和迁移

## 🎓 学术使用

本项目严格遵循生物信息学标准，适合用于：
- 生物信息学课程作业
- 科研项目辅助分析
- 教学演示

**重要提示**：
- 所有计算结果使用标准生物信息学公式
- 真实结果来自权威数据库（NCBI、InterPro、KEGG、GO）
- 预测/推测结果明确标记，不会误导
- 建议在学术报告中明确说明结果来源

## 📄 许可证

MIT License

## 🙏 致谢

- BioPython：生物信息学标准库
- NCBI BLAST：序列比对服务
- InterPro：功能域数据库
- KEGG：通路数据库
- GO：基因本体数据库
- FastAPI：现代Python Web框架

---

**如有问题或建议，欢迎提交Issue或Pull Request！**
