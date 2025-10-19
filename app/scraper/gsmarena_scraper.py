import requests
from bs4 import BeautifulSoup
import time
import re
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class GSMArenaPhoneScraper:
    
    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def scrape_samsung_phones(self, max_phones: int = 30) -> List[Dict[str, Any]]:
        logger.info(f"Starting to scrape {max_phones} Samsung phones from GSMArena")
        
        phones = []
        try:
            phone_links = self._get_samsung_phone_links(max_phones)
            
            for i, phone_link in enumerate(phone_links, 1):
                try:
                    logger.info(f"Scraping phone {i}/{len(phone_links)}: {phone_link}")
                    phone_data = self._scrape_phone_details(phone_link)
                    if phone_data:
                        phones.append(phone_data)
                    
                    time.sleep(self.delay)
                    
                except Exception as e:
                    logger.error(f"Error scraping phone {phone_link}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error in Samsung phone scraping: {e}")
            
        logger.info(f"Successfully scraped {len(phones)} Samsung phones")
        return phones
    
    def _get_samsung_phone_links(self, max_phones: int) -> List[str]:
        phone_links = []
        
        url = "https://www.gsmarena.com/samsung-phones-9.php"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            phone_divs = soup.find_all('div', class_='makers')
            
            for div in phone_divs:
                links = div.find_all('a', href=True)
                for link in links:
                    if len(phone_links) >= max_phones:
                        break
                    
                    href = link['href']
                    if href.startswith('/'):
                        full_url = f"https://www.gsmarena.com{href}"
                        phone_links.append(full_url)
                        
                if len(phone_links) >= max_phones:
                    break
                    
        except Exception as e:
            logger.error(f"Error getting Samsung phone links: {e}")
            return self._get_sample_phone_data_links()
            
        return phone_links[:max_phones]
    
    def _scrape_phone_details(self, phone_url: str) -> Optional[Dict[str, Any]]:
        try:
            response = self.session.get(phone_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            title_element = soup.find('h1', class_='specs-phone-name-title')
            model_name = title_element.text.strip() if title_element else "Unknown Samsung Phone"
            
            phone_data = {
                'model_name': model_name,
                'gsmarena_url': phone_url
            }
            
            spec_tables = soup.find_all('table', cellspacing='0')
            
            for table in spec_tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].text.strip().lower()
                        value = cells[1].text.strip()
                        
                        phone_data.update(self._parse_specification(key, value))
            
            return phone_data
            
        except Exception as e:
            logger.error(f"Error scraping phone details from {phone_url}: {e}")
            return None
    
    def _parse_specification(self, key: str, value: str) -> Dict[str, Any]:
        spec_data = {}
        
        try:
            if 'size' in key and 'inches' in value:
                size_match = re.search(r'(\d+\.?\d*)', value)
                if size_match:
                    spec_data['display_size'] = float(size_match.group(1))
                    
            if 'type' in key and any(term in value.lower() for term in ['amoled', 'oled', 'lcd', 'ips']):
                spec_data['display_type'] = value
                
            if 'resolution' in key:
                spec_data['resolution'] = value
                
            if 'memory' in key or 'ram' in key:
                ram_match = re.search(r'(\d+)\s*GB', value)
                if ram_match:
                    spec_data['ram_gb'] = int(ram_match.group(1))
                    
            if 'storage' in key or 'internal' in key:
                storage_match = re.search(r'(\d+)\s*GB', value)
                if storage_match:
                    spec_data['storage_gb'] = int(storage_match.group(1))
                    
            if 'camera' in key and 'primary' in key.lower():
                camera_match = re.search(r'(\d+)\s*MP', value)
                if camera_match:
                    spec_data['rear_camera_mp'] = int(camera_match.group(1))
                    
            if 'camera' in key and ('front' in key.lower() or 'selfie' in key.lower()):
                camera_match = re.search(r'(\d+)\s*MP', value)
                if camera_match:
                    spec_data['front_camera_mp'] = int(camera_match.group(1))
                    
            if 'battery' in key:
                battery_match = re.search(r'(\d+)\s*mAh', value)
                if battery_match:
                    spec_data['battery_mah'] = int(battery_match.group(1))
                    
            if 'chipset' in key or 'processor' in key:
                spec_data['processor'] = value
                
            if 'os' in key or 'android' in key.lower():
                spec_data['android_version'] = value
                
            if '5g' in value.lower() or 'five g' in value.lower():
                spec_data['five_g_support'] = True
                
            if 'price' in key and '$' in value:
                price_match = re.search(r'\$(\d+)', value)
                if price_match:
                    spec_data['current_price_usd'] = float(price_match.group(1))
                    
        except Exception as e:
            logger.error(f"Error parsing specification {key}: {value} - {e}")
            
        return spec_data
    
    def _get_sample_phone_data_links(self) -> List[str]:
        return [
            "https://www.gsmarena.com/samsung_galaxy_s23_ultra-12024.php",
            "https://www.gsmarena.com/samsung_galaxy_s23-12017.php",
            "https://www.gsmarena.com/samsung_galaxy_s23+-12018.php",
            "https://www.gsmarena.com/samsung_galaxy_a54_5g-12110.php",
            "https://www.gsmarena.com/samsung_galaxy_a34_5g-12111.php"
        ]
    
    def get_sample_phone_data(self) -> List[Dict[str, Any]]:
        return [
            {
                'model_name': 'Samsung Galaxy S23 Ultra',
                'display_size': 6.8,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1440x3088',
                'ram_gb': 12,
                'storage_gb': 256,
                'rear_camera_mp': 200,
                'front_camera_mp': 12,
                'battery_mah': 5000,
                'processor': 'Snapdragon 8 Gen 2',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 1199.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s23_ultra-12024.php'
            },
            {
                'model_name': 'Samsung Galaxy S23',
                'display_size': 6.1,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2340',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 12,
                'battery_mah': 3900,
                'processor': 'Snapdragon 8 Gen 2',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 799.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s23-12017.php'
            },
            {
                'model_name': 'Samsung Galaxy S23+',
                'display_size': 6.6,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2340',
                'ram_gb': 8,
                'storage_gb': 256,
                'rear_camera_mp': 50,
                'front_camera_mp': 12,
                'battery_mah': 4700,
                'processor': 'Snapdragon 8 Gen 2',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 999.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s23+-12018.php'
            },
            {
                'model_name': 'Samsung Galaxy A54 5G',
                'display_size': 6.4,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2340',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 32,
                'battery_mah': 5000,
                'processor': 'Exynos 1380',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 449.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a54_5g-12110.php'
            },
            {
                'model_name': 'Samsung Galaxy A34 5G',
                'display_size': 6.6,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2340',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 48,
                'front_camera_mp': 13,
                'battery_mah': 5000,
                'processor': 'MediaTek Dimensity 1080',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 349.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a34_5g-12111.php'
            },
            {
                'model_name': 'Samsung Galaxy Z Fold5',
                'display_size': 7.6,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1812x2176',
                'ram_gb': 12,
                'storage_gb': 512,
                'rear_camera_mp': 50,
                'front_camera_mp': 10,
                'battery_mah': 4400,
                'processor': 'Snapdragon 8 Gen 2',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 1799.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_z_fold5-12418.php'
            },
            {
                'model_name': 'Samsung Galaxy Z Flip5',
                'display_size': 6.7,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2640',
                'ram_gb': 8,
                'storage_gb': 256,
                'rear_camera_mp': 12,
                'front_camera_mp': 10,
                'battery_mah': 3700,
                'processor': 'Snapdragon 8 Gen 2',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 999.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_z_flip5-12419.php'
            },
            {
                'model_name': 'Samsung Galaxy S22 Ultra',
                'display_size': 6.8,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1440x3088',
                'ram_gb': 12,
                'storage_gb': 256,
                'rear_camera_mp': 108,
                'front_camera_mp': 40,
                'battery_mah': 5000,
                'processor': 'Snapdragon 8 Gen 1',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 949.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s22_ultra-11251.php'
            },
            {
                'model_name': 'Samsung Galaxy A14 5G',
                'display_size': 6.6,
                'display_type': 'PLS LCD',
                'resolution': '1080x2408',
                'ram_gb': 4,
                'storage_gb': 64,
                'rear_camera_mp': 50,
                'front_camera_mp': 13,
                'battery_mah': 5000,
                'processor': 'MediaTek Dimensity 700',
                'android_version': 'Android 13',
                'five_g_support': True,
                'current_price_usd': 199.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a14_5g-12016.php'
            },
            {
                'model_name': 'Samsung Galaxy A73 5G',
                'display_size': 6.7,
                'display_type': 'Super AMOLED+',
                'resolution': '1080x2400',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 108,
                'front_camera_mp': 32,
                'battery_mah': 5000,
                'processor': 'Snapdragon 778G 5G',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 549.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a73_5g-11413.php'
            },
            {
                'model_name': 'Samsung Galaxy S22',
                'display_size': 6.1,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2340',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 10,
                'battery_mah': 3700,
                'processor': 'Snapdragon 8 Gen 1',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 699.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s22-11253.php'
            },
            {
                'model_name': 'Samsung Galaxy S22+',
                'display_size': 6.6,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2340',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 10,
                'battery_mah': 4500,
                'processor': 'Snapdragon 8 Gen 1',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 849.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s22+-11252.php'
            },
            {
                'model_name': 'Samsung Galaxy A53 5G',
                'display_size': 6.5,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2400',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 64,
                'front_camera_mp': 32,
                'battery_mah': 5000,
                'processor': 'Exynos 1280',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 399.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a53_5g-11326.php'
            },
            {
                'model_name': 'Samsung Galaxy A33 5G',
                'display_size': 6.4,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2400',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 48,
                'front_camera_mp': 13,
                'battery_mah': 5000,
                'processor': 'Exynos 1280',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 329.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a33_5g-11319.php'
            },
            {
                'model_name': 'Samsung Galaxy A23 5G',
                'display_size': 6.6,
                'display_type': 'PLS LCD',
                'resolution': '1080x2408',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 8,
                'battery_mah': 5000,
                'processor': 'Snapdragon 695 5G',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 279.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a23_5g-11637.php'
            },
            {
                'model_name': 'Samsung Galaxy A13 5G',
                'display_size': 6.5,
                'display_type': 'PLS LCD',
                'resolution': '720x1600',
                'ram_gb': 4,
                'storage_gb': 64,
                'rear_camera_mp': 50,
                'front_camera_mp': 5,
                'battery_mah': 5000,
                'processor': 'MediaTek Dimensity 700',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 249.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a13_5g-11479.php'
            },
            {
                'model_name': 'Samsung Galaxy Note20 Ultra',
                'display_size': 6.9,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1440x3088',
                'ram_gb': 12,
                'storage_gb': 256,
                'rear_camera_mp': 108,
                'front_camera_mp': 10,
                'battery_mah': 4500,
                'processor': 'Snapdragon 865+',
                'android_version': 'Android 10',
                'five_g_support': True,
                'current_price_usd': 899.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_note20_ultra-10343.php'
            },
            {
                'model_name': 'Samsung Galaxy Z Fold4',
                'display_size': 7.6,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1812x2176',
                'ram_gb': 12,
                'storage_gb': 256,
                'rear_camera_mp': 50,
                'front_camera_mp': 10,
                'battery_mah': 4400,
                'processor': 'Snapdragon 8+ Gen 1',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 1599.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_z_fold4-11712.php'
            },
            {
                'model_name': 'Samsung Galaxy Z Flip4',
                'display_size': 6.7,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2640',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 12,
                'front_camera_mp': 10,
                'battery_mah': 3700,
                'processor': 'Snapdragon 8+ Gen 1',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 899.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_z_flip4-11713.php'
            },
            {
                'model_name': 'Samsung Galaxy S21 Ultra',
                'display_size': 6.8,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1440x3200',
                'ram_gb': 12,
                'storage_gb': 256,
                'rear_camera_mp': 108,
                'front_camera_mp': 40,
                'battery_mah': 5000,
                'processor': 'Snapdragon 888',
                'android_version': 'Android 11',
                'five_g_support': True,
                'current_price_usd': 799.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s21_ultra-10596.php'
            },
            {
                'model_name': 'Samsung Galaxy S21',
                'display_size': 6.2,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2400',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 64,
                'front_camera_mp': 10,
                'battery_mah': 4000,
                'processor': 'Snapdragon 888',
                'android_version': 'Android 11',
                'five_g_support': True,
                'current_price_usd': 599.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s21-10598.php'
            },
            {
                'model_name': 'Samsung Galaxy S21+',
                'display_size': 6.7,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1080x2400',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 64,
                'front_camera_mp': 10,
                'battery_mah': 4800,
                'processor': 'Snapdragon 888',
                'android_version': 'Android 11',
                'five_g_support': True,
                'current_price_usd': 699.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s21+-10597.php'
            },
            {
                'model_name': 'Samsung Galaxy A72',
                'display_size': 6.7,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2400',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 64,
                'front_camera_mp': 32,
                'battery_mah': 5000,
                'processor': 'Snapdragon 720G',
                'android_version': 'Android 11',
                'five_g_support': False,
                'current_price_usd': 399.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a72-10767.php'
            },
            {
                'model_name': 'Samsung Galaxy A52',
                'display_size': 6.5,
                'display_type': 'Super AMOLED',
                'resolution': '1080x2400',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 64,
                'front_camera_mp': 32,
                'battery_mah': 4500,
                'processor': 'Snapdragon 720G',
                'android_version': 'Android 11',
                'five_g_support': False,
                'current_price_usd': 349.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a52-10766.php'
            },
            {
                'model_name': 'Samsung Galaxy A32 5G',
                'display_size': 6.5,
                'display_type': 'TFT LCD',
                'resolution': '720x1600',
                'ram_gb': 4,
                'storage_gb': 64,
                'rear_camera_mp': 48,
                'front_camera_mp': 13,
                'battery_mah': 5000,
                'processor': 'MediaTek Dimensity 720',
                'android_version': 'Android 11',
                'five_g_support': True,
                'current_price_usd': 279.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a32_5g-10765.php'
            },
            {
                'model_name': 'Samsung Galaxy A12',
                'display_size': 6.5,
                'display_type': 'PLS IPS',
                'resolution': '720x1600',
                'ram_gb': 4,
                'storage_gb': 64,
                'rear_camera_mp': 48,
                'front_camera_mp': 8,
                'battery_mah': 5000,
                'processor': 'MediaTek Helio P35',
                'android_version': 'Android 10',
                'five_g_support': False,
                'current_price_usd': 179.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_a12-10626.php'
            },
            {
                'model_name': 'Samsung Galaxy M53 5G',
                'display_size': 6.7,
                'display_type': 'Super AMOLED+',
                'resolution': '1080x2408',
                'ram_gb': 8,
                'storage_gb': 128,
                'rear_camera_mp': 108,
                'front_camera_mp': 32,
                'battery_mah': 5000,
                'processor': 'MediaTek Dimensity 900',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 459.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_m53_5g-11572.php'
            },
            {
                'model_name': 'Samsung Galaxy M33 5G',
                'display_size': 6.6,
                'display_type': 'TFT LCD',
                'resolution': '1080x2408',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 8,
                'battery_mah': 6000,
                'processor': 'Exynos 1280',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 299.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_m33_5g-11570.php'
            },
            {
                'model_name': 'Samsung Galaxy F23 5G',
                'display_size': 6.6,
                'display_type': 'TFT LCD',
                'resolution': '1080x2408',
                'ram_gb': 6,
                'storage_gb': 128,
                'rear_camera_mp': 50,
                'front_camera_mp': 8,
                'battery_mah': 5000,
                'processor': 'Snapdragon 750G',
                'android_version': 'Android 12',
                'five_g_support': True,
                'current_price_usd': 229.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_f23_5g-11609.php'
            },
            {
                'model_name': 'Samsung Galaxy S20 Ultra',
                'display_size': 6.9,
                'display_type': 'Dynamic AMOLED 2X',
                'resolution': '1440x3200',
                'ram_gb': 12,
                'storage_gb': 128,
                'rear_camera_mp': 108,
                'front_camera_mp': 40,
                'battery_mah': 5000,
                'processor': 'Snapdragon 865',
                'android_version': 'Android 10',
                'five_g_support': True,
                'current_price_usd': 749.99,
                'gsmarena_url': 'https://www.gsmarena.com/samsung_galaxy_s20_ultra-10040.php'
            }
        ]