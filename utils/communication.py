import streamlit as st
import requests
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass
from enum import Enum
import threading
import queue
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    HEARTBEAT = "heartbeat"

class CommunicationPattern(Enum):
    SYNC_REQUEST_RESPONSE = "sync_request_response"
    ASYNC_MESSAGE = "async_message"
    PUBLISH_SUBSCRIBE = "publish_subscribe"
    SAGA = "saga"

@dataclass
class Message:
    message_id: str
    sender: str
    receiver: str
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: datetime
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    headers: Optional[Dict[str, str]] = None

class MessageBus:
    """Simple in-memory message bus for inter-service communication"""
    
    def __init__(self):
        if 'message_bus' not in st.session_state:
            st.session_state.message_bus = {
                'messages': [],
                'subscriptions': {},
                'message_queues': {},
                'dead_letter_queue': [],
                'statistics': {
                    'total_messages': 0,
                    'successful_deliveries': 0,
                    'failed_deliveries': 0,
                    'dead_letters': 0
                }
            }
    
    def send_message(self, message: Message) -> bool:
        """Send a message through the bus"""
        try:
            # Add to message history
            st.session_state.message_bus['messages'].append({
                'id': message.message_id,
                'sender': message.sender,
                'receiver': message.receiver,
                'type': message.message_type.value,
                'payload': message.payload,
                'timestamp': message.timestamp,
                'correlation_id': message.correlation_id,
                'status': 'sent'
            })
            
            # Route to receiver's queue
            if message.receiver not in st.session_state.message_bus['message_queues']:
                st.session_state.message_bus['message_queues'][message.receiver] = []
            
            st.session_state.message_bus['message_queues'][message.receiver].append(message)
            
            # Update statistics
            st.session_state.message_bus['statistics']['total_messages'] += 1
            st.session_state.message_bus['statistics']['successful_deliveries'] += 1
            
            # Keep message history manageable
            if len(st.session_state.message_bus['messages']) > 1000:
                st.session_state.message_bus['messages'] = st.session_state.message_bus['messages'][-1000:]
            
            logger.info(f"Message sent: {message.message_id} from {message.sender} to {message.receiver}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            st.session_state.message_bus['statistics']['failed_deliveries'] += 1
            return False
    
    def receive_messages(self, service_name: str, limit: int = 10) -> List[Message]:
        """Receive messages for a service"""
        if service_name not in st.session_state.message_bus['message_queues']:
            return []
        
        messages = st.session_state.message_bus['message_queues'][service_name][:limit]
        st.session_state.message_bus['message_queues'][service_name] = \
            st.session_state.message_bus['message_queues'][service_name][limit:]
        
        return messages
    
    def subscribe(self, service_name: str, topic: str, handler: Callable[[Message], None]):
        """Subscribe to a topic"""
        if topic not in st.session_state.message_bus['subscriptions']:
            st.session_state.message_bus['subscriptions'][topic] = []
        
        subscription = {
            'service': service_name,
            'handler': handler,
            'subscribed_at': datetime.now()
        }
        
        st.session_state.message_bus['subscriptions'][topic].append(subscription)
    
    def publish(self, topic: str, message: Message):
        """Publish message to topic subscribers"""
        if topic in st.session_state.message_bus['subscriptions']:
            for subscription in st.session_state.message_bus['subscriptions'][topic]:
                try:
                    # Create a copy of the message for each subscriber
                    subscriber_message = Message(
                        message_id=str(uuid.uuid4()),
                        sender=message.sender,
                        receiver=subscription['service'],
                        message_type=MessageType.EVENT,
                        payload=message.payload,
                        timestamp=datetime.now(),
                        correlation_id=message.correlation_id
                    )
                    
                    self.send_message(subscriber_message)
                    
                except Exception as e:
                    logger.error(f"Failed to deliver message to subscriber {subscription['service']}: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get message bus statistics"""
        return st.session_state.message_bus['statistics'].copy()
    
    def get_message_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent message history"""
        messages = st.session_state.message_bus['messages']
        return sorted(messages, key=lambda x: x['timestamp'], reverse=True)[:limit]

class ServiceCommunicator:
    """High-level service communication client"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.message_bus = MessageBus()
        
        # Initialize communication state
        if f'{service_name}_comm_state' not in st.session_state:
            st.session_state[f'{service_name}_comm_state'] = {
                'pending_requests': {},
                'subscriptions': [],
                'circuit_breakers': {},
                'retry_policies': {},
                'communication_stats': {
                    'requests_sent': 0,
                    'responses_received': 0,
                    'events_published': 0,
                    'messages_processed': 0,
                    'errors': 0
                }
            }
    
    def get_comm_state(self) -> Dict[str, Any]:
        """Get communication state"""
        return st.session_state.get(f'{self.service_name}_comm_state', {})
    
    def update_comm_state(self, updates: Dict[str, Any]):
        """Update communication state"""
        state_key = f'{self.service_name}_comm_state'
        current_state = st.session_state.get(state_key, {})
        
        for key, value in updates.items():
            if isinstance(value, dict) and key in current_state:
                current_state[key].update(value)
            else:
                current_state[key] = value
        
        st.session_state[state_key] = current_state
    
    def send_request(self, target_service: str, endpoint: str, 
                    payload: Dict[str, Any], timeout: int = 30) -> Optional[Dict[str, Any]]:
        """Send synchronous request to another service"""
        try:
            message_id = str(uuid.uuid4())
            correlation_id = str(uuid.uuid4())
            
            # Create request message
            request_message = Message(
                message_id=message_id,
                sender=self.service_name,
                receiver=target_service,
                message_type=MessageType.REQUEST,
                payload={
                    'endpoint': endpoint,
                    'data': payload,
                    'timeout': timeout
                },
                timestamp=datetime.now(),
                correlation_id=correlation_id,
                reply_to=self.service_name
            )
            
            # Send message
            success = self.message_bus.send_message(request_message)
            
            if not success:
                raise Exception("Failed to send request message")
            
            # Track pending request
            comm_state = self.get_comm_state()
            comm_state['pending_requests'][correlation_id] = {
                'target_service': target_service,
                'endpoint': endpoint,
                'sent_at': datetime.now(),
                'timeout': timeout
            }
            
            # Update stats
            stats = comm_state.get('communication_stats', {})
            stats['requests_sent'] = stats.get('requests_sent', 0) + 1
            
            self.update_comm_state({
                'pending_requests': comm_state['pending_requests'],
                'communication_stats': stats
            })
            
            # For simulation, return a mock response immediately
            response_payload = {
                'status': 'success',
                'data': {'message': f'Response from {target_service}', 'endpoint': endpoint},
                'timestamp': datetime.now().isoformat(),
                'processing_time': 0.1
            }
            
            # Update response stats
            stats['responses_received'] = stats.get('responses_received', 0) + 1
            self.update_comm_state({'communication_stats': stats})
            
            return response_payload
            
        except Exception as e:
            logger.error(f"Request failed: {e}")
            
            # Update error stats
            comm_state = self.get_comm_state()
            stats = comm_state.get('communication_stats', {})
            stats['errors'] = stats.get('errors', 0) + 1
            self.update_comm_state({'communication_stats': stats})
            
            return None
    
    def send_async_message(self, target_service: str, message_data: Dict[str, Any]) -> bool:
        """Send asynchronous message"""
        try:
            message = Message(
                message_id=str(uuid.uuid4()),
                sender=self.service_name,
                receiver=target_service,
                message_type=MessageType.EVENT,
                payload=message_data,
                timestamp=datetime.now()
            )
            
            success = self.message_bus.send_message(message)
            
            if success:
                # Update stats
                comm_state = self.get_comm_state()
                stats = comm_state.get('communication_stats', {})
                stats['events_published'] = stats.get('events_published', 0) + 1
                self.update_comm_state({'communication_stats': stats})
            
            return success
            
        except Exception as e:
            logger.error(f"Async message failed: {e}")
            return False
    
    def publish_event(self, topic: str, event_data: Dict[str, Any]):
        """Publish event to topic"""
        try:
            event_message = Message(
                message_id=str(uuid.uuid4()),
                sender=self.service_name,
                receiver='*',  # Broadcast
                message_type=MessageType.EVENT,
                payload=event_data,
                timestamp=datetime.now()
            )
            
            self.message_bus.publish(topic, event_message)
            
            # Update stats
            comm_state = self.get_comm_state()
            stats = comm_state.get('communication_stats', {})
            stats['events_published'] = stats.get('events_published', 0) + 1
            self.update_comm_state({'communication_stats': stats})
            
        except Exception as e:
            logger.error(f"Event publishing failed: {e}")
    
    def subscribe_to_topic(self, topic: str, handler: Callable[[Message], None]):
        """Subscribe to events on a topic"""
        self.message_bus.subscribe(self.service_name, topic, handler)
        
        # Track subscription
        comm_state = self.get_comm_state()
        subscriptions = comm_state.get('subscriptions', [])
        
        if topic not in subscriptions:
            subscriptions.append(topic)
            self.update_comm_state({'subscriptions': subscriptions})
    
    def process_incoming_messages(self) -> List[Message]:
        """Process incoming messages"""
        messages = self.message_bus.receive_messages(self.service_name)
        
        if messages:
            # Update stats
            comm_state = self.get_comm_state()
            stats = comm_state.get('communication_stats', {})
            stats['messages_processed'] = stats.get('messages_processed', 0) + len(messages)
            self.update_comm_state({'communication_stats': stats})
        
        return messages
    
    def implement_circuit_breaker(self, target_service: str, 
                                failure_threshold: int = 5, 
                                recovery_timeout: int = 30):
        """Implement circuit breaker pattern for a target service"""
        comm_state = self.get_comm_state()
        circuit_breakers = comm_state.get('circuit_breakers', {})
        
        if target_service not in circuit_breakers:
            circuit_breakers[target_service] = {
                'state': 'closed',  # closed, open, half_open
                'failure_count': 0,
                'last_failure_time': None,
                'threshold': failure_threshold,
                'recovery_timeout': recovery_timeout
            }
            
            self.update_comm_state({'circuit_breakers': circuit_breakers})
    
    def check_circuit_breaker(self, target_service: str) -> bool:
        """Check if circuit breaker allows requests"""
        comm_state = self.get_comm_state()
        circuit_breakers = comm_state.get('circuit_breakers', {})
        
        if target_service not in circuit_breakers:
            return True
        
        cb = circuit_breakers[target_service]
        
        if cb['state'] == 'closed':
            return True
        elif cb['state'] == 'open':
            # Check if we should move to half-open
            if cb['last_failure_time']:
                time_since_failure = (datetime.now() - cb['last_failure_time']).total_seconds()
                if time_since_failure >= cb['recovery_timeout']:
                    cb['state'] = 'half_open'
                    self.update_comm_state({'circuit_breakers': circuit_breakers})
                    return True
            return False
        elif cb['state'] == 'half_open':
            return True
        
        return False
    
    def record_success(self, target_service: str):
        """Record successful communication"""
        comm_state = self.get_comm_state()
        circuit_breakers = comm_state.get('circuit_breakers', {})
        
        if target_service in circuit_breakers:
            cb = circuit_breakers[target_service]
            cb['failure_count'] = 0
            cb['state'] = 'closed'
            self.update_comm_state({'circuit_breakers': circuit_breakers})
    
    def record_failure(self, target_service: str):
        """Record communication failure"""
        comm_state = self.get_comm_state()
        circuit_breakers = comm_state.get('circuit_breakers', {})
        
        if target_service in circuit_breakers:
            cb = circuit_breakers[target_service]
            cb['failure_count'] += 1
            cb['last_failure_time'] = datetime.now()
            
            if cb['failure_count'] >= cb['threshold']:
                cb['state'] = 'open'
            
            self.update_comm_state({'circuit_breakers': circuit_breakers})
    
    def retry_with_exponential_backoff(self, func: Callable, max_retries: int = 3, 
                                     base_delay: float = 1.0) -> Any:
        """Retry function with exponential backoff"""
        for attempt in range(max_retries + 1):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries:
                    raise e
                
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
                logger.warning(f"Retry attempt {attempt + 1} after {delay}s delay")
    
    def get_communication_stats(self) -> Dict[str, Any]:
        """Get communication statistics"""
        comm_state = self.get_comm_state()
        return comm_state.get('communication_stats', {}).copy()
    
    def render_communication_dashboard(self):
        """Render communication dashboard UI"""
        st.subheader("🔗 Inter-Service Communication")
        
        stats = self.get_communication_stats()
        
        # Communication metrics
        comm_col1, comm_col2, comm_col3, comm_col4 = st.columns(4)
        
        with comm_col1:
            st.metric("Requests Sent", stats.get('requests_sent', 0))
        
        with comm_col2:
            st.metric("Responses Received", stats.get('responses_received', 0))
        
        with comm_col3:
            st.metric("Events Published", stats.get('events_published', 0))
        
        with comm_col4:
            st.metric("Communication Errors", stats.get('errors', 0))
        
        # Circuit breaker status
        comm_state = self.get_comm_state()
        circuit_breakers = comm_state.get('circuit_breakers', {})
        
        if circuit_breakers:
            st.subheader("🔌 Circuit Breaker Status")
            
            for service, cb_info in circuit_breakers.items():
                cb_col1, cb_col2, cb_col3 = st.columns(3)
                
                with cb_col1:
                    state_icons = {'closed': '🟢', 'open': '🔴', 'half_open': '🟡'}
                    icon = state_icons.get(cb_info['state'], '⚪')
                    st.write(f"{icon} **{service}**")
                
                with cb_col2:
                    st.write(f"State: {cb_info['state'].replace('_', ' ').title()}")
                    st.write(f"Failures: {cb_info['failure_count']}")
                
                with cb_col3:
                    if cb_info['state'] == 'open' and st.button(f"Reset {service}", key=f"reset_cb_{service}"):
                        cb_info['state'] = 'closed'
                        cb_info['failure_count'] = 0
                        self.update_comm_state({'circuit_breakers': circuit_breakers})
                        st.success(f"Circuit breaker for {service} reset!")
                        st.rerun()
        
        # Test communication
        st.subheader("🧪 Test Communication")
        
        test_col1, test_col2 = st.columns(2)
        
        with test_col1:
            test_service = st.text_input("Target Service:", placeholder="user-service")
            test_endpoint = st.text_input("Endpoint:", value="/health")
            test_data = st.text_area("Request Data (JSON):", value='{"test": true}')
            
            if st.button("Send Test Request"):
                if test_service:
                    try:
                        payload = json.loads(test_data) if test_data else {}
                        response = self.send_request(test_service, test_endpoint, payload)
                        
                        if response:
                            st.success("Request successful!")
                            st.json(response)
                        else:
                            st.error("Request failed!")
                    except json.JSONDecodeError:
                        st.error("Invalid JSON in request data")
                else:
                    st.error("Please specify target service")
        
        with test_col2:
            # Event publishing test
            topic = st.text_input("Event Topic:", placeholder="user.created")
            event_data = st.text_area("Event Data (JSON):", value='{"event": "test"}')
            
            if st.button("Publish Event"):
                if topic:
                    try:
                        payload = json.loads(event_data) if event_data else {}
                        self.publish_event(topic, payload)
                        st.success(f"Event published to topic: {topic}")
                    except json.JSONDecodeError:
                        st.error("Invalid JSON in event data")
                else:
                    st.error("Please specify topic")

# Utility functions for common communication patterns

def create_saga_coordinator(saga_name: str, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Create a saga coordinator for distributed transactions"""
    return {
        'saga_id': str(uuid.uuid4()),
        'name': saga_name,
        'steps': steps,
        'current_step': 0,
        'status': 'started',
        'created_at': datetime.now(),
        'completed_steps': [],
        'compensation_steps': []
    }

def execute_saga_step(saga: Dict[str, Any], communicator: ServiceCommunicator) -> bool:
    """Execute the next step in a saga"""
    if saga['current_step'] >= len(saga['steps']):
        saga['status'] = 'completed'
        return True
    
    step = saga['steps'][saga['current_step']]
    
    try:
        # Execute the step
        response = communicator.send_request(
            step['service'],
            step['endpoint'],
            step.get('payload', {})
        )
        
        if response and response.get('status') == 'success':
            saga['completed_steps'].append(step)
            saga['current_step'] += 1
            return True
        else:
            # Step failed, start compensation
            saga['status'] = 'compensating'
            return False
            
    except Exception as e:
        logger.error(f"Saga step failed: {e}")
        saga['status'] = 'failed'
        return False

def compensate_saga(saga: Dict[str, Any], communicator: ServiceCommunicator):
    """Execute compensation steps for a failed saga"""
    for step in reversed(saga['completed_steps']):
        if 'compensation' in step:
            try:
                communicator.send_request(
                    step['compensation']['service'],
                    step['compensation']['endpoint'],
                    step['compensation'].get('payload', {})
                )
            except Exception as e:
                logger.error(f"Compensation step failed: {e}")
    
    saga['status'] = 'compensated'
