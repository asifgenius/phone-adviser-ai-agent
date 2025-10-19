from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent
from openai import OpenAI
from app.config import settings

class ReviewGeneratorAgent(BaseAgent):
    
    def __init__(self):
        super().__init__("ReviewGenerator")
        if settings.OPENAI_API_KEY:
            try:
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                self.log_error(f"Failed to initialize OpenAI client: {e}")
                self.openai_client = None
                self.log_info("Using rule-based generation due to OpenAI initialization error")
        else:
            self.openai_client = None
            self.log_info("OpenAI API key not provided, using rule-based generation")
    
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        extracted_phones = input_data.get('extracted_phones', [])
        query = input_data.get('query', '')
        
        self.log_info(f"Generating review for {len(extracted_phones)} phones")
        
        try:
            if len(extracted_phones) == 0:
                return self._generate_no_phones_response()
            elif len(extracted_phones) == 1:
                return self._generate_single_phone_review(extracted_phones[0], query)
            else:
                return self._generate_comparison_review(extracted_phones, query)
                
        except Exception as e:
            self.log_error(f"Error generating review: {e}")
            return {
                'review': "Sorry, I encountered an error while generating the review.",
                'recommendation': "Please try asking your question again.",
                'confidence_score': 0.0
            }
    
    def _generate_single_phone_review(self, phone_data: Dict[str, Any], query: str) -> Dict[str, Any]:
        if self.openai_client:
            return self._generate_openai_single_review(phone_data, query)
        else:
            return self._generate_rule_based_single_review(phone_data, query)
    
    def _generate_comparison_review(self, phones_data: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        if self.openai_client:
            return self._generate_openai_comparison(phones_data, query)
        else:
            return self._generate_rule_based_comparison(phones_data, query)
    
    def _generate_openai_single_review(self, phone_data: Dict[str, Any], query: str) -> Dict[str, Any]:
        try:
            phone_specs = self._format_phone_specs(phone_data)
            
            prompt = f"""
            You are a Samsung phone expert. Generate a comprehensive review for the following phone based on the user's query.
            
            User Query: {query}
            
            Phone Specifications:
            {phone_specs}
            
            Please provide:
            1. A detailed review highlighting key features
            2. Pros and cons
            3. A recommendation for who this phone is best suited for
            
            Format your response as a natural, informative review.
            """
            
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.7
            )
            
            review_text = response.choices[0].message.content
            
            return {
                'review': review_text,
                'recommendation': self._extract_recommendation_from_review(review_text),
                'confidence_score': 0.9,
                'generation_method': 'openai'
            }
            
        except Exception as e:
            self.log_error(f"OpenAI generation failed: {e}")
            return self._generate_rule_based_single_review(phone_data, query)
    
    def _generate_openai_comparison(self, phones_data: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        try:
            phones_specs = []
            for i, phone in enumerate(phones_data[:3]):  # Limit to 3 phones
                specs = self._format_phone_specs(phone)
                phones_specs.append(f"Phone {i+1}: {specs}")
            
            specs_text = "\n\n".join(phones_specs)
            
            prompt = f"""
            You are a Samsung phone expert. Compare the following Samsung phones based on the user's query and provide a detailed analysis.
            
            User Query: {query}
            
            Phones to Compare:
            {specs_text}
            
            Please provide:
            1. A detailed comparison highlighting key differences
            2. Pros and cons of each phone
            3. A clear recommendation based on the user's needs
            4. Which phone offers the best value
            
            Format your response as a comprehensive comparison review.
            """
            
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800,
                temperature=0.7
            )
            
            review_text = response.choices[0].message.content
            
            return {
                'review': review_text,
                'recommendation': self._extract_recommendation_from_review(review_text),
                'confidence_score': 0.9,
                'generation_method': 'openai'
            }
            
        except Exception as e:
            self.log_error(f"OpenAI comparison failed: {e}")
            return self._generate_rule_based_comparison(phones_data, query)
    
    def _generate_rule_based_single_review(self, phone_data: Dict[str, Any], query: str) -> Dict[str, Any]:
        model_name = phone_data.get('model_name', 'Unknown Samsung Phone')
        
        performance = phone_data.get('performance', {})
        camera = phone_data.get('camera', {})
        battery = phone_data.get('battery', {})
        display = phone_data.get('display', {})
        pricing = phone_data.get('pricing', {})
        
        review_parts = [f"The {model_name} is a Samsung smartphone with the following key features:"]
        
        if display.get('size_inches'):
            review_parts.append(f"It features a {display['size_inches']}-inch {display.get('type', 'display')}")
            if display.get('resolution'):
                review_parts.append(f"with {display['resolution']} resolution")
        
        if performance.get('ram_gb'):
            review_parts.append(f"The phone comes with {performance['ram_gb']}GB of RAM")
        if performance.get('storage_gb'):
            review_parts.append(f"and {performance['storage_gb']}GB of internal storage")
        
        if camera.get('rear_camera_mp'):
            review_parts.append(f"Photography is handled by a {camera['rear_camera_mp']}MP rear camera")
        if camera.get('front_camera_mp'):
            review_parts.append(f"and a {camera['front_camera_mp']}MP front camera")
        
        # Battery
        if battery.get('capacity_mah'):
            review_parts.append(f"The {battery['capacity_mah']}mAh battery provides all-day power")
        if battery.get('fast_charging_w'):
            review_parts.append(f"with {battery['fast_charging_w']}W fast charging support")
        
        price_info = ""
        if pricing.get('current_price_usd'):
            price_info = f"Currently priced at ${pricing['current_price_usd']}"
        elif pricing.get('launch_price_usd'):
            price_info = f"Launch price was ${pricing['launch_price_usd']}"
        
        if price_info:
            review_parts.append(price_info)
        
        recommendation = self._generate_rule_based_recommendation(phone_data, query)
        
        review = ". ".join(review_parts) + "."
        
        return {
            'review': review,
            'recommendation': recommendation,
            'confidence_score': 0.7,
            'generation_method': 'rule_based'
        }
    
    def _generate_rule_based_comparison(self, phones_data: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        if len(phones_data) < 2:
            return self._generate_single_phone_review(phones_data[0], query)
        
        phone1 = phones_data[0]
        phone2 = phones_data[1]
        
        model1 = phone1.get('model_name', 'Phone 1')
        model2 = phone2.get('model_name', 'Phone 2')
        
        comparison_parts = [f"Comparing {model1} vs {model2}:"]
        
        display1 = phone1.get('display', {})
        display2 = phone2.get('display', {})
        if display1.get('size_inches') and display2.get('size_inches'):
            if display1['size_inches'] > display2['size_inches']:
                comparison_parts.append(f"{model1} has a larger {display1['size_inches']}-inch display compared to {model2}'s {display2['size_inches']}-inch screen")
            elif display2['size_inches'] > display1['size_inches']:
                comparison_parts.append(f"{model2} has a larger {display2['size_inches']}-inch display compared to {model1}'s {display1['size_inches']}-inch screen")
            else:
                comparison_parts.append(f"Both phones have similar {display1['size_inches']}-inch displays")
        
        perf1 = phone1.get('performance', {})
        perf2 = phone2.get('performance', {})
        if perf1.get('ram_gb') and perf2.get('ram_gb'):
            if perf1['ram_gb'] > perf2['ram_gb']:
                comparison_parts.append(f"{model1} offers more RAM ({perf1['ram_gb']}GB vs {perf2['ram_gb']}GB)")
            elif perf2['ram_gb'] > perf1['ram_gb']:
                comparison_parts.append(f"{model2} offers more RAM ({perf2['ram_gb']}GB vs {perf1['ram_gb']}GB)")
            else:
                comparison_parts.append(f"Both phones have {perf1['ram_gb']}GB of RAM")
        
        cam1 = phone1.get('camera', {})
        cam2 = phone2.get('camera', {})
        if cam1.get('rear_camera_mp') and cam2.get('rear_camera_mp'):
            if cam1['rear_camera_mp'] > cam2['rear_camera_mp']:
                comparison_parts.append(f"{model1} has a higher resolution main camera ({cam1['rear_camera_mp']}MP vs {cam2['rear_camera_mp']}MP)")
            elif cam2['rear_camera_mp'] > cam1['rear_camera_mp']:
                comparison_parts.append(f"{model2} has a higher resolution main camera ({cam2['rear_camera_mp']}MP vs {cam1['rear_camera_mp']}MP)")
            else:
                comparison_parts.append(f"Both phones have {cam1['rear_camera_mp']}MP main cameras")
        
        bat1 = phone1.get('battery', {})
        bat2 = phone2.get('battery', {})
        if bat1.get('capacity_mah') and bat2.get('capacity_mah'):
            if bat1['capacity_mah'] > bat2['capacity_mah']:
                comparison_parts.append(f"{model1} has a larger battery ({bat1['capacity_mah']}mAh vs {bat2['capacity_mah']}mAh)")
            elif bat2['capacity_mah'] > bat1['capacity_mah']:
                comparison_parts.append(f"{model2} has a larger battery ({bat2['capacity_mah']}mAh vs {bat1['capacity_mah']}mAh)")
            else:
                comparison_parts.append(f"Both phones have {bat1['capacity_mah']}mAh batteries")
        
        recommendation = self._generate_comparison_recommendation(phone1, phone2, query)
        
        review = ". ".join(comparison_parts) + "."
        
        return {
            'review': review,
            'recommendation': recommendation,
            'confidence_score': 0.7,
            'generation_method': 'rule_based'
        }
    
    def _generate_rule_based_recommendation(self, phone_data: Dict[str, Any], query: str) -> str:
        model_name = phone_data.get('model_name', 'this phone')
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['photography', 'camera', 'photo']):
            camera_mp = phone_data.get('camera', {}).get('rear_camera_mp', 0)
            if camera_mp >= 100:
                return f"{model_name} is excellent for photography with its high-resolution camera system."
            elif camera_mp >= 50:
                return f"{model_name} offers good photography capabilities for most users."
            else:
                return f"{model_name} provides basic photography features."
        
        elif any(word in query_lower for word in ['gaming', 'performance', 'speed']):
            ram = phone_data.get('performance', {}).get('ram_gb', 0)
            if ram >= 12:
                return f"{model_name} is ideal for gaming and intensive tasks with ample RAM."
            elif ram >= 8:
                return f"{model_name} handles most tasks and light gaming well."
            else:
                return f"{model_name} is suitable for basic smartphone tasks."
        
        elif any(word in query_lower for word in ['battery', 'power']):
            battery = phone_data.get('battery', {}).get('capacity_mah', 0)
            if battery >= 5000:
                return f"{model_name} offers excellent battery life for heavy users."
            elif battery >= 4000:
                return f"{model_name} provides good all-day battery life."
            else:
                return f"{model_name} has moderate battery life for typical usage."
        
        elif any(word in query_lower for word in ['budget', 'cheap', 'affordable']):
            price = phone_data.get('pricing', {}).get('current_price_usd') or phone_data.get('pricing', {}).get('launch_price_usd')
            if price and price < 500:
                return f"{model_name} is a great budget option with solid features."
            elif price and price < 800:
                return f"{model_name} offers good value in the mid-range segment."
            else:
                return f"{model_name} is a premium phone with flagship features."
        
        else:
            return f"{model_name} is a well-rounded Samsung smartphone suitable for various needs."
    
    def _generate_comparison_recommendation(self, phone1: Dict[str, Any], phone2: Dict[str, Any], query: str) -> str:
        model1 = phone1.get('model_name', 'Phone 1')
        model2 = phone2.get('model_name', 'Phone 2')
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['photography', 'camera']):
            cam1 = phone1.get('camera', {}).get('rear_camera_mp', 0)
            cam2 = phone2.get('camera', {}).get('rear_camera_mp', 0)
            if cam1 > cam2:
                return f"For photography, {model1} is the better choice with its superior camera system."
            elif cam2 > cam1:
                return f"For photography, {model2} is recommended due to its higher resolution camera."
            else:
                return f"Both phones offer similar camera capabilities for photography."
        
        elif any(word in query_lower for word in ['battery', 'power']):
            bat1 = phone1.get('battery', {}).get('capacity_mah', 0)
            bat2 = phone2.get('battery', {}).get('capacity_mah', 0)
            if bat1 > bat2:
                return f"For better battery life, choose {model1} with its larger battery capacity."
            elif bat2 > bat1:
                return f"For better battery life, {model2} is recommended with its superior battery."
            else:
                return f"Both phones offer similar battery performance."
        
        else:
            score1 = self._calculate_phone_score(phone1)
            score2 = self._calculate_phone_score(phone2)
            
            if score1 > score2:
                return f"Overall, {model1} is the better choice with superior specifications."
            elif score2 > score1:
                return f"Overall, {model2} is recommended for its better overall performance."
            else:
                return f"Both phones are comparable, choose based on your specific preferences."
    
    def _calculate_phone_score(self, phone_data: Dict[str, Any]) -> int:
        score = 0
        
        ram = phone_data.get('performance', {}).get('ram_gb', 0)
        score += ram * 10
        
        camera = phone_data.get('camera', {}).get('rear_camera_mp', 0)
        score += camera // 10
        
        battery = phone_data.get('battery', {}).get('capacity_mah', 0)
        score += battery // 100
        
        storage = phone_data.get('performance', {}).get('storage_gb', 0)
        score += storage // 10
        
        return score
    
    def _format_phone_specs(self, phone_data: Dict[str, Any]) -> str:
        specs = []
        model_name = phone_data.get('model_name', 'Unknown Phone')
        specs.append(f"Model: {model_name}")
        
        for category, data in phone_data.items():
            if isinstance(data, dict) and category != 'additional':
                for key, value in data.items():
                    if value:
                        specs.append(f"{key.replace('_', ' ').title()}: {value}")
        
        return "\n".join(specs)
    
    def _extract_recommendation_from_review(self, review_text: str) -> str:
        lines = review_text.split('\n')
        for line in lines:
            if any(word in line.lower() for word in ['recommend', 'suggestion', 'best for', 'ideal for']):
                return line.strip()
        
        paragraphs = review_text.split('\n\n')
        return paragraphs[-1].strip() if paragraphs else "Consider your specific needs when choosing this phone."
    
    def _generate_no_phones_response(self) -> Dict[str, Any]:
        return {
            'review': "I couldn't find any Samsung phones matching your query.",
            'recommendation': "Please try refining your search with more specific criteria or check if the phone model exists.",
            'confidence_score': 0.0,
            'generation_method': 'no_data'
        }