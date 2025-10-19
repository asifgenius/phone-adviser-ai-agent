import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, create_tables
from app.models import SamsungPhone as Phone
from app.scraper.gsmarena_scraper import GSMArenaPhoneScraper
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def populate_database():
    logger.info("Starting database population...")
    
    create_tables()
    
    scraper = GSMArenaPhoneScraper(delay=1.0)
    
    db: Session = SessionLocal()
    
    try:
        existing_count = db.query(Phone).count()
        logger.info(f"Found {existing_count} existing phones in database")
        
        if existing_count >= 20:
            logger.info("Database already has sufficient phone data. Skipping scrape.")
            return
        
        if existing_count > 0:
            logger.info("Clearing existing phone data for fresh populate...")
            db.query(Phone).delete()
            db.commit()
        
        logger.info("Attempting to scrape real Samsung phone data from GSMArena...")
        phones_data = scraper.scrape_samsung_phones(max_phones=30)
        
        if not phones_data or len(phones_data) < 10:
            logger.warning("Real scraping failed or insufficient data. Using sample data...")
            phones_data = scraper.get_sample_phone_data()
        
        phones_added = 0
        for phone_data in phones_data:
            try:
                phone = Phone(
                    model_name=phone_data.get('model_name', 'Unknown Samsung Phone'),
                    display_size=phone_data.get('display_size', 6.0),
                    display_type=phone_data.get('display_type', 'AMOLED'),
                    resolution=phone_data.get('resolution', '1080x2400'),
                    ram_gb=phone_data.get('ram_gb', 8),
                    storage_gb=phone_data.get('storage_gb', 128),
                    rear_camera_mp=phone_data.get('rear_camera_mp', 50),
                    front_camera_mp=phone_data.get('front_camera_mp', 12),
                    battery_mah=phone_data.get('battery_mah', 4000),
                    processor=phone_data.get('processor', 'Samsung Exynos'),
                    android_version=phone_data.get('android_version', 'Android 13'),
                    five_g_support=phone_data.get('five_g_support', True),
                    current_price_usd=phone_data.get('current_price_usd', 599.99),
                    gsmarena_url=phone_data.get('gsmarena_url', '')
                )
                
                db.add(phone)
                phones_added += 1
                logger.info(f"Added phone: {phone.model_name}")
                
            except Exception as e:
                logger.error(f"Error adding phone {phone_data.get('model_name', 'Unknown')}: {e}")
                continue
        
        db.commit()
        logger.info(f"Successfully populated database with {phones_added} Samsung phones")
        
        total_phones = db.query(Phone).count()
        logger.info(f"Database now contains {total_phones} phones total")
        
        sample_phones = db.query(Phone).limit(5).all()
        logger.info("Sample phones added:")
        for phone in sample_phones:
            logger.info(f"  - {phone.model_name} (${phone.current_price_usd})")
            
    except Exception as e:
        logger.error(f"Error populating database: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    populate_database()