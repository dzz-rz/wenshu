from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
import uvicorn
from clients.mysql import meta_mysql_client, dw_mysql_client
from clients.es import es_client
from clients.qdrant import qdrant_client
from api.agent_router import router as agent_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await qdrant_client.close()
    await es_client.close()
    await meta_mysql_client.close()
    await dw_mysql_client.close()


app = FastAPI(lifespan=lifespan)
app.include_router(agent_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# if __name__ == "main":
#     uvicorn.run("main:app", reload=True)
