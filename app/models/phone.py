from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.sql import func
from app.database import Base

class SamsungPhone(Base):
    __tablename__ = "samsung_phones"
    
    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(255), unique=True, index=True, nullable=False)
    release_date = Column(DateTime, nullable=True)
    
    display_size = Column(Float, nullable=True)
    display_type = Column(String(100), nullable=True)
    resolution = Column(String(50), nullable=True)
    refresh_rate = Column(Integer, nullable=True)
    
    processor = Column(String(255), nullable=True)
    processor = Column(String(255), nullable=True)
    ram_gb = Column(Integer, nullable=True)
    storage_gb = Column(Integer, nullable=True)
    expandable_storage = Column(Boolean, default=False)
    
    rear_camera_mp = Column(Integer, nullable=True)
    front_camera_mp = Column(Integer, nullable=True)
    camera_features = Column(Text, nullable=True)
    
    battery_mah = Column(Integer, nullable=True)
    fast_charging_w = Column(Integer, nullable=True)
    wireless_charging = Column(Boolean, default=False)
    
    five_g_support = Column(Boolean, default=False)
    wifi_standard = Column(String(20), nullable=True)
    bluetooth_version = Column(String(10), nullable=True)
    
    weight_g = Column(Integer, nullable=True)
    dimensions = Column(String(50), nullable=True)
    water_resistance = Column(String(20), nullable=True)
    
    android_version = Column(String(20), nullable=True)
    one_ui_version = Column(String(20), nullable=True)
    
    launch_price_usd = Column(Float, nullable=True)
    current_price_usd = Column(Float, nullable=True)
    availability = Column(String(100), nullable=True)
    
    colors_available = Column(Text, nullable=True)
    special_features = Column(Text, nullable=True)
    gsmarena_url = Column(String(500), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<SamsungPhone(model_name='{self.model_name}', ram={self.ram_gb}GB, storage={self.storage_gb}GB)>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "model_name": self.model_name,
            "release_date": self.release_date.isoformat() if self.release_date else None,
            "display": {
                "size_inches": self.display_size,
                "type": self.display_type,
                "resolution": self.resolution,
                "refresh_rate": self.refresh_rate
            },
            "performance": {
                "processor": self.processor,
                "ram_gb": self.ram_gb,
                "storage_gb": self.storage_gb,
                "expandable_storage": self.expandable_storage
            },
            "camera": {
                "rear_camera_mp": self.rear_camera_mp,
                "front_camera_mp": self.front_camera_mp,
                "features": self.camera_features
            },
            "battery": {
                "capacity_mah": self.battery_mah,
                "fast_charging_w": self.fast_charging_w,
                "wireless_charging": self.wireless_charging
            },
            "connectivity": {
                "five_g_support": self.five_g_support,
                "wifi_standard": self.wifi_standard,
                "bluetooth_version": self.bluetooth_version
            },
            "physical": {
                "weight_g": self.weight_g,
                "dimensions": self.dimensions,
                "water_resistance": self.water_resistance
            },
            "software": {
                "android_version": self.android_version,
                "one_ui_version": self.one_ui_version
            },
            "pricing": {
                "launch_price_usd": self.launch_price_usd,
                "current_price_usd": self.current_price_usd,
                "availability": self.availability
            },
            "additional": {
                "colors_available": self.colors_available,
                "special_features": self.special_features,
                "gsmarena_url": self.gsmarena_url
            }
        }