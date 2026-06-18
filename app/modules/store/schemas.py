# Landing Pages Schemas
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SlugCheckRequest(BaseModel):
    slug: str = Field(..., min_length=1, max_length=255)


class SlugCheckResponse(BaseModel):
    available: bool
    slug: str
    suggestion: Optional[str] = None


class LandingPageCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=255)

    seo_title_ar: Optional[str] = None
    seo_title_en: Optional[str] = None
    seo_desc_ar: Optional[str] = None
    seo_desc_en: Optional[str] = None

    product_id: Optional[str] = None
    product_name: Optional[str] = None

    template_id: Optional[int] = None
    template_name: Optional[str] = None

    content: Optional[dict] = None

    status: str = "draft"  # draft or published


class LandingPageUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None

    seo_title_ar: Optional[str] = None
    seo_title_en: Optional[str] = None
    seo_desc_ar: Optional[str] = None
    seo_desc_en: Optional[str] = None

    product_id: Optional[str] = None
    product_name: Optional[str] = None

    template_id: Optional[int] = None
    template_name: Optional[str] = None

    content: Optional[dict] = None
    status: Optional[str] = None


class LandingPageResponse(BaseModel):
    id: int
    title: str
    slug: str
    seo_title_ar: Optional[str] = None
    seo_title_en: Optional[str] = None
    seo_desc_ar: Optional[str] = None
    seo_desc_en: Optional[str] = None
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    template_id: Optional[int] = None
    template_name: Optional[str] = None
    content: Optional[dict] = None
    status: str
    published_at: Optional[datetime] = None
    views_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TemplateUploadResponse(BaseModel):
    success: bool
    template_id: Optional[int] = None
    message: str


# --- CMS Schemas ---

class StaticPageBase(BaseModel):
    title_ar: str
    title_en: Optional[str] = None
    slug: str
    content_ar: str
    content_en: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    is_active: bool = True
    custom_fields: Optional[dict] = None

class StaticPageCreate(StaticPageBase):
    pass

class StaticPageUpdate(BaseModel):
    title_ar: Optional[str] = None
    title_en: Optional[str] = None
    slug: Optional[str] = None
    content_ar: Optional[str] = None
    content_en: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    is_active: Optional[bool] = None
    custom_fields: Optional[dict] = None

class StaticPageResponse(StaticPageBase):
    id: int
    created_at: datetime
    updated_at: datetime
    views_count: int = 0

    class Config:
        from_attributes = True

# --- FAQ Schemas ---

class FAQBase(BaseModel):
    question_ar: str = Field(..., min_length=1, max_length=500)
    question_en: Optional[str] = None
    answer_ar: str
    answer_en: Optional[str] = None
    is_active: bool = True
    sort_order: int = 0

class FAQCreate(FAQBase):
    pass

class FAQUpdate(BaseModel):
    question_ar: Optional[str] = None
    question_en: Optional[str] = None
    answer_ar: Optional[str] = None
    answer_en: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None

class FAQResponse(FAQBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class FAQReorderItem(BaseModel):
    id: int
    sort_order: int

class FAQReorderRequest(BaseModel):
    items: list[FAQReorderItem]
class StaticPageUpdate(BaseModel):
    title_ar: Optional[str] = None
    title_en: Optional[str] = None
    slug: Optional[str] = None
    content_ar: Optional[str] = None
    content_en: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    is_active: Optional[bool] = None
    custom_fields: Optional[dict] = None

class StaticPageResponse(StaticPageBase):
    id: int
    views_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
