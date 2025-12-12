#!/bin/bash
# =============================================================================
# EC2 User Data Script - Simple Online Store Setup
# This script runs on first boot to configure the application
# =============================================================================

set -e
exec > >(tee /var/log/user-data.log) 2>&1

echo "=========================================="
echo "Starting application setup..."
echo "=========================================="

# Update and install Docker
apt-get update -y
apt-get install -y docker.io docker-compose-plugin
systemctl start docker
systemctl enable docker
usermod -aG docker ubuntu

# Create project directory
mkdir -p /home/ubuntu/app
cd /home/ubuntu/app

# -----------------------------------------------------------------------------
# Docker Compose Configuration
# -----------------------------------------------------------------------------
cat > docker-compose.yml <<'COMPOSE'
version: '3.8'

services:
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
    restart: unless-stopped

  api:
    build: ./api
    ports:
      - "8080:8080"
    environment:
      - REDIS_ADDR=redis:6379
      - PORT=8080
      - AWS_REGION=${aws_region}
      - S3_BUCKET=${s3_bucket}
    depends_on:
      - redis
    restart: unless-stopped

  worker:
    build: ./worker
    environment:
      - REDIS_ADDR=redis:6379
    depends_on:
      - redis
    restart: unless-stopped
COMPOSE

# -----------------------------------------------------------------------------
# API Service (Go)
# -----------------------------------------------------------------------------
mkdir -p api

cat > api/main.go <<'GOCODE'
package main

import (
    "log"
    "os"
    "github.com/gofiber/fiber/v2"
    "github.com/gofiber/fiber/v2/middleware/logger"
)

func main() {
    InitRedis()
    InitS3()
    
    app := fiber.New()
    app.Use(logger.New())
    
    app.Get("/health", func(c *fiber.Ctx) error {
        return c.JSON(fiber.Map{"status": "healthy"})
    })
    app.Post("/order", PlaceOrderHandler)
    app.Get("/order/:orderID", GetOrderHandler)
    
    port := os.Getenv("PORT")
    if port == "" {
        port = "8080"
    }
    log.Fatal(app.Listen(":" + port))
}
GOCODE

cat > api/handlers.go <<'GOCODE'
package main

import (
    "encoding/json"
    "fmt"
    "time"
    "github.com/gofiber/fiber/v2"
    "github.com/google/uuid"
)

type OrderRequest struct {
    ProductID string `json:"product_id"`
    Quantity  int    `json:"quantity"`
    UserID    string `json:"user_id"`
}

type OrderResponse struct {
    OrderID string `json:"order_id"`
    Status  string `json:"status"`
}

func PlaceOrderHandler(c *fiber.Ctx) error {
    var req OrderRequest
    if err := c.BodyParser(&req); err != nil {
        return c.Status(400).JSON(fiber.Map{"error": "Invalid request body"})
    }
    
    orderID := uuid.New().String()
    orderData, _ := json.Marshal(req)
    
    Rdb.HSet(Ctx, "order:"+orderID, "data", orderData, "status", "PENDING")
    Rdb.Expire(Ctx, "order:"+orderID, 1*time.Hour)
    
    // Async S3 upload
    go func() {
        if err := UploadReceipt(orderID, orderData); err != nil {
            fmt.Printf("Failed to upload receipt for %s: %v\n", orderID, err)
        }
    }()
    
    if err := Rdb.RPush(Ctx, "order_queue", orderID).Err(); err != nil {
        return c.Status(500).JSON(fiber.Map{"error": "Failed to queue order"})
    }
    
    return c.JSON(OrderResponse{OrderID: orderID, Status: "PENDING"})
}

func GetOrderHandler(c *fiber.Ctx) error {
    orderID := c.Params("orderID")
    status, err := Rdb.HGet(Ctx, "order:"+orderID, "status").Result()
    if err != nil {
        return c.Status(404).JSON(fiber.Map{"error": "Order not found"})
    }
    return c.JSON(fiber.Map{"order_id": orderID, "status": status})
}
GOCODE

cat > api/redis.go <<'GOCODE'
package main

import (
    "context"
    "fmt"
    "os"
    "github.com/redis/go-redis/v9"
)

var Rdb *redis.Client
var Ctx = context.Background()

func InitRedis() {
    redisAddr := os.Getenv("REDIS_ADDR")
    if redisAddr == "" {
        redisAddr = "localhost:6379"
    }
    
    Rdb = redis.NewClient(&redis.Options{Addr: redisAddr})
    
    if _, err := Rdb.Ping(Ctx).Result(); err != nil {
        fmt.Printf("Failed to connect to Redis: %v\n", err)
    } else {
        fmt.Println("Connected to Redis")
    }
}
GOCODE

cat > api/s3.go <<'GOCODE'
package main

import (
    "bytes"
    "fmt"
    "os"
    "github.com/aws/aws-sdk-go/aws"
    "github.com/aws/aws-sdk-go/aws/session"
    "github.com/aws/aws-sdk-go/service/s3"
)

var S3Client *s3.S3
var BucketName string

func InitS3() {
    BucketName = os.Getenv("S3_BUCKET")
    if BucketName == "" {
        BucketName = "test-bucket"
    }
    
    region := os.Getenv("AWS_REGION")
    if region == "" {
        region = "us-east-1"
    }
    
    // Uses instance profile credentials automatically (LabRole)
    sess := session.Must(session.NewSession(&aws.Config{
        Region: aws.String(region),
    }))
    
    S3Client = s3.New(sess)
    fmt.Printf("S3 Client initialized for bucket: %s (region: %s)\n", BucketName, region)
}

func UploadReceipt(orderID string, data []byte) error {
    _, err := S3Client.PutObject(&s3.PutObjectInput{
        Bucket: aws.String(BucketName),
        Key:    aws.String(orderID + ".json"),
        Body:   bytes.NewReader(data),
    })
    return err
}
GOCODE

cat > api/Dockerfile <<'DOCKERFILE'
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY . .
RUN go mod init app && go mod tidy
RUN CGO_ENABLED=0 go build -o main .

FROM alpine:latest
RUN apk --no-cache add ca-certificates
WORKDIR /app
COPY --from=builder /app/main .
EXPOSE 8080
CMD ["./main"]
DOCKERFILE

# -----------------------------------------------------------------------------
# Worker Service (Python)
# -----------------------------------------------------------------------------
mkdir -p worker

cat > worker/worker.py <<'PYTHON'
import os
import time
import redis
import random

redis_addr = os.getenv("REDIS_ADDR", "localhost:6379")
host, port = redis_addr.split(":")
r = redis.Redis(host=host, port=int(port), db=0)

print(f"Worker started, connecting to Redis at {redis_addr}")

def process_order(order_id):
    print(f"Processing order: {order_id}")
    time.sleep(random.uniform(0.5, 2.0))
    
    if random.random() < 0.9:
        status = "COMPLETED"
    else:
        status = "FAILED_PAYMENT"
    
    r.hset(f"order:{order_id}", "status", status)
    print(f"Order {order_id} status updated to {status}")

def main():
    while True:
        item = r.blpop("order_queue", timeout=0)
        if item:
            order_id = item[1].decode("utf-8")
            try:
                process_order(order_id)
            except Exception as e:
                print(f"Error processing order {order_id}: {e}")

if __name__ == "__main__":
    main()
PYTHON

cat > worker/Dockerfile <<'DOCKERFILE'
FROM python:3.9-slim
WORKDIR /app
RUN pip install --no-cache-dir redis
COPY worker.py .
CMD ["python", "-u", "worker.py"]
DOCKERFILE

# -----------------------------------------------------------------------------
# Set permissions and start services
# -----------------------------------------------------------------------------
chown -R ubuntu:ubuntu /home/ubuntu/app

cd /home/ubuntu/app
docker compose up -d --build

echo "=========================================="
echo "Application setup complete!"
echo "API available at http://localhost:8080"
echo "=========================================="
