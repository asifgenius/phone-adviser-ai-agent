import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
import logging
import ssl
import os
import requests
from urllib3.util.ssl_ import create_urllib3_context
from app.config import settings
from app.models.phone import SamsungPhone

logger = logging.getLogger(__name__)

class PhoneRAG:
    def __init__(self):
        self._setup_ssl_context()
        
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Successfully loaded sentence transformer model")
        except Exception as e:
            logger.warning(f"Failed to load sentence transformer model: {e}")
            logger.info("Using fallback embedding system")
            self.embedding_model = None
        
        try:
            chroma_settings = Settings(
                anonymized_telemetry=False,
                allow_reset=True,
                is_persistent=True
            )
            
            self.chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY,
                settings=chroma_settings
            )
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            logger.info("Using in-memory fallback collection")
            self.collection = None
            self.chroma_client = None
        
        if self.chroma_client:
            try:
                self.collection = self.chroma_client.get_or_create_collection(
                    name="samsung_phone_specs",
                    metadata={"description": "Samsung phone specifications for RAG"}
                )
            except Exception as e:
                logger.error(f"Failed to create collection: {e}")
                self.collection = None
        else:
            self.collection = None
        
        logger.info("RAG system initialized")
    
    def _setup_ssl_context(self):
        try:
            os.environ['CURL_CA_BUNDLE'] = ''
            os.environ['REQUESTS_CA_BUNDLE'] = ''
            
            os.environ['ANONYMIZED_TELEMETRY'] = 'False'
            os.environ['CHROMA_TELEMETRY_DISABLED'] = 'True'
            
            import ssl
            ssl._create_default_https_context = ssl._create_unverified_context
            
            logger.info("SSL context configured for model downloads")
        except Exception as e:
            logger.warning(f"Could not configure SSL context: {e}")
    
    def _get_fallback_embedding(self, text: str) -> List[float]:
        import hashlib
        text_hash = hashlib.md5(text.encode()).hexdigest()
        embedding = []
        for i in range(0, len(text_hash), 2):
            hex_val = text_hash[i:i+2]
            embedding.append(int(hex_val, 16) / 255.0)
        
        while len(embedding) < 384:
            embedding.extend(embedding[:min(len(embedding), 384 - len(embedding))])
        
        return embedding[:384]
    
    def add_phone(self, phone: SamsungPhone) -> bool:
        try:
            if not self.collection:
                logger.warning("ChromaDB collection not available, skipping vector storage")
                return
                
            phone_text = self._create_phone_text(phone)
            
            if self.embedding_model:
                embedding = self.embedding_model.encode(phone_text).tolist()
            else:
                embedding = self._get_fallback_embedding(phone_text)
            
            self.collection.add(
                documents=[phone_text],
                embeddings=[embedding],
                metadatas=[{
                    "phone_id": phone.id,
                    "model_name": phone.model_name,
                    "ram_gb": phone.ram_gb or 0,
                    "storage_gb": phone.storage_gb or 0,
                    "battery_mah": phone.battery_mah or 0,
                    "rear_camera_mp": phone.rear_camera_mp or 0,
                    "current_price_usd": phone.current_price_usd or 0
                }],
                ids=[f"phone_{phone.id}"]
            )
            
            logger.info(f"Added {phone.model_name} to vector database")
            
        except Exception as e:
            logger.error(f"Error adding phone to vector DB: {e}")
    
    def add_phones_bulk(self, phones: List[SamsungPhone]) -> int:
        for phone in phones:
            self.add_phone_to_vector_db(phone)
    
    def search_phones(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            if not self.collection:
                logger.warning("ChromaDB collection not available, returning empty results")
                return []
                
            if self.embedding_model:
                query_embedding = self.embedding_model.encode(query).tolist()
            else:
                query_embedding = self._get_fallback_embedding(query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                include=["documents", "metadatas", "distances"]
            )
            
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "similarity_score": 1 - results['distances'][0][i] if results['distances'] else 0
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching similar phones: {e}")
            return []
    
    def get_phone_specs_for_query(self, query: str) -> List[Dict[str, Any]]:
        try:
            similar_phones = self.search_similar_phones(query, n_results=3)
            
            specs_list = []
            for result in similar_phones:
                metadata = result['metadata']
                specs_list.append({
                    "model_name": metadata.get('model_name'),
                    "phone_id": metadata.get('phone_id'),
                    "specs_summary": result['document'],
                    "similarity_score": result['similarity_score']
                })
            
            return specs_list
            
        except Exception as e:
            logger.error(f"Error getting specs for query: {e}")
            return []
    
    def answer_factual_question(self, query: str, phone_specs: List[Dict[str, Any]]) -> str:
        try:
            if not phone_specs:
                return "I don't have information about the requested Samsung phone specifications."
            
            context = "Here are the Samsung phone specifications:\n\n"
            for spec in phone_specs:
                context += f"Phone: {spec['model_name']}\n"
                context += f"Specifications: {spec['specs_summary']}\n\n"
            
            answer = self._generate_factual_answer(query, phone_specs)
            
            return answer
            
        except Exception as e:
            logger.error(f"Error answering factual question: {e}")
            return "Sorry, I encountered an error while processing your question."
    
    def _create_phone_text(self, phone: SamsungPhone) -> str:
        text_parts = [
            f"Model: {phone.model_name}"
        ]
        
        if phone.display_size:
            text_parts.append(f"Display: {phone.display_size} inch {phone.display_type or 'display'}")
        if phone.resolution:
            text_parts.append(f"Resolution: {phone.resolution}")
        if phone.refresh_rate:
            text_parts.append(f"Refresh rate: {phone.refresh_rate}Hz")
        
        if phone.processor:
            text_parts.append(f"Processor: {phone.processor}")
        if phone.ram_gb:
            text_parts.append(f"RAM: {phone.ram_gb}GB")
        if phone.storage_gb:
            text_parts.append(f"Storage: {phone.storage_gb}GB")
        
        if phone.rear_camera_mp:
            text_parts.append(f"Rear camera: {phone.rear_camera_mp}MP")
        if phone.front_camera_mp:
            text_parts.append(f"Front camera: {phone.front_camera_mp}MP")
        if phone.camera_features:
            text_parts.append(f"Camera features: {phone.camera_features}")
        
        if phone.battery_mah:
            text_parts.append(f"Battery: {phone.battery_mah}mAh")
        if phone.fast_charging_w:
            text_parts.append(f"Fast charging: {phone.fast_charging_w}W")
        if phone.wireless_charging:
            text_parts.append("Wireless charging supported")
        
        if phone.five_g_support:
            text_parts.append("5G support")
        if phone.wifi_standard:
            text_parts.append(f"WiFi: {phone.wifi_standard}")
        if phone.bluetooth_version:
            text_parts.append(f"Bluetooth: {phone.bluetooth_version}")
        
        if phone.weight_g:
            text_parts.append(f"Weight: {phone.weight_g}g")
        if phone.water_resistance:
            text_parts.append(f"Water resistance: {phone.water_resistance}")
        
        if phone.android_version:
            text_parts.append(f"Operating system: {phone.android_version}")
        if phone.one_ui_version:
            text_parts.append(f"UI: {phone.one_ui_version}")
        
        if phone.current_price_usd:
            text_parts.append(f"Price: ${phone.current_price_usd}")
        elif phone.launch_price_usd:
            text_parts.append(f"Launch price: ${phone.launch_price_usd}")
        
        if phone.special_features:
            text_parts.append(f"Special features: {phone.special_features}")
        
        return ". ".join(text_parts)
    
    def _generate_factual_answer(self, query: str, phone_specs: List[Dict]) -> str:
        query_lower = query.lower()
        
        if not phone_specs:
            return "I don't have information about the requested Samsung phone."
        
        main_phone = phone_specs[0]
        model_name = main_phone['model_name']
        
        specs_text = main_phone['specs_summary']
        
        if any(word in query_lower for word in ['spec', 'specification', 'details']):
            return f"Here are the specifications for {model_name}:\n{specs_text}"
        
        elif any(word in query_lower for word in ['display', 'screen']):
            display_info = self._extract_info_from_specs(specs_text, ['Display', 'Resolution', 'Refresh rate'])
            return f"{model_name} display specifications: {display_info}"
        
        elif any(word in query_lower for word in ['camera', 'photo', 'photography']):
            camera_info = self._extract_info_from_specs(specs_text, ['camera', 'Camera features'])
            return f"{model_name} camera specifications: {camera_info}"
        
        elif any(word in query_lower for word in ['battery', 'power']):
            battery_info = self._extract_info_from_specs(specs_text, ['Battery', 'charging'])
            return f"{model_name} battery specifications: {battery_info}"
        
        elif any(word in query_lower for word in ['performance', 'processor', 'ram']):
            performance_info = self._extract_info_from_specs(specs_text, ['Processor', 'RAM', 'Storage'])
            return f"{model_name} performance specifications: {performance_info}"
        
        elif any(word in query_lower for word in ['price', 'cost']):
            price_info = self._extract_info_from_specs(specs_text, ['Price', 'price'])
            return f"{model_name} pricing: {price_info}" if price_info else f"Price information for {model_name} is not available."
        
        else:
            return f"{model_name} key specifications: {specs_text[:200]}..."
    
    def _extract_info_from_specs(self, specs_text: str, keywords: List[str]) -> str:
        relevant_parts = []
        sentences = specs_text.split('. ')
        
        for sentence in sentences:
            for keyword in keywords:
                if keyword.lower() in sentence.lower():
                    relevant_parts.append(sentence)
                    break
        
        return '. '.join(relevant_parts) if relevant_parts else "Information not available"
    
    def clear_vector_db(self):
        try:
            # Delete the collection and recreate it
            self.chroma_client.delete_collection("samsung_phone_specs")
            self.collection = self.chroma_client.get_or_create_collection(
                name="samsung_phone_specs",
                metadata={"description": "Samsung phone specifications for RAG"}
            )
            logger.info("Vector database cleared")
        except Exception as e:
            logger.error(f"Error clearing vector database: {e}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        try:
            collection_count = self.collection.count()
            return {
                "total_phones_indexed": collection_count,
                "collection_name": "samsung_phone_specs"
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {"total_phones_indexed": 0, "collection_name": "samsung_phone_specs"}