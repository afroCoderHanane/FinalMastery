# Architecture Diagram

```mermaid
graph TD
    User[User/Locust] -->|HTTP POST /order| API[Go API Gateway]
    User -->|HTTP GET /order/:id| API
    
    subgraph "Application Cluster"
        API -->|Enqueue Order| Redis[Redis Queue]
        API -->|Get Status| Redis
        API -->|Upload Receipt| S3[AWS S3 / LocalStack]
        
        Worker[Python Worker] -->|Pop Order| Redis
        Worker -->|Update Status| Redis
    end
    
    subgraph "Storage"
        Redis -->|Persist Data| Disk[Disk/Volume]
    end
```

## Deployment Flows

### LocalStack / Local Docker
- All components (API, Worker, Redis) run as Docker containers in a single bridge network.
- `docker-compose` orchestrates the startup.

### AWS (Learner Lab)
- **EC2 Instance**: Hosts the Docker containers.
- **Security Group**: Allows traffic on port 8080.
- **Terraform**: Provisions the infrastructure.
