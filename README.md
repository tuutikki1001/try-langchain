技术栈：
- FastAPI + uvicorn 接口服务
- langchain: 构建chain
- langserve: 注册chain到 FastAPI应用的路由上
- qdrant:v1.16.3 向量数据库
- redis: 速率限制

使用方式：
1. 安装python依赖
2. rav run docker_up 启动应用
