
from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import BusinessGlossaryTerm, Tag, User
from app.models.enums import GlossaryStatus, UserRole

logger = get_logger(__name__)

def seed() -> None:
    setup_logging()
    settings = get_settings()
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == settings.seed_admin_email.lower()).first()
        if admin is None:
            admin = User(
                email=settings.seed_admin_email.lower(),
                password_hash=hash_password(settings.seed_admin_password),
                full_name=settings.seed_admin_name,
                role=UserRole.ADMIN.value,
                is_active=True,
            )
            db.add(admin)
            logger.info("seeded_admin", email=settings.seed_admin_email)
        else:
            logger.info("admin_exists", email=settings.seed_admin_email)

        default_tags = [
            ("PII", "Personally identifiable information", "SENSITIVITY"),
            ("FINANCIAL", "Financial domain data", "DOMAIN"),
            ("REFERENCE", "Reference / lookup data", "DOMAIN"),
            ("CRITICAL", "Business-critical asset", "CRITICALITY"),
        ]
        for name, desc, tag_type in default_tags:
            if db.query(Tag).filter(Tag.name == name).first() is None:
                db.add(Tag(name=name, description=desc, tag_type=tag_type))

        glossary = [
            ("Passenger", "A person registered to use public transport services."),
            ("Fare Product", "A purchasable product defining ride entitlement."),
            ("Order", "A customer purchase of one or more products."),
            ("IBAN", "International Bank Account Number used for payments."),
        ]
        for name, definition in glossary:
            if (
                db.query(BusinessGlossaryTerm).filter(BusinessGlossaryTerm.name == name).first()
                is None
            ):
                db.add(
                    BusinessGlossaryTerm(
                        name=name,
                        definition=definition,
                        owner="Data Steward Team",
                        status=GlossaryStatus.APPROVED.value,
                    )
                )

        db.commit()
        logger.info("seed_completed")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
