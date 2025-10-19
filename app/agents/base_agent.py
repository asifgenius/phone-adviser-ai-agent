from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"Agent.{name}")
    
    @abstractmethod
    def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    def log_info(self, message: str):
        self.logger.info(f"[{self.name}] {message}")
    
    def log_error(self, message: str):
        self.logger.error(f"[{self.name}] {message}")

class AgentCoordinator:
    
    def __init__(self):
        self.agents = {}
        self.logger = logging.getLogger("AgentCoordinator")
    
    def register_agent(self, agent: BaseAgent):
        self.agents[agent.name] = agent
        self.logger.info(f"Registered agent: {agent.name}")
    
    def run_agent(self, agent_name: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        if agent_name not in self.agents:
            raise ValueError(f"Agent '{agent_name}' not found")
        
        agent = self.agents[agent_name]
        self.logger.info(f"Running agent: {agent_name}")
        
        try:
            result = agent.process(input_data)
            self.logger.info(f"Agent {agent_name} completed successfully")
            return result
        except Exception as e:
            self.logger.error(f"Agent {agent_name} failed: {e}")
            raise
    
    def run_pipeline(self, pipeline: List[str], input_data: Dict[str, Any]) -> Dict[str, Any]:
        current_data = input_data.copy()
        
        for agent_name in pipeline:
            result = self.run_agent(agent_name, current_data)
            current_data.update(result)
        
        return current_data