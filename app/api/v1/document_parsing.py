import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel

from app.dependencies.auth import get_current_user
from app.document_parsing.service import document_parsing_service
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser

# 这段代码定义了一个 POST /documents/parse 接口。
# 接口接收上传文件和租户标识，获取当前登录用户，将文件保存到 data/uploaded_docs，再调用文档解析服务。最后，它把解析结果转换为 Pydantic 响应模型，并包装在统一的 ApiResponse 中返回。
# 创建 FastAPI 路由器，用于注册文档解析接口。
router = APIRouter()

# 上传文件的保存目录；目录不存在时自动创建。
UPLOAD_DIR = Path("data/uploaded_docs")
UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


class ParsedElementResponse(BaseModel):
    """单个解析元素的 API 响应结构。"""

    element_id: str
    type: str
    content: str
    page_number: int | None = None
    order_index: int
    metadata: dict


class ParsedDocumentResponse(BaseModel):
    """完整文档解析结果的 API 响应结构。"""

    document_id: str
    title: str
    source_path: str
    file_name: str
    file_type: str
    text: str
    status: str
    metadata: dict
    errors: list[str]
    elements: list[ParsedElementResponse]


@router.post(
    "/documents/parse",
    response_model=ApiResponse[ParsedDocumentResponse],
)
async def parse_document(
    file: UploadFile = File(...),  # 接收上传的文件
    tenant_id: str = "tenant_001",  # 租户标识，默认为 tenant_001
    current_user: CurrentUser = Depends(get_current_user),  # 获取当前登录用户
) -> ApiResponse[ParsedDocumentResponse]:
    """接收上传文件，保存到本地后调用文档解析服务。"""

    # 取出文件名部分，避免将上传文件名中的目录路径拼入保存路径。
    safe_file_name = Path(file.filename or "uploaded_file").name
    target_path = UPLOAD_DIR / safe_file_name

    # 将上传文件内容复制到目标文件。
    with target_path.open("wb") as buffer:
        shutil.copyfileobj(
            file.file,
            buffer,
        )

    # 调用文档解析服务，并记录租户和当前用户信息。
    result = document_parsing_service.parse_file(
        target_path,
        tenant_id=tenant_id,
        created_by=current_user.user_id,
    )

    # 将内部解析结果转换为 API 响应模型。
    response = ParsedDocumentResponse(
        document_id=result.document_id,
        title=result.title,
        source_path=result.source_path,
        file_name=result.file_name,
        file_type=result.file_type,
        text=result.text,
        status=result.status.value,  # 将枚举状态转换为字符串
        metadata=result.metadata,
        errors=result.errors,
        elements=[
            ParsedElementResponse(
                element_id=element.element_id,
                type=element.type.value,  # 将元素类型枚举转换为字符串
                content=element.content,
                page_number=element.page_number,
                order_index=element.order_index,
                metadata=element.metadata,
            )
            for element in result.elements
        ],
    )

    # 用统一的 ApiResponse 结构包装并返回解析结果。
    return ApiResponse[ParsedDocumentResponse](
        data=response
    )