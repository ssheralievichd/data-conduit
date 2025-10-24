import pandas as pd
import requests
import logging
from time import sleep
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import celery_app
from app.config import settings
from app.models import JobListing, Base


engine = create_engine(settings.DATABASE_URL)
Session = sessionmaker(bind=engine)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('ETL_Worker')



def extract_data(api_url: str) -> list[dict]:
    logger.info(f"Extracting data from {api_url}...")

    for attempt in range(3):
        try:
            # Mock API response for illustration
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()

            # Simple simulation of job data
            data = response.json().get('jobs', [])
            logger.info(f"Successfully extracted {len(data)} records.")
            return data
        except requests.RequestException as e:
            logger.warning(f"Extraction failed on attempt {attempt+1}: {e}")
            sleep(5)
    raise Exception("Failed to extract data after multiple retries.")



def transform_data(raw_data: list[dict]) -> pd.DataFrame:
    """Cleans, normalizes, and filters the raw job data using Pandas."""
    if not raw_data:
        return pd.DataFrame()

    df = pd.DataFrame(raw_data)
    logger.info("Starting data transformation...")

    # 1. Cleaning: Drop rows with critical missing values
    df = df.dropna(subset=['title', 'company', 'source_url'])

    # 2. Normalization: Convert salary to a consistent minimum USD float
    # Assuming 'salary' is a string like "$80k - $120k"
    def normalize_salary(salary_str):
        try:
            # Simple logic to grab the min value (e.g., "80" from "$80k - $120k")
            return float(salary_str.split('-')[0].replace('$', '').replace('k', '000').strip())
        except:
            return None

    df['salary_usd_min'] = df['salary'].apply(normalize_salary)
    df = df.drop(columns=['salary']) # Remove raw salary column

    # 3. Validation/Filtering: Only keep jobs with a defined minimum salary
    df = df.dropna(subset=['salary_usd_min'])

    logger.info(f"Transformation complete. {len(df)} records ready for loading.")
    return df


def load_data(df: pd.DataFrame):
    """Loads the transformed DataFrame into the PostgreSQL database."""
    if df.empty:
        logger.info("No data to load. Exiting loader.")
        return

    session = Session()
    records_to_add = []

    for index, row in df.iterrows():
        # before insertion to prevent failure (or use upsert/merge logic)
        exists = session.query(JobListing).filter(JobListing.source_url == row['source_url']).first()

        if not exists:
            records_to_add.append(JobListing(
                title=row['title'],
                company=row['company'],
                location=row['location'],
                salary_usd_min=row['salary_usd_min'],
                source_url=row['source_url'],
                raw_status='New'
            ))

    if records_to_add:
        session.bulk_save_objects(records_to_add)
        session.commit()
        logger.info(f"Successfully loaded {len(records_to_add)} new records.")
    else:
        logger.info("No new unique records found to load.")

    session.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jobs(self):
    """The main ETL process triggered by Celery Beat."""
    API_ENDPOINT = "https://mock-job-api.com/v1/jobs" # Placeholder

    try:
        # 1. E (Extract)
        raw_data = extract_data(API_ENDPOINT)
        # 2. T (Transform)
        df = transform_data(raw_data)
        # 3. L (Load)
        load_data(df)

        return {"status": "SUCCESS", "records_loaded": len(df)}
    except Exception as exc:
        logger.error(f"ETL Task failed: {exc}", exc_info=True)
        raise self.retry(exc=exc)

