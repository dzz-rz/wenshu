from contextlib import asynccontextmanager

from fastapi import FastAPI

from conf.config import load_config_async

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     app.state.config = await load_config_async()
#     yield


# app = FastAPI(lifespan=lifespan)
