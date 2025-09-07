# Overview

This is a microservices architecture demo application built with Streamlit that simulates an e-commerce platform. The system demonstrates core microservices patterns including service discovery, load balancing, health monitoring, and inter-service communication. The application consists of multiple independent services (user management, product catalog, order processing) orchestrated through a central service registry and monitored via a comprehensive dashboard.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Service-Oriented Architecture
The application follows a microservices pattern with clearly separated concerns:
- **Service Registry** - Central service discovery and health monitoring hub
- **User Service** - Handles user management and authentication operations
- **Product Service** - Manages product catalog and inventory
- **Order Service** - Processes orders and manages order lifecycle
- **Load Balancer** - Distributes traffic across service instances using multiple strategies
- **Monitoring Dashboard** - Provides real-time system health and metrics visualization

## Communication Patterns
The system implements multiple inter-service communication patterns:
- **Synchronous Request-Response** - Direct HTTP calls between services
- **Asynchronous Messaging** - Event-driven communication via message bus
- **Publish-Subscribe** - Event broadcasting for loose coupling
- **Service Discovery** - Dynamic service registration and lookup

## Load Balancing Strategies
Multiple load balancing algorithms are implemented:
- **Round Robin** - Equal distribution across healthy instances
- **Weighted Round Robin** - Distribution based on instance capacity
- **Least Connections** - Routes to instances with fewest active connections
- **Health-aware routing** - Automatically excludes unhealthy instances

## Monitoring and Observability
Comprehensive monitoring includes:
- **Health Checks** - Automated service health verification with configurable intervals
- **Circuit Breakers** - Failure detection and automatic service isolation
- **Metrics Collection** - Request counts, response times, error rates
- **Real-time Dashboards** - Live system status and performance visualization

## Data Management
Each service maintains its own data store using Streamlit's session state:
- **User Data** - User profiles, authentication information
- **Product Data** - Catalog, inventory, pricing
- **Order Data** - Order lifecycle, payment status, fulfillment tracking
- **Service Metadata** - Registration info, health status, metrics

## Configuration Management
Centralized configuration through JSON files defining:
- **Service Endpoints** - API routes and capabilities
- **Health Check Parameters** - Timeout, retry, and interval settings
- **Circuit Breaker Thresholds** - Failure detection and recovery parameters
- **Load Balancing Weights** - Instance capacity and routing preferences

# External Dependencies

## Core Framework
- **Streamlit** - Web application framework and UI rendering
- **Python Standard Library** - subprocess, threading, multiprocessing for service orchestration

## HTTP Communication
- **requests** - HTTP client for inter-service communication and health checks
- **JSON** - Data serialization for API payloads and configuration

## Process Management
- **subprocess** - Service process lifecycle management
- **threading** - Concurrent operations and background tasks
- **multiprocessing** - Process isolation and parallel execution

## Utilities
- **datetime** - Timestamp management and scheduling
- **uuid** - Unique identifier generation for services and requests
- **logging** - Structured logging and error tracking
- **collections.deque** - Efficient request history and metrics storage

Note: The application is designed as a simulation environment and uses in-memory storage via Streamlit session state rather than persistent databases. All external service calls are mocked for demonstration purposes.