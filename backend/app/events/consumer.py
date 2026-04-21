"""Kafka event consumer for processing agent events."""
import json
import os
from typing import Callable, Optional


class KafkaEventConsumer:
    """Consumer for processing events from Kafka."""
    
    def __init__(self):
        """Initialize Kafka consumer."""
        self.bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.topic_agent_events = os.getenv("KAFKA_TOPIC_AGENT_EVENTS", "agent.events")
        self.consumer = None
        self._initialize_consumer()
    
    def _initialize_consumer(self) -> None:
        """Initialize Kafka consumer if available."""
        try:
            from confluent_kafka import Consumer
            
            config = {
                'bootstrap.servers': self.bootstrap_servers,
                'group.id': 'agentflow-consumer-group',
                'auto.offset.reset': 'earliest',
                'enable.auto.commit': True
            }
            
            self.consumer = Consumer(config)
            self.consumer.subscribe([self.topic_agent_events])
            
            print(f"[KafkaConsumer] Initialized and subscribed to {self.topic_agent_events}")
            
        except ImportError:
            print("[KafkaConsumer] confluent-kafka not installed")
        except Exception as e:
            print(f"[KafkaConsumer] Failed to initialize: {e}")
    
    def consume(self, callback: Callable[[dict], None], timeout: float = 1.0) -> None:
        """
        Consume messages and call callback for each.
        
        Args:
            callback: Function to call with each message
            timeout: Poll timeout in seconds
        """
        if not self.consumer:
            print("[KafkaConsumer] Consumer not initialized")
            return
        
        try:
            while True:
                msg = self.consumer.poll(timeout)
                
                if msg is None:
                    continue
                
                if msg.error():
                    print(f"[KafkaConsumer] Error: {msg.error()}")
                    continue
                
                try:
                    event_data = json.loads(msg.value().decode('utf-8'))
                    callback(event_data)
                except Exception as e:
                    print(f"[KafkaConsumer] Error processing message: {e}")
                    
        except KeyboardInterrupt:
            print("[KafkaConsumer] Shutting down")
        finally:
            self.close()
    
    def close(self) -> None:
        """Close the consumer."""
        if self.consumer:
            self.consumer.close()


consumer = KafkaEventConsumer()
