from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents import AgentCoordinator, DataExtractorAgent, ReviewGeneratorAgent
from app.rag import PhoneRAG
from app.services import PhoneService
import logging

logger = logging.getLogger(__name__)

class UnifiedPhoneAdvisor:
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.phone_service = PhoneService(db_session)
        self.rag_system = PhoneRAG()
        
        self.agent_coordinator = AgentCoordinator()
        self.data_extractor = DataExtractorAgent(db_session)
        self.review_generator = ReviewGeneratorAgent()
        
        self.agent_coordinator.register_agent(self.data_extractor)
        self.agent_coordinator.register_agent(self.review_generator)
        
        logger.info("Unified Phone Advisor initialized")
    
    def process_query(self, query: str) -> Dict[str, Any]:
        logger.info(f"Processing query: {query}")
        
        try:
            query_type = self._classify_query(query)
            logger.info(f"Query classified as: {query_type}")
            
            rag_response = self._get_rag_response(query)
            
            agent_response = self._get_agent_response(query)
            
            unified_response = self._unify_responses(query, query_type, rag_response, agent_response)
            
            logger.info("Query processed successfully")
            return unified_response
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return self._create_error_response(str(e))
    
    def _classify_query(self, query: str) -> str:
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['compare', 'vs', 'versus', 'difference', 'between']):
            return 'comparison'
        elif any(word in query_lower for word in ['specs', 'specification', 'details', 'features']):
            return 'specifications'
        elif any(word in query_lower for word in ['best', 'top', 'recommend', 'suggest', 'which']):
            return 'recommendation'
        elif any(word in query_lower for word in ['review', 'opinion', 'analysis']):
            return 'review'
        elif any(word in query_lower for word in ['price', 'cost', 'budget', 'cheap', 'expensive']):
            return 'pricing'
        else:
            return 'general'
    
    def _get_rag_response(self, query: str) -> Dict[str, Any]:
        try:
            phone_specs = self.rag_system.get_phone_specs_for_query(query)
            
            factual_answer = self.rag_system.answer_factual_question(query, phone_specs)
            
            return {
                'factual_answer': factual_answer,
                'relevant_specs': phone_specs,
                'source': 'rag'
            }
            
        except Exception as e:
            logger.error(f"RAG system error: {e}")
            return {
                'factual_answer': "Unable to retrieve factual information.",
                'relevant_specs': [],
                'source': 'rag',
                'error': str(e)
            }
    
    def _get_agent_response(self, query: str) -> Dict[str, Any]:
        try:
            pipeline = ["DataExtractor", "ReviewGenerator"]
            agent_input = {"query": query}
            
            agent_result = self.agent_coordinator.run_pipeline(pipeline, agent_input)
            
            return {
                'extracted_phones': agent_result.get('extracted_phones', []),
                'review': agent_result.get('review', ''),
                'recommendation': agent_result.get('recommendation', ''),
                'confidence_score': agent_result.get('confidence_score', 0.0),
                'extraction_metadata': agent_result.get('extraction_metadata', {}),
                'source': 'agents'
            }
            
        except Exception as e:
            logger.error(f"Agent system error: {e}")
            return {
                'extracted_phones': [],
                'review': "Unable to generate review.",
                'recommendation': "Unable to provide recommendation.",
                'confidence_score': 0.0,
                'source': 'agents',
                'error': str(e)
            }
    
    def _unify_responses(self, query: str, query_type: str, rag_response: Dict, agent_response: Dict) -> Dict[str, Any]:
        
        factual_info = rag_response.get('factual_answer', '')
        review = agent_response.get('review', '')
        recommendation = agent_response.get('recommendation', '')
        
        unified_answer = self._create_unified_answer(
            query_type, factual_info, review, recommendation
        )
        
        return {
            'answer': unified_answer
        }
    
    def _create_unified_answer(self, query_type: str, factual_info: str, review: str, recommendation: str) -> str:
        
        if query_type == 'comparison':
            parts = []
            if factual_info.strip():
                parts.append(f"Based on the specifications: {factual_info}")
            if review.strip():
                parts.append(f"Review analysis: {review}")
            if recommendation.strip():
                parts.append(f"Recommendation: {recommendation}")
            return "\n\n".join(parts) if parts else "No detailed comparison data available."
        
        elif query_type == 'opinion':
            return review if review.strip() else "No detailed review available for this query."
        
        elif query_type == 'factual':
            return factual_info if factual_info.strip() else "No specific factual information found."
        
        else:
            parts = []
            if factual_info.strip():
                parts.append(factual_info)
            if review.strip():
                parts.append(review)
            if recommendation.strip():
                parts.append(recommendation)
            return "\n\n".join(parts) if parts else "I couldn't find relevant information for your query."
    
    def _create_error_response(self, error_msg: str) -> Dict[str, Any]:
        
        return {
            'answer': f"I apologize, but I encountered an error while processing your query: {error_msg}. Please try again with a different question."
        }