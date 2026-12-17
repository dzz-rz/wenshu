from pydantic import BaseModel


class ApiSqlSchema(BaseModel):
    query: str
