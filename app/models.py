from sqlalchemy import Column, Integer, String, DateTime, Float, func
from sqlalchemy.orm import declarative_base


Base = declarative_base()


class JobListing(Base):
    __tablename__ = "job_listings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    company = Column(String, nullable=False)
    location = Column(String, nullable=True)
    salary_usd_min = Column(Float, nullable=True) 
    source_url = Column(String, unique=True, nullable=False)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now())
    raw_status = Column(String, nullable=True)

    def __repr__(self):
        return f"<JobListing(title='{self.title[:20]}...', company='{self.company}')>"

