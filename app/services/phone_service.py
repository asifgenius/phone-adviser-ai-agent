from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Optional, Dict, Any, Tuple
from app.models.phone import SamsungPhone
from app.database import get_db
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class PhoneService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_phone(self, phone_data: Dict[str, Any]) -> SamsungPhone:
        try:
            if phone_data.get('release_date'):
                try:
                    release_date_str = phone_data['release_date']
                    if isinstance(release_date_str, str):
                        if ',' in release_date_str:
                            phone_data['release_date'] = self._parse_release_date(release_date_str)
                        else:
                            phone_data['release_date'] = None
                except:
                    phone_data['release_date'] = None
            
            phone = SamsungPhone(**phone_data)
            self.db.add(phone)
            self.db.commit()
            self.db.refresh(phone)
            
            logger.info(f"Created phone record: {phone.model_name}")
            return phone
            
        except Exception as e:
            logger.error(f"Error creating phone record: {e}")
            self.db.rollback()
            raise
    
    def get_phone_by_model(self, model_name: str) -> Optional[SamsungPhone]:
        return self.db.query(SamsungPhone).filter(
            SamsungPhone.model_name.ilike(f"%{model_name}%")
        ).first()
    
    def get_phone_by_id(self, phone_id: int) -> Optional[SamsungPhone]:
        return self.db.query(SamsungPhone).filter(SamsungPhone.id == phone_id).first()
    
    def get_all_phones(self, limit: int = 100) -> List[SamsungPhone]:
        return self.db.query(SamsungPhone).limit(limit).all()
    
    def search_phones_by_specs(self, 
                              min_ram: Optional[int] = None,
                              max_price: Optional[float] = None,
                              min_battery: Optional[int] = None,
                              camera_mp: Optional[int] = None) -> List[SamsungPhone]:
        query = self.db.query(SamsungPhone)
        
        if min_ram:
            query = query.filter(SamsungPhone.ram_gb >= min_ram)
        
        if max_price:
            query = query.filter(
                or_(
                    SamsungPhone.current_price_usd <= max_price,
                    SamsungPhone.launch_price_usd <= max_price
                )
            )
        
        if min_battery:
            query = query.filter(SamsungPhone.battery_mah >= min_battery)
        
        if camera_mp:
            query = query.filter(SamsungPhone.rear_camera_mp >= camera_mp)
        
        return query.all()
    
    def get_phones_for_comparison(self, model1: str, model2: str) -> Tuple[Optional[SamsungPhone], Optional[SamsungPhone]]:
        phone1 = self.get_phone_by_model(model1)
        phone2 = self.get_phone_by_model(model2)
        return phone1, phone2
    
    def update_phone(self, phone_id: int, update_data: Dict[str, Any]) -> Optional[SamsungPhone]:
        try:
            phone = self.get_phone_by_id(phone_id)
            if phone:
                for key, value in update_data.items():
                    if hasattr(phone, key):
                        setattr(phone, key, value)
                
                self.db.commit()
                self.db.refresh(phone)
                logger.info(f"Updated phone: {phone.model_name}")
                return phone
            
        except Exception as e:
            logger.error(f"Error updating phone: {e}")
            self.db.rollback()
        
        return None
    
    def delete_phone(self, phone_id: int) -> bool:
        try:
            phone = self.get_phone_by_id(phone_id)
            if phone:
                self.db.delete(phone)
                self.db.commit()
                logger.info(f"Deleted phone: {phone.model_name}")
                return True
        
        except Exception as e:
            logger.error(f"Error deleting phone: {e}")
            self.db.rollback()
        
        return False
    
    def get_best_phones_by_criteria(self, criteria: str, limit: int = 5) -> List[SamsungPhone]:
        query = self.db.query(SamsungPhone)
        
        criteria = criteria.lower()
        
        if 'battery' in criteria:
            query = query.order_by(SamsungPhone.battery_mah.desc())
        elif 'camera' in criteria or 'photo' in criteria:
            query = query.order_by(SamsungPhone.rear_camera_mp.desc())
        elif 'performance' in criteria or 'ram' in criteria:
            query = query.order_by(SamsungPhone.ram_gb.desc())
        elif 'storage' in criteria:
            query = query.order_by(SamsungPhone.storage_gb.desc())
        elif 'price' in criteria or 'cheap' in criteria or 'budget' in criteria:
            query = query.filter(SamsungPhone.current_price_usd.isnot(None)).order_by(SamsungPhone.current_price_usd.asc())
        else:
            query = query.order_by(SamsungPhone.ram_gb.desc(), SamsungPhone.battery_mah.desc())
        
        return query.limit(limit).all()
    
    def bulk_create_phones(self, phones_data: List[Dict[str, Any]]) -> List[SamsungPhone]:
        created_phones = []
        
        for phone_data in phones_data:
            try:
                existing_phone = self.get_phone_by_model(phone_data['model_name'])
                if existing_phone:
                    logger.info(f"Phone already exists: {phone_data['model_name']}")
                    continue
                
                phone = self.create_phone(phone_data)
                created_phones.append(phone)
                
            except Exception as e:
                logger.error(f"Error creating phone {phone_data.get('model_name', 'Unknown')}: {e}")
                continue
        
        logger.info(f"Created {len(created_phones)} new phone records")
        return created_phones
    
    def _parse_release_date(self, date_str: str) -> Optional[datetime]:
        try:
            import dateutil.parser
            return dateutil.parser.parse(date_str)
        except:
            try:
                if len(date_str.split()) == 2: 
                    return datetime.strptime(date_str, "%B %Y")
                elif ',' in date_str: 
                    return datetime.strptime(date_str, "%B %d, %Y")
            except:
                pass
        
        return None
    
    def get_phone_statistics(self) -> Dict[str, Any]:
        total_phones = self.db.query(SamsungPhone).count()
        phones_with_price = self.db.query(SamsungPhone).filter(SamsungPhone.current_price_usd.isnot(None)).count()
        avg_battery = self.db.query(SamsungPhone.battery_mah).filter(SamsungPhone.battery_mah.isnot(None)).all()
        avg_ram = self.db.query(SamsungPhone.ram_gb).filter(SamsungPhone.ram_gb.isnot(None)).all()
        
        return {
            "total_phones": total_phones,
            "phones_with_price": phones_with_price,
            "average_battery_mah": sum([b[0] for b in avg_battery]) / len(avg_battery) if avg_battery else 0,
            "average_ram_gb": sum([r[0] for r in avg_ram]) / len(avg_ram) if avg_ram else 0
        }