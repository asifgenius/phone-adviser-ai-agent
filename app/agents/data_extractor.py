from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base_agent import BaseAgent
from app.services.phone_service import PhoneService
from app.models.phone import SamsungPhone
import re

class DataExtractorAgent(BaseAgent):
    
    def __init__(self, db_session: Session):
        super().__init__("DataExtractor")
        self.phone_service = PhoneService(db_session)
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        query = input_data.get('query', '')
        self.log_info(f"Processing query: {query}")
        
        try:
            extracted_phones = self._analyze_and_extract(query)
            
            phones_data = []
            for phone in extracted_phones:
                phones_data.append(phone.to_dict())
            
            result = {
                'extracted_phones': phones_data,
                'extraction_metadata': {
                    'total_phones_found': len(phones_data),
                    'query_analyzed': query,
                    'extraction_strategy': self._get_extraction_strategy(query)
                }
            }
            
            self.log_info(f"Extracted {len(phones_data)} phones")
            return result
            
        except Exception as e:
            self.log_error(f"Error extracting data: {e}")
            return {
                'extracted_phones': [],
                'extraction_metadata': {
                    'error': str(e),
                    'total_phones_found': 0
                }
            }
    
    def _analyze_and_extract(self, query: str) -> List[SamsungPhone]:
        query_lower = query.lower()
        
        specific_phones = self._extract_specific_phone_models(query)
        if specific_phones:
            return specific_phones
        
        if any(word in query_lower for word in ['compare', 'vs', 'versus', 'difference']):
            return self._extract_phones_for_comparison(query)
        
        if any(word in query_lower for word in ['best', 'top', 'recommend']):
            return self._extract_best_phones_by_criteria(query)
        
        if any(word in query_lower for word in ['battery', 'camera', 'storage', 'ram', 'price']):
            return self._extract_phones_by_features(query)
        
        return self.phone_service.get_all_phones(limit=5)
    
    def _extract_specific_phone_models(self, query: str) -> List[SamsungPhone]:
        phones = []
        
        phone_patterns = [
            r'galaxy\s+s\d+\s*ultra?',
            r'galaxy\s+s\d+\s*plus?',
            r'galaxy\s+s\d+',
            r'galaxy\s+note\s*\d+',
            r'galaxy\s+a\d+',
            r'galaxy\s+z\s*fold\s*\d*',
            r'galaxy\s+z\s*flip\s*\d*'
        ]
        
        for pattern in phone_patterns:
            matches = re.findall(pattern, query.lower())
            for match in matches:
                model_name = match.replace('  ', ' ').strip()
                phone = self.phone_service.get_phone_by_model(model_name)
                if phone and phone not in phones:
                    phones.append(phone)
        
        return phones
    
    def _extract_phones_for_comparison(self, query: str) -> List[SamsungPhone]:
        """Extract phones for comparison queries"""
        specific_phones = self._extract_specific_phone_models(query)
        
        if len(specific_phones) >= 2:
            return specific_phones[:2]
        elif len(specific_phones) == 1:
            similar_phones = self.phone_service.get_all_phones(limit=10)
            for phone in similar_phones:
                if phone.id != specific_phones[0].id:
                    return [specific_phones[0], phone]
        
        return self.phone_service.get_all_phones(limit=2)
    
    def _extract_best_phones_by_criteria(self, query: str) -> List[SamsungPhone]:
        """Extract best phones based on specific criteria"""
        query_lower = query.lower()
        
        price_limit = self._extract_price_limit(query)
        
        if any(word in query_lower for word in ['battery', 'power']):
            criteria = 'battery'
        elif any(word in query_lower for word in ['camera', 'photo', 'photography']):
            criteria = 'camera'
        elif any(word in query_lower for word in ['performance', 'gaming', 'speed']):
            criteria = 'performance'
        elif any(word in query_lower for word in ['storage', 'memory']):
            criteria = 'storage'
        elif any(word in query_lower for word in ['cheap', 'budget', 'affordable']):
            criteria = 'price'
        else:
            criteria = 'general'
        
        phones = self.phone_service.get_best_phones_by_criteria(criteria, limit=5)
        
        if price_limit:
            filtered_phones = []
            for phone in phones:
                phone_price = phone.current_price_usd or phone.launch_price_usd or 0
                if phone_price <= price_limit or phone_price == 0:
                    filtered_phones.append(phone)
            return filtered_phones[:5]
        
        return phones
    
    def _extract_phones_by_features(self, query: str) -> List[SamsungPhone]:
        query_lower = query.lower()
        
        min_ram = self._extract_ram_requirement(query)
        min_battery = self._extract_battery_requirement(query)
        min_camera = self._extract_camera_requirement(query)
        max_price = self._extract_price_limit(query)
        
        phones = self.phone_service.search_phones_by_specs(
            min_ram=min_ram,
            max_price=max_price,
            min_battery=min_battery,
            camera_mp=min_camera
        )
        
        return phones[:10] 
    
    def _extract_price_limit(self, query: str) -> Optional[float]:
        """Extract price limit from query"""
        price_patterns = [
            r'\$(\d+(?:,\d+)?)',
            r'under\s+\$?(\d+(?:,\d+)?)',
            r'below\s+\$?(\d+(?:,\d+)?)',
            r'less\s+than\s+\$?(\d+(?:,\d+)?)'
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, query.lower())
            if match:
                price_str = match.group(1).replace(',', '')
                try:
                    return float(price_str)
                except ValueError:
                    continue
        
        return None
    
    def _extract_ram_requirement(self, query: str) -> Optional[int]:
        """Extract RAM requirement from query"""
        ram_pattern = r'(\d+)\s*gb\s*ram'
        match = re.search(ram_pattern, query.lower())
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                pass
        return None
    
    def _extract_battery_requirement(self, query: str) -> Optional[int]:
        """Extract battery requirement from query"""
        battery_patterns = [
            r'(\d+)\s*mah',
            r'battery.*?(\d+)\s*mah',
            r'(\d+)\s*mah.*?battery'
        ]
        
        for pattern in battery_patterns:
            match = re.search(pattern, query.lower())
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue
        
        return None
    
    def _extract_camera_requirement(self, query: str) -> Optional[int]:
        """Extract camera requirement from query"""
        camera_patterns = [
            r'(\d+)\s*mp\s*camera',
            r'camera.*?(\d+)\s*mp',
            r'(\d+)\s*megapixel'
        ]
        
        for pattern in camera_patterns:
            match = re.search(pattern, query.lower())
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue
        
        return None
    
    def _get_extraction_strategy(self, query: str) -> str:
        query_lower = query.lower()
        
        if self._extract_specific_phone_models(query):
            return "specific_models"
        elif any(word in query_lower for word in ['compare', 'vs', 'versus']):
            return "comparison"
        elif any(word in query_lower for word in ['best', 'top', 'recommend']):
            return "best_by_criteria"
        elif any(word in query_lower for word in ['battery', 'camera', 'storage', 'ram', 'price']):
            return "feature_based"
        else:
            return "general_query"