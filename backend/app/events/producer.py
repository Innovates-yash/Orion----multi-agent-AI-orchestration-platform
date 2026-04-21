"""Kafka event producer for publishing agent events."""
import json
import os
from typing import Optional

from app.events.event_types import BaseEvent


class KafkaEventProducer:
    """Producer for publishing events to Kafka."""
    
    def __init__(self):
        """Initialize Kafka producer."""
        self.bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.topic_agent_events = os.getenv("KAFKA_TOPIC_AGENT_EVENTS", "agent.events")
        self.producer = None
        self._initialize_producer()
    
    def _initialize_producer(self) -> None:
        """Initialize Kafka producer if available."""
        try:
            from confluent_kafka import Producer
            
            config = {
                'bootstrap.servers': self.bootstrap_servers,
                'client.id': 'agentflow-producer'
            }
            
            self.producer = Producer(config)
            print(f"[KafkaProducer] Initialized with servers: {self.bootstrap_servers}")
            
        except ImportError:
            print("[KafkaProducer] confluent-kafka not installed, events will be logged only")
        except Exception as e:
            print(f"[KafkaProducer] Failed to initialize: {e}")
    
    def _delivery_callback(self, err, msg):
        """
        Callback for message delivery reports.
        
        Args:
            err: Error if delivery failed
            msg: Message that was delivered
        """
        if err:
            print(f"[KafkaProducer] Delivery failed: {err}")
        else:
            print(f"[KafkaProducer] Message delivered to {msg.topic()} [{msg.partition()}]")
    
    async def publish(self, event: BaseEvent, topic: Optional[str] = None) -> None:
        """
        Publish an event to Kafka.
        
        Args:
            event: Event to publish
            topic: Optional topic override
        """
        topic = topic or self.topic_agent_events
        
        event_json = event.model_dump_json()
        
        if self.producer:
            try:
                self.producer.produce(
                    topic,
                    value=event_json.encode('utf-8'),
                    callback=self._delivery_callback
                )
                self.producer.poll(0)
                
            except Exception as e:
                print(f"[KafkaProducer] Error publishing event: {e}")
        else:
            print(f"[KafkaProducer] Event (no Kafka): {event.event_type} - {event_json[:100]}")
    
    async def publish_agent_thought(
        self,
        run_id: str,
        workspace_id: str,
        task_id: str,
        thought: str,
        thought_type: str
    ) -> None:
        """
        Convenience method to publish agent thought event.
        
        Args:
            run_id: Run identifier
            workspace_id: Workspace identifier
            task_id: Task identifier
            thought: Thought content
            thought_type: Type of thought
        """
        from app.events.event_types import AgentThoughtEvent
        
        event = AgentThoughtEvent(
            run_id=run_id,
            workspace_id=workspace_id,
            task_id=task_id,
            thought=thought,
            thought_type=thought_type
        )
        
        await self.publish(event)
    
    async def publish_approval_required(
        self,
        run_id: str,
        workspace_id: str,
        task_id: str,
        action_description: str,
        action_payload: dict
    ) -> None:
        """
        Convenience method to publish approval required event.
        
        Args:
            run_id: Run identifier
            workspace_id: Workspace identifier
            task_id: Task identifier
            action_description: Description of action requiring approval
            action_payload: Action payload data
        """
        from app.events.event_types import ApprovalRequiredEvent
        
        event = ApprovalRequiredEvent(
            run_id=run_id,
            workspace_id=workspace_id,
            task_id=task_id,
            action_description=action_description,
            action_payload=action_payload
        )
        
        await self.publish(event)
    
    def close(self) -> None:
        """Close the producer and flush pending messages."""
        if self.producer:
            self.producer.flush()


producer = KafkaEventProducer()
