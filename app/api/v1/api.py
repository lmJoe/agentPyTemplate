from fastapi import APIRouter, Depends
from app.api.v1.chat import router as chat_router
from app.api.v1.health import router as health_router
from app.api.v1.conversations import router as conversation_router
from app.api.v1.rag import router as rag_router
from app.api.v1.models import router as models_router
from app.api.v1.agents import router as agents_router
from app.api.v1.langchain_tools import router as langchain_tools_router
from app.api.v1.langchain_agents import router as langchain_agents_router
from app.api.v1.langchain_agent_rag import router as langchain_agent_rag_router
from app.api.v1.langchain_rag import router as langchain_rag_router
from app.api.v1.langgraph_persistence import router as langgraph_persistence_router
from app.api.v1.langgraph_hitl import router as langgraph_hitl_router
from app.api.v1.langgraph_memory import router as langgraph_memory_router
from app.api.v1.langgraph_multi_agent import router as langgraph_multi_agent_router
from app.api.v1.langgraph_ecommerce_agent import router as ecommerce_agent_router
from app.api.v1.document_parsing import router as document_parsing_router
from app.api.v1.document_chunking import router as document_chunking_router
from app.api.v1.vector_knowledge import router as vector_knowledge_router
from app.api.v1.advanced_retrieval import router as advanced_retrieval_router
from app.api.v1.rag_evaluation import router as rag_evaluation_router
from app.api.v1.enterprise_kb import router as enterprise_kb_router
from app.api.v1.mcp_intro import router as mcp_intro_router
from app.api.v1.mcp_server_dev import router as mcp_server_dev_router
from app.api.v1.agent_mcp import router as agent_mcp_router
from app.api.v1.multi_agent_intro import router as multi_agent_intro_router
from app.api.v1.multi_agent_patterns import router as multi_agent_patterns_router
from app.api.v1.data_analysis_multi_agent import router as data_analysis_multi_agent_router
from app.api.v1.ai_permissions import router as ai_permissions_router



from app.dependencies.auth import verfy_api_key

from app.core.constants import ApiTag
from app.api.v1.langchain_structured_outputs import (
    router as langchain_structured_outputs_router,
)




# 统一聚合 v1 版本下所有 router
# main.py 只需要注册一次： app.include_router(api_router, prefix=settings.api_v1_prefix)
# main.py 更干净
# v1 路由集中管理
# 方便以后新增 v2
# 模块边界更清楚


api_router = APIRouter()

# dependencies=[Depends(verfy_api_key)] 给 chat_router 中的所有接口统一添加“验证 API Key”的前置依赖
api_router.include_router(chat_router, tags=[ApiTag.CHAT], dependencies=[Depends(verfy_api_key)])
api_router.include_router(health_router, tags=[ApiTag.HEALTH])
api_router.include_router(conversation_router, tags=[ApiTag.CONVERSATIONS], dependencies=[Depends(verfy_api_key)])
api_router.include_router(rag_router, tags=[ApiTag.RAG], dependencies=[Depends(verfy_api_key)])
api_router.include_router(models_router, tags=[ApiTag.MODELS])
api_router.include_router(agents_router, tags=[ApiTag.AGENTS],dependencies=[Depends(verfy_api_key)])


api_router.include_router(
    ai_permissions_router,
    tags=["AI Permissions"],
)


api_router.include_router(
    data_analysis_multi_agent_router,
    tags=["Data Analysis Multi-Agent"],
)

api_router.include_router(
    multi_agent_patterns_router,
    tags=["Multi-Agent Patterns"],
)

api_router.include_router(
    multi_agent_intro_router,
    tags=["Multi-Agent Intro"],
)

api_router.include_router(
    agent_mcp_router,
    tags=["Agent MCP"],
)

api_router.include_router(
    mcp_server_dev_router,
    tags=["MCP Server Dev"],
)


api_router.include_router(
    mcp_intro_router,
    tags=["MCP Intro"],
)

api_router.include_router(
    enterprise_kb_router,
    tags=["Enterprise Knowledge Base"],
)


api_router.include_router(
    rag_evaluation_router,
    tags=["RAG Evaluation"],
)


api_router.include_router(
    advanced_retrieval_router,
    tags=["Advanced Retrieval"],
)


api_router.include_router(
    vector_knowledge_router,
    tags=["Vector Knowledge"],
)


api_router.include_router(
    document_chunking_router,
    tags=["Document Chunking"],
)


api_router.include_router(
    document_parsing_router,
    tags=["Document Parsing"],
)

api_router.include_router(
    langgraph_multi_agent_router,
    tags=["LangGraph Multi-Agent"],
)

api_router.include_router(
    ecommerce_agent_router,
    tags=["Project 2 - LangGraph Ecommerce Agent"],
)

api_router.include_router(
    langgraph_memory_router,
    tags=["LangGraph Memory"],
)

api_router.include_router(
    langgraph_hitl_router,
    tags=["LangGraph HITL"],
)

api_router.include_router(
    langgraph_persistence_router,
    tags=["LangGraph Persistence"],
)

api_router.include_router(
    langchain_agent_rag_router,
    tags=["LangChain Agent RAG"],
)

api_router.include_router(
    langchain_agents_router,
    tags=["LangChain Agents"],
)
# 包含 LangChain 结构化输出路由
api_router.include_router(
    langchain_structured_outputs_router,
    tags=["LangChain Structured Outputs"],
)

api_router.include_router(
    langchain_tools_router,
    tags=["LangChain Tools"],
)

api_router.include_router(
    langchain_rag_router,
    tags=["LangChain RAG"],
)