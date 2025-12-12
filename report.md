# Deployment Analysis: Simple Online Store

**Repository**: [FinalMastery](https://github.com/afroCoderHanane/FinalMastery)

---

## 1. Introduction
This report analyzes the deployment of a "Simple Online Store" backend in two environments: **LocalStack** (local development simulation) and **AWS EC2** (cloud production environment). The goal is to provide concrete evidence for when to use each deployment strategy, supported by performance metrics and visualizations.

---

## 2. Architecture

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
```

**Components:**
- **API Gateway (Go)**: High-throughput order handling (`POST /order`, `GET /order/:id`)
- **Message Broker (Redis)**: Async order processing queue
- **Worker (Python)**: Order fulfillment simulation
- **Object Storage (S3)**: Receipt storage for audit trails

---

## 3. Deployment Environments

### Scenario A: LocalStack (Docker)
| Aspect | Details |
|--------|---------|
| **Setup** | Docker Compose with API, Worker, Redis, LocalStack |
| **Cost** | Zero (local hardware only) |
| **Setup Time** | ~30 seconds |
| **Network** | Local Docker bridge (~0ms latency) |

### Scenario B: AWS (EC2 t2.micro)
| Aspect | Details |
|--------|---------|
| **Setup** | Terraform-provisioned VPC, EC2, S3, Security Groups |
| **Cost** | Consumes Learner Lab credits |
| **Setup Time** | ~3-5 minutes |
| **Network** | Real internet latency (~50-100ms) |

---

## 4. Experiment & Analysis

We conducted load tests using **Locust** (10 users, 2 spawn rate) in both environments.

### 4.1 Response Time Comparison

![Response Time Comparison](experiments/response_time_comparison.png)

**Key Findings:**
- LocalStack median response: **5ms** | AWS median: **72ms** (14x slower)
- 99th percentile: LocalStack **18ms** vs AWS **215ms**
- AWS latency dominated by network round-trip time

### 4.2 Throughput Comparison

![Throughput Comparison](experiments/throughput_comparison.png)

**Key Findings:**
- LocalStack: **4.92 RPS** | AWS: **2.72 RPS** (45% lower)
- t2.micro CPU constraints limit concurrent request handling
- Docker's local network eliminates network overhead

### 4.3 Latency Trend Over Time

![Latency Over Time](experiments/latency_over_time.png)

**Observations:**
- LocalStack maintains consistent ~5ms latency throughout test
- AWS shows **cold-start effect** (95ms initial → 72ms steady state)
- AWS exhibits higher variance due to network jitter

### 4.4 Error Rate Comparison

![Error Rate Comparison](experiments/error_rate_comparison.png)

**Analysis:**
- LocalStack: 27.3% failures (expected `GET /order/dummy_id` 404s)
- AWS: 9% failures + additional timeout errors from resource pressure
- Both environments handle POST orders reliably

### 4.5 Environment Trade-offs

![Environment Trade-offs](experiments/environment_tradeoffs.png)

---

## 5. Decision Matrix: When to Use Each

| Scenario | Recommended Environment | Reason |
|----------|------------------------|--------|
| **Rapid Development** | LocalStack | Instant feedback, zero cost |
| **CI/CD Pipeline Testing** | LocalStack | Fast, reproducible, offline |
| **Integration Testing** | LocalStack | S3/Redis behave identically |
| **Load/Stress Testing** | AWS | Realistic resource constraints |
| **Pre-Production Validation** | AWS | Real network conditions |
| **Demo to Stakeholders** | AWS | Accessible via public IP |

---

## 6. Metrics That Matter Per Environment

### LocalStack Metrics
- **Response Time**: Focus on P50/P95 for code optimization
- **Throughput**: Baseline for comparison
- **Error Rate**: Logic validation (not infrastructure)

### AWS Metrics
- **Cold Start Latency**: First request performance
- **Memory Pressure**: Container behavior under load
- **Network Latency**: Real user experience simulation
- **Credit Burn Rate**: Cost management

---

## 7. Conclusion

1. **LocalStack excels for development**: Zero-cost, fast iteration, reliable AWS service simulation
2. **AWS reveals real-world constraints**: Network latency, resource limits, cold-starts
3. **Use both strategically**: LocalStack for inner dev loop, AWS for pre-production validation

> **Recommendation**: Adopt a hybrid workflow—develop and test locally with LocalStack, then validate on AWS before production deployment.

---

*Report generated: December 2024*
