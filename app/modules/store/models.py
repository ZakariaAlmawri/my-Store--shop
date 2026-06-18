# Landing Pages Models
from typing import Optional
from enum import Enum as PyEnum
from sqlalchemy import String, Integer, Float, Boolean, DateTime, Enum, JSON, Text, Column
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from app.core.models import TimeStampedModel


class LandingPageStatus(str, PyEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class TemplatePricing(str, PyEnum):
    FREE = "free"
    PAID = "paid"


class LandingTemplate(TimeStampedModel):
    """Pre-built or custom-uploaded landing page templates."""
    __tablename__ = "landing_templates"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name_ar: Mapped[str] = mapped_column(String(150))
    name_en: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    pricing: Mapped[TemplatePricing] = mapped_column(
        Enum(TemplatePricing), default=TemplatePricing.FREE
    )
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    category: Mapped[str] = mapped_column(String(50), default="general")
    thumbnail_gradient: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # The skeleton HTML structure of the template
    html_skeleton: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Default content values (JSON) that can be overridden per page
    default_content: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    installs: Mapped[int] = mapped_column(Integer, default=0)
    rating: Mapped[float] = mapped_column(Float, default=0.0)


class LandingPage(TimeStampedModel):
    """Merchant-created landing pages."""
    __tablename__ = "landing_pages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Basic info
    title: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    # SEO fields
    seo_title_ar: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    seo_title_en: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    seo_desc_ar: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    seo_desc_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Linked product (optional — may promote a specific product)
    product_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    product_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Template reference
    template_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    template_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    # Customized content (JSON — overridden fields from template defaults)
    content: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Status
    status: Mapped[LandingPageStatus] = mapped_column(
        Enum(LandingPageStatus), default=LandingPageStatus.DRAFT
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Analytics
    views_count: Mapped[int] = mapped_column(Integer, default=0)

class StaticPage(TimeStampedModel):
    """CMS Static Pages (About Us, Privacy Policy, etc.)"""
    __tablename__ = "static_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title_ar: Mapped[str] = mapped_column(String(200))
    title_en: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    content_ar: Mapped[str] = mapped_column(Text) 
    content_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # SEO
    meta_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    views_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class FAQ(TimeStampedModel):
    """Frequently Asked Questions"""
    __tablename__ = "faqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    question_ar: Mapped[str] = mapped_column(String(500))
    question_en: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    answer_ar: Mapped[str] = mapped_column(Text)
    answer_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    meta_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    views_count: Mapped[int] = mapped_column(Integer, default=0)
