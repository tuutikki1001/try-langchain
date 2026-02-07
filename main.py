from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from redis import Redis
from langserve import (
    add_routes,
)  # Register the routes on the given FastAPI app or APIRouter
import helpers
import decouple

API_KEY_HEADER_NAME = "X-API-KEY"
API_ACCESS_USER = decouple.config("API_ACCESS_USER")
API_ACCESS_KEY = decouple.config("API_ACCESS_KEY")

app = FastAPI()
redis_client = Redis.from_url(decouple.config("REDIS_URL"))


@app.middleware("http")  # 中间件函数，在每个请求前后执行
async def rate_limit_middleware(request: Request, call_next):
    """简单的速率限制中间件，在10秒内限制最多5次访问。"""
    # before request processing
    rate_limit = 5
    rate_window = 10  # seconds
    api_key = request.headers.get(API_KEY_HEADER_NAME)
    if api_key is None:
        return JSONResponse(
            status_code=401,
            content={"message": "API key missing."},
        )
    if api_key != API_ACCESS_KEY:
        return JSONResponse(
            status_code=401,
            content={"message": "Invalid API key."},
        )

    rate_limit_key = f"rate_limit:{API_ACCESS_USER}"
    rl_current_val = redis_client.get(rate_limit_key)

    if rl_current_val is None:
        redis_client.set(rate_limit_key, 0, ex=rate_window)  # ex 单位为秒
    redis_client.incr(rate_limit_key)

    final_val = redis_client.get(rate_limit_key)
    do_rate_limiting = False
    try:
        do_rate_limiting = int(final_val) > rate_limit
    except:
        pass
    if do_rate_limiting:
        return JSONResponse(
            status_code=429,
            content={"message": "Rate limit exceeded."},
        )

    access_count_key = f"access_count:{API_ACCESS_USER}"
    ac_current_val = redis_client.get(access_count_key)
    if ac_current_val is None:
        redis_client.set(access_count_key, 0)

    redis_client.incr(access_count_key)

    response = await call_next(request)
    # after request processing
    return response


@app.get("/")
def home():
    return {
        "message": "Hello, World!",
    }


chain = helpers.get_chain()

add_routes(
    app, runnable=chain, path="/chain"
)  # 将 chain 注册到 FastAPI 应用的 "/chain" 路径上，使得当客户端发送请求到 "/chain" 时，链条会被执行并返回结果。
# 子路由包括：
# /chain/playground
# /chain/invoke/
# /chain/stream 流式响应
# /chain/batch


if __name__ == "__main__":
    import uvicorn  # uvicorn 是一个用于运行 FastAPI 应用的 ASGI 服务器，支持异步处理请求，适合生产环境使用。

    uvicorn.run(app, host="localhost", port=8100)
