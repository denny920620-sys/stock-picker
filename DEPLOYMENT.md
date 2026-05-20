# 部署指南 - Streamlit Community Cloud

## 快速部署（5分钟）

### 1. 准备 GitHub 仓库

1. 在 GitHub 上创建一个新仓库（命名建议：`stock-picker` 或 `stock-analysis-system`）
2. 设置为 Public（公开，免费）或 Private（私有，需要付费）

### 2. 上传代码到 GitHub

在您的电脑上打开命令行/终端：

```bash
cd "D:\股票选股系统"

# 初始化 Git
git init

# 添加文件
git add .

# 提交
git config user.name "您的用户名"
git config user.email "您的邮箱"
git commit -m "Initial commit: 股票分析系统"

# 关联远程仓库
git remote add origin https://github.com/您的用户名/您的仓库名.git

# 推送到 GitHub
git branch -M main
git push -u origin main
```

### 3. 部署到 Streamlit Community Cloud

1. 访问：https://share.streamlit.io/
2. 使用您的 GitHub 账号登录
3. 点击 "New app"
4. 填写配置：
   - Repository: 选择您刚才推送的仓库
   - Branch: `main`
   - File path: `web_app.py`
5. 点击 "Deploy!"

### 4. 完成！

等待 1-2 分钟，您的应用就会在线上运行了！

---

## 项目结构要求

Streamlit Cloud 会自动识别以下结构：

```
your-repo/
├── web_app.py              # 必须在根目录
├── requirements.txt        # 依赖列表
├── .gitignore             # Git忽略文件
├── backend/               # 后端代码
│   ├── core/
│   └── ...
└── config/
```

---

## 常见问题

### Q: 应用无法启动？
A: 检查 requirements.txt 是否包含所有必要的依赖。

### Q: baostock 数据获取失败？
A: Streamlit Cloud 可以正常访问 baostock API，无需额外配置。

### Q: 如何更新应用？
A: 只需要推送到 GitHub，Streamlit Cloud 会自动重新部署！

```bash
git add .
git commit -m "更新内容描述"
git push
```

### Q: 数据能持久化保存吗？
A: Streamlit Cloud 不提供持久化存储，建议使用：
- 外部数据库（如 Supabase, Firebase）
- GitHub Gist
- 云存储（阿里云OSS等）

---

## 其他部署选项

如果您想使用其他平台，请参考：

- **阿里云/腾讯云**: 使用 Docker 或直接运行 Streamlit
- **Heroku**: 免费但有休眠限制
- **Railway**: 简单易用的 PaaS 平台
- **Vercel**: 主要用于前端，但也支持 Streamlit

---

## 升级建议

如需更多功能，可考虑：
- 添加用户认证（Streamlit authenticator）
- 集成云数据库
- 添加定时任务
- 接入微信/钉钉机器人推送
