# DOC2MD

免费的文档转 Markdown 在线工具，基于 [Microsoft MarkItDown](https://github.com/microsoft/markitdown) 引擎构建。支持 PDF、Word、Excel、PPT 等多种格式。

## 特性

- **多格式支持** — PDF、DOCX、XLSX、XLS、PPTX、EPUB、TXT、CSV、HTML、JSON、Markdown 等
- **精准转换** — 基于 Microsoft MarkItDown 引擎，保留标题层级、表格、列表等文档结构
- **极速处理** — 毫秒级转换，无需排队等待
- **隐私安全** — 文件在内存中处理，转换后立即销毁，不存储任何用户数据
- **多语言支持** — 中文、English、日本語、한국어、Русский，自动识别浏览器语言
- **完全免费** — 无需注册，无使用限制，无水印
- **Docker 一键部署** — 支持 Docker / docker-compose 快速启动
- **RESTful API** — 提供标准化 API 接口，便于集成
- **SEO 友好** — 完整的 meta 标签、hreflang 和结构化数据

## 快速开始

### Docker 部署（推荐）

```bash
docker run -d -p 8000:8000 --name doc2md hmilyld/doc2md:latest
```

### Docker Compose 部署

```bash
git clone https://github.com/hmilyld/doc2md.git
cd doc2md
docker-compose up -d
```

### 本地开发

```bash
pip install -r requirements.txt
python -m app.main
# 或
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000

## 支持格式

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| PDF | `.pdf` | PDF 文档 |
| Word | `.docx` | Microsoft Word 文档 |
| Excel | `.xlsx`, `.xls` | Microsoft Excel 电子表格 |
| PowerPoint | `.pptx` | Microsoft PowerPoint 演示文稿 |
| EPUB | `.epub` | 电子书格式 |
| 文本 | `.txt`, `.csv` | 纯文本和 CSV |
| HTML | `.html`, `.htm` | 网页文件 |
| JSON | `.json`, `.jsonl` | JSON 数据文件 |
| Markdown | `.md`, `.markdown` | Markdown 文档 |

## API 接口

### 转换文档

```bash
curl -X POST http://localhost:8000/api/convert \
  -F "file=@document.docx"
```

**响应:**

```json
{
    "filename": "document.docx",
    "markdown": "# Title\n\nContent here...",
    "char_count": 1234
}
```

### 健康检查

```bash
curl http://localhost:8000/api/health
# {"status": "ok"}
```

### 多语言

通过 URL 参数切换语言：

```
https://doc2md.hmilyld.com/?lang=en   # English
https://doc2md.hmilyld.com/?lang=ja   # 日本語
https://doc2md.hmilyld.com/?lang=ko   # 한국어
https://doc2md.hmilyld.com/?lang=ru   # Русский
```

## Docker Hub 发布

```bash
# 构建并推送 latest 标签
./publish.sh

# 构建并推送指定版本
./publish.sh v1.0.0
```

## 项目结构

```
doc2md/
├── app/
│   ├── main.py              # FastAPI 后端
│   └── static/
│       └── index.html        # 前端页面（多语言、Vercel Geist 设计系统）
├── Dockerfile                # 多阶段构建
├── docker-compose.yml        # Compose 配置
├── requirements.txt          # Python 依赖
├── publish.sh                # Docker Hub 发布脚本
└── README.md
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.11 + FastAPI + Uvicorn |
| 转换引擎 | Microsoft MarkItDown |
| 前端 | 原生 HTML/CSS/JS（Vercel Geist 设计系统） |
| 国际化 | 内联翻译字典 + data-i18n 属性 |
| 容器化 | Docker 多阶段构建 |
| 部署 | Docker / Docker Compose |

## License

MIT License
