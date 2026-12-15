接收 {query} 和 {metric_infos} metric_infos 结构是 
    id: str
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]

根据query中从metric_infos找出满足条件的值，
最后返回  [{id: str
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]}]